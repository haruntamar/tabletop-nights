"""Write the database and Flask evidence of the Milestone 3 report into docs/milestone3/evidence/.

    python scripts/report_evidence.py

Needs the seeded database (python db/seed.py) in DATABASE_URL and the psql client. The Screenshots workflow
runs it after the screenshots, so every output comes from a fresh PostgreSQL 16 with the sample data.

  2.3-structure.txt     psql transcript of 2.3-structure.sql: the tables, columns, keys, constraints, trigger
  3.3-constraints.txt   psql transcript of 3.3-constraints.sql: each constraint refusing a bad row, rolled back
  4.3-data.txt          psql transcript of 4.3-data.sql: row counts, data rules, one game night with its rows
  6.3-flask-server.txt  the development server (flask run) answering requests with data from the database
  7.3-flask-flow.txt    requests through the Flask application: the view function, every SQL statement it
                        ran, the answer, and the effect in the database seen through a separate connection

The psql scripts change nothing (3.3 ends with ROLLBACK). The Flask flow writes on purpose: it adds a copy to
a collection, registers, cancels, records a play and saves a review, so run it on a database that can be
seeded again. A part that fails writes its error into its own file and the others still run.
"""

import html
import os
import re
import socket
import subprocess
import sys
import time
import traceback
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs" / "milestone3" / "evidence"

import psycopg2                     # noqa: E402
import psycopg2.extensions          # noqa: E402
import psycopg2.extras              # noqa: E402

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://tabletop:tabletop@localhost:5432/tabletop")
failures = []


def part(file_name, make):
    """Run one part. If it fails, its file gets the error instead of the evidence."""
    try:
        text = make()
    except Exception:  # noqa: BLE001  (the error is the output, so it can be seen and fixed)
        failures.append(file_name)
        text = f"This evidence could not be made.\n\n{traceback.format_exc()}"
    (OUT / file_name).write_text(text, encoding="utf8")
    print(f"wrote docs/milestone3/evidence/{file_name}")


def now_istanbul():
    """The moment of the run in Istanbul time, the time zone of the application (NFR-06)."""
    return datetime.now(ZoneInfo("Europe/Istanbul")).strftime("%d %B %Y, %H:%M Istanbul time")


# ---------------------------------------------------------------------------------------------------------
# psql transcripts
# ---------------------------------------------------------------------------------------------------------

def psql(name):
    """Run docs/milestone3/evidence/<name>.sql with psql, echoing every line, and return the transcript."""
    with open(OUT / f"{name}.sql", encoding="utf8") as script:
        done = subprocess.run(["psql", DATABASE_URL, "-X", "-a"], stdin=script, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, encoding="utf8",
                              env={**os.environ, "PGCLIENTENCODING": "UTF8", "PAGER": ""})
    return done.stdout


# ---------------------------------------------------------------------------------------------------------
# Every SQL statement that the application runs, through a psycopg2 connection that logs them
# ---------------------------------------------------------------------------------------------------------

LOG = []
_factories = {}


def _logging(base):
    """A subclass of the cursor class that the application asked for, which logs each statement it ran."""
    if base not in _factories:
        def execute(self, query, vars=None):
            try:
                return base.execute(self, query, vars)
            finally:
                if self.query:
                    LOG.append(self.query.decode("utf8", "replace"))
        _factories[base] = type(f"Logging{base.__name__}", (base,), {"execute": execute})
    return _factories[base]


class LoggingConnection(psycopg2.extensions.connection):
    def cursor(self, *args, **kwargs):
        kwargs["cursor_factory"] = _logging(kwargs.get("cursor_factory") or psycopg2.extensions.cursor)
        return super().cursor(*args, **kwargs)

    def commit(self):
        super().commit()
        LOG.append("COMMIT")

    def rollback(self):
        super().rollback()
        LOG.append("ROLLBACK")


_real_connect = psycopg2.connect


def _logging_connect(*args, **kwargs):
    kwargs.setdefault("connection_factory", LoggingConnection)
    return _real_connect(*args, **kwargs)


def one_line(sql):
    sql = re.sub(r"--[^\n]*", "", sql)
    sql = re.sub(r"'(scrypt|pbkdf2)[^']*'", "'<password hash>'", sql)      # never a hash in the evidence
    return " ".join(sql.split())


AREAS = ("main", "catalog", "collection", "registrations", "plays", "auth", "admin", "events")
SQL_WORDS = re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE)\b")


def statement_names():
    """[(pattern, name, 'app/x/queries.py')] for the SQL of the queries modules: a constant such as REGISTER_SQL,
    or a function such as register_user() for SQL written inside it. A pattern matches the statement with any
    values bound to its parameters."""
    import ast
    import importlib
    names = []

    def add(sql, name, area):
        parts = re.split(r"%\(\w+\)s|%s", one_line(sql))
        pattern = ".+?".join(re.escape(p.replace("%%", "%")) for p in parts)
        names.append((re.compile(f"^{pattern}$", re.S), name, f"app/{area}/queries.py"))

    for area in AREAS:
        module = importlib.import_module(f"app.{area}.queries")
        for name, value in vars(module).items():
            if name.isupper() and isinstance(value, str) and SQL_WORDS.search(value):
                add(value, name, area)
        tree = ast.parse(Path(module.__file__).read_text(encoding="utf8"))
        for function in (n for n in tree.body if isinstance(n, ast.FunctionDef)):
            for node in ast.walk(function):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and SQL_WORDS.search(node.value):
                    add(node.value, f"{function.name}()", area)
    return names


# The sample data's passwords (db/seed.py): two demo accounts, and one shared password for generated members.
PASSWORDS = {"admin": "admin123", "demo": "demo123"}


# Run by every request and left out of the log: the time zone of the connection and the logged-in member.
INFRASTRUCTURE = ("SET TIME ZONE", "SELECT u.user_id, u.username, u.role, u.is_active, p.display_name FROM users u")


class Flow:
    """Requests through Flask's test client, written down as a log."""

    def __init__(self, app, check):
        self.app = app
        self.check = check          # a separate connection, outside the application
        self.names = statement_names()
        self.lines = []
        self.clients = {}

    def say(self, text=""):
        self.lines.append(text)

    def title(self, text):
        self.say()
        self.say(f"== {text} " + "=" * max(3, 104 - len(text)))

    def name_of(self, sql):
        for pattern, name, path in self.names:
            if pattern.match(sql):
                return name, path
        return None, None

    def client(self, user_id, key=None):
        """The browser of a member, logged in through the login page with his password, or a browser that
        nobody has logged in with yet (user_id None, one per key)."""
        key = key or user_id
        if key not in self.clients:
            client = self.app.test_client()
            if user_id is not None:
                username = self.value("SELECT username FROM users WHERE user_id = %s", (user_id,))
                answer = client.post("/auth/login", data={"identifier": username,
                                                          "password": PASSWORDS.get(username, "password123")})
                if answer.status_code != 302:
                    raise RuntimeError(f"{username} could not log in ({answer.status_code})")
                client.get("/plays/games")      # shows and clears the "Logged in." message
            self.clients[key] = client
        return self.clients[key]

    def request(self, method, url, user_id=None, data=None, look_for=(), items=None, key=None, follow=True,
                who=None):
        """Send one request and log the view, the SQL and the answer. A redirect is followed the same way.
        look_for: patterns whose first match on the page is shown; items: a pattern whose matches are listed;
        key: a browser without a login of its own; follow=False leaves the redirect to the caller."""
        who = who or ("a guest" if user_id is None else self.member(user_id))
        self.say(f"{method} {url}   as {who}")
        endpoint = self.app.url_map.bind("localhost").match(url.split("?")[0], method=method)[0]
        view = self.app.view_functions[endpoint]
        self.say(f"  view      {view.__module__}.{view.__name__}()")
        client = self.client(user_id, key)   # before clearing the log: a new client logs in first
        LOG.clear()
        response = client.post(url, data=data) if method == "POST" else client.get(url)
        for sql in LOG:
            if sql in ("COMMIT", "ROLLBACK"):
                self.say(f"  {'':9} {sql}")
                continue
            text = one_line(sql)
            if text.startswith(INFRASTRUCTURE):
                continue
            name, path = self.name_of(text)
            self.say(f"  SQL       {text if len(text) <= 170 else text[:169] + '…'}")
            if name:
                self.say(f"  {'':9} = {name} in {path}")
        page = response.get_data(as_text=True)
        answer = f"{response.status_code} {response.status.split(' ', 1)[1]}"
        location = response.headers.get("Location")
        if location:
            parts = urllib.parse.urlsplit(location)
            location = parts.path + (f"?{parts.query}" if parts.query else "")
            answer += f", redirect to {location}"
        else:
            found = re.search(r"<title>(.*?)</title>", page, re.S)
            if found:
                answer += f', page "{html.unescape(found.group(1)).strip()}"'
        self.say(f"  answer    {answer}")
        for category, message in re.findall(r'<div class="alert alert-(\w+)">(.*?)</div>', page, re.S):
            self.say(f"  message   [{category}] {html.unescape(message).strip()}")
        for field, message in re.findall(r'<div class="invalid-feedback d-block" id="err-(\w+)">(.*?)</div>',
                                         page, re.S):
            self.say(f"  field     {field}: {html.unescape(message).strip()}")
        for pattern in look_for:
            found = re.search(pattern, page, re.S)
            shown = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", found.group(0))).split()) if found else "-"
            self.say(f"  page      {shown}")
        if items:
            found = [html.unescape(x).strip() for x in re.findall(items, page, re.S)]
            self.say(f"  page      lists {len(found)}: {', '.join(found[:8])}{' …' if len(found) > 8 else ''}")
        if location and follow:
            self.request("GET", location, user_id, key=key, who=who)
        return response

    def database(self, sql, params=None):
        """Show the effect of the requests with a SELECT on the separate connection."""
        with self.check.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
            shown = one_line(cur.query.decode("utf8"))
        self.say(f"  database  {shown}")
        if not rows:
            self.say(f"  {'':9} (no rows)")
        for row in rows:
            self.say(f"  {'':9} " + ", ".join(f"{k} = {v}" for k, v in row.items()))
        return rows

    def value(self, sql, params=None):
        row = self.check_row(sql, params)
        return row[0] if row else None

    def check_row(self, sql, params=None):
        with self.check.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone()

    def member(self, user_id):
        name = self.value("SELECT p.display_name || ' (user ' || u.user_id || ', ' || u.role || ')' "
                          "FROM users u JOIN user_profiles p ON p.user_id = u.user_id WHERE u.user_id = %s",
                          (user_id,))
        return name or f"user {user_id}"


HEADER = """Requests through the Flask application on the seeded PostgreSQL 16 database, sent with Flask's test
client by scripts/report_evidence.py.   {when}
For every request the log shows the view function, every SQL statement that the request ran through
psycopg2 in the order it ran (with the values bound to its parameters, on one line, and the name of the
statement in its queries.py module), COMMIT or ROLLBACK where a transaction ended, and the answer.
Lines starting with "database" are SELECTs on a separate connection that show the effect in the tables.
Left out of each request: SET TIME ZONE, which every connection runs once, and the query that reads the
logged-in member's row. Every member logs in on the login page (/auth/login) with his password before his
first request. Flow 4 shows that login, the others leave it out."""


def flask_flow():
    import app.db as app_db
    from app import create_app

    app_db.psycopg2.connect = _logging_connect          # every connection that the application opens logs
    app = create_app()
    check = _real_connect(DATABASE_URL)
    check.autocommit = True
    with check.cursor() as cur:
        cur.execute("SET TIME ZONE 'Europe/Istanbul'")      # the same times as the application shows
    flow = Flow(app, check)
    flow.say(HEADER.format(when=now_istanbul()))
    demo = flow.value("SELECT user_id FROM users WHERE username = 'demo'")

    flow.title("1. Catalog search (FR-05, Q-03): reading through Flask")
    flow.request("GET", "/games/?q=ticket", look_for=[r"\d+ games? found"],
                 items=r'<td><a href="/games/\d+">(.*?)</a></td>')
    flow.database("SELECT game_id, name FROM games WHERE name ILIKE %s ORDER BY name", ("%ticket%",))

    flow.title("2. Add a game to the own collection (FR-07): a write, then the UNIQUE constraint")
    game = flow.value("SELECT MIN(g.game_id) FROM games g WHERE NOT EXISTS "
                      "(SELECT 1 FROM collection_items ci WHERE ci.user_id = %s AND ci.game_id = g.game_id)", (demo,))
    form = {"game_id": game, "condition": "good", "note": "Added through Flask for the report"}
    copies = "SELECT COUNT(*) AS copies FROM collection_items WHERE user_id = %s AND game_id = %s"
    flow.database(copies, (demo, game))
    flow.request("POST", "/collection/add", demo, form)
    flow.database("SELECT item_id, user_id, game_id, condition, note FROM collection_items "
                  "WHERE user_id = %s AND game_id = %s", (demo, game))
    flow.say("The same game again: UNIQUE (user_id, game_id) refuses it, and the form says why next to the field.")
    flow.request("POST", "/collection/add", demo, form)
    flow.database(copies, (demo, game))

    flow.title("3. Register an account (FR-01): users and user_profiles in one transaction")
    account = {"username": "report_member", "email": "Report.Member@example.com", "password": "secret123",
               "display_name": "Report Member", "city": "İstanbul", "district": "Kadıköy",
               "experience_level": "beginner"}
    member_row = ("SELECT u.user_id, u.username, u.email, u.role, u.is_active, p.display_name, p.district "
                  "FROM users u JOIN user_profiles p ON p.user_id = u.user_id WHERE u.username = %s")
    flow.database(member_row, ("report_member",))
    flow.request("POST", "/auth/register", data=account, key="new visitor", follow=False)
    flow.request("GET", "/", key="new visitor", who="Report Member, now logged in")
    flow.database(member_row, ("report_member",))
    flow.say("The same username from another browser: UNIQUE users.username refuses it, nothing is inserted.")
    flow.request("POST", "/auth/register", data={**account, "email": "another@example.com"}, key="second visitor")
    flow.database("SELECT COUNT(*) AS accounts FROM users WHERE username = %s OR email = %s",
                  ("report_member", "another@example.com"))

    flow.title("4. Log in and out (FR-02): a wrong password, then the right one")
    flow.request("POST", "/auth/login", data={"identifier": "report_member", "password": "wrong"}, key="browser")
    flow.request("POST", "/auth/login", data={"identifier": "report_member", "password": "secret123"},
                 key="browser", follow=False)
    flow.request("GET", "/", key="browser", who="Report Member, now logged in")
    flow.database("SELECT username, last_login_at FROM users WHERE username = %s", ("report_member",))
    flow.request("POST", "/auth/logout", key="browser", who="Report Member", follow=False)

    flow.title("5. Register for a full game night (FR-14, NFR-07): the waitlist")
    night = flow.value("""
        SELECT e.event_id FROM events e JOIN users h ON h.user_id = e.host_id AND h.is_active
        WHERE e.status = 'scheduled' AND e.start_time > now()
          AND EXISTS (SELECT 1 FROM event_registrations r WHERE r.event_id = e.event_id AND r.status = 'waitlisted')
          AND EXISTS (SELECT 1 FROM event_registrations r JOIN users u ON u.user_id = r.user_id AND u.is_active
                      WHERE r.event_id = e.event_id AND r.status = 'confirmed' AND r.user_id <> e.host_id)
        ORDER BY e.start_time LIMIT 1""")
    newcomer = flow.value("""
        SELECT u.user_id FROM users u
        WHERE u.is_active AND u.role = 'user' AND u.username <> 'demo'
          AND NOT EXISTS (SELECT 1 FROM event_registrations r WHERE r.event_id = %s AND r.user_id = u.user_id)
          AND u.user_id <> (SELECT host_id FROM events WHERE event_id = %s)
        ORDER BY u.user_id LIMIT 1""", (night, night))
    seats = ("SELECT e.max_players AS seats, COUNT(*) FILTER (WHERE r.status = 'confirmed') AS confirmed, "
             "COUNT(*) FILTER (WHERE r.status = 'waitlisted') AS waitlisted FROM events e "
             "JOIN event_registrations r ON r.event_id = e.event_id WHERE e.event_id = %s GROUP BY e.max_players")
    flow.database(seats, (night,))
    flow.request("POST", f"/events/{night}/register", newcomer)
    flow.database("SELECT event_id, user_id, status, registered_at FROM event_registrations "
                  "WHERE event_id = %s AND user_id = %s", (night, newcomer))
    flow.database(seats, (night,))

    flow.title("6. Cancel a seat (FR-15, NFR-08): the first on the waitlist gets it in the same transaction")
    leaver = flow.value("""
        SELECT r.user_id FROM event_registrations r JOIN users u ON u.user_id = r.user_id AND u.is_active
        JOIN events e ON e.event_id = r.event_id
        WHERE r.event_id = %s AND r.status = 'confirmed' AND r.user_id <> e.host_id
        ORDER BY r.registered_at DESC LIMIT 1""", (night,))
    first = flow.value("SELECT user_id FROM event_registrations WHERE event_id = %s AND status = 'waitlisted' "
                       "ORDER BY registered_at, user_id LIMIT 1", (night,))
    pair = ("SELECT user_id, status FROM event_registrations WHERE event_id = %s AND user_id IN (%s, %s) "
            "ORDER BY user_id")
    flow.database(pair, (night, leaver, first))
    flow.request("POST", f"/events/{night}/cancel", leaver)
    flow.database(pair, (night, leaver, first))
    flow.database(seats, (night,))

    flow.title("7. Record a play (FR-17): the play and its results in one transaction")
    busy = flow.value("""
        SELECT ps.event_id FROM play_sessions ps
        JOIN events e ON e.event_id = ps.event_id JOIN users h ON h.user_id = e.host_id AND h.is_active
        GROUP BY ps.event_id ORDER BY COUNT(*) DESC, ps.event_id LIMIT 1""")
    host = flow.value("SELECT host_id FROM events WHERE event_id = %s", (busy,))
    a, b = flow.value("""
        SELECT array_agg(user_id ORDER BY user_id) FROM (
            SELECT r.user_id FROM event_registrations r
            JOIN users u ON u.user_id = r.user_id AND u.is_active AND u.role = 'user'
            WHERE r.event_id = %s AND r.status = 'confirmed' AND r.attendance IS DISTINCT FROM 'no_show'
            ORDER BY r.user_id LIMIT 2) x""", (busy,))
    game = flow.value("""
        SELECT g.game_id FROM games g
        WHERE g.min_players <= 2 AND g.max_players >= 2
        ORDER BY EXISTS (SELECT 1 FROM event_games eg JOIN collection_items ci ON ci.item_id = eg.item_id
                         WHERE eg.event_id = %s AND eg.status = 'approved' AND ci.game_id = g.game_id) DESC,
                 g.game_id LIMIT 1""", (busy,))
    flow.database("SELECT COUNT(*) AS plays_of_the_night FROM play_sessions WHERE event_id = %s", (busy,))
    response = flow.request("POST", f"/plays/events/{busy}/new", host,
                            {"game_id": game, "duration": "40", "notes": "Recorded through Flask for the report",
                             "players": [a, b], f"score_{a}": "12", f"score_{b}": "9", "winner": a})
    session_id = int(response.headers["Location"].rstrip("/").rsplit("/", 1)[1])
    flow.database("SELECT ps.session_id, ps.event_id, ps.game_id, ps.recorded_by, ps.duration_minutes, "
                  "pr.user_id, pr.score, pr.is_winner FROM play_sessions ps "
                  "JOIN play_results pr ON pr.session_id = ps.session_id WHERE ps.session_id = %s "
                  "ORDER BY pr.score DESC", (session_id,))
    flow.database("SELECT COUNT(*) AS plays_of_the_night FROM play_sessions WHERE event_id = %s", (busy,))

    flow.title("8. Review a game (FR-20): allowed after playing it, refused before")
    flow.request("POST", f"/plays/games/{game}/review", a,
                 {"rating": "5", "comment": "Written through Flask for the report"})
    flow.database("SELECT user_id, game_id, rating, comment FROM game_reviews WHERE user_id = %s AND game_id = %s",
                  (a, game))
    stranger = flow.value("""
        SELECT u.user_id FROM users u
        WHERE u.is_active AND u.role = 'user'
          AND NOT EXISTS (SELECT 1 FROM play_results pr JOIN play_sessions ps ON ps.session_id = pr.session_id
                          WHERE pr.user_id = u.user_id AND ps.game_id = %s)
        ORDER BY u.user_id LIMIT 1""", (game,))
    flow.request("POST", f"/plays/games/{game}/review", stranger, {"rating": "1", "comment": "Never played it"})
    flow.database("SELECT COUNT(*) AS reviews FROM game_reviews WHERE user_id = %s AND game_id = %s",
                  (stranger, game))

    flow.title("9. Statistics of the game (FR-19, Q-08): the new play is counted")
    flow.request("GET", f"/plays/games/{game}", a,
                 look_for=[r'<dt class="col-sm-3">Plays</dt><dd class="col-sm-9">\d+</dd>'])
    flow.database("SELECT COUNT(*) AS times_played FROM play_sessions WHERE game_id = %s", (game,))

    flow.title("10. Members and the monthly report (FR-04, Q-01, Q-02): an admin suspends the new member")
    admin = flow.value("SELECT user_id FROM users WHERE username = 'admin'")
    new_member = flow.value("SELECT user_id FROM users WHERE username = %s", ("report_member",))
    flow.request("GET", "/admin/users?q=report", admin, look_for=[r"\d+ users? found"])
    flow.request("POST", f"/admin/users/{new_member}/toggle-active", admin)
    flow.database("SELECT username, is_active FROM users WHERE user_id = %s", (new_member,))
    flow.say("The suspended member tries to log in with the right password.")
    flow.request("POST", "/auth/login", data={"identifier": "report_member", "password": "secret123"},
                 key="suspended member's browser")
    flow.request("GET", "/admin/report", admin, look_for=[r"<h1[^>]*>Monthly activity report</h1>"])

    flow.title("11. Create a game night (FR-10, NFR-05): the capacity trigger, then the game night and its host")
    venue_id, venue_capacity, district = flow.check_row(
        "SELECT venue_id, capacity, district FROM venues WHERE capacity < 30 ORDER BY capacity, venue_id LIMIT 1")
    tomorrow = datetime.now(ZoneInfo("Europe/Istanbul")).date().toordinal() + 1
    day = datetime.fromordinal(tomorrow).strftime("%Y-%m-%d")
    night_form = {"title": "Report Night", "description": "Created through Flask for the report",
                  "venue_id": venue_id, "start_time": f"{day}T19:00", "end_time": f"{day}T23:00",
                  "max_players": venue_capacity + 1, "experience_level": "any"}
    flow.say(f"More seats than the venue holds ({venue_capacity + 1} at a venue for {venue_capacity}): the trigger "
             "events_capacity_check refuses the INSERT.")
    flow.request("POST", "/events/new", demo, night_form)
    flow.say("The same game night with as many seats as the venue holds.")
    response = flow.request("POST", "/events/new", demo, {**night_form, "max_players": venue_capacity})
    new_night = int(response.headers["Location"].rstrip("/").rsplit("/", 1)[1])
    flow.database("SELECT e.event_id, e.title, e.host_id, e.max_players, e.start_time, r.user_id AS registered, "
                  "r.status FROM events e JOIN event_registrations r ON r.event_id = e.event_id "
                  "WHERE e.event_id = %s", (new_night,))

    flow.title("12. Upcoming game nights with filters (FR-12, Q-04) and venue popularity (Q-05)")
    flow.request("GET", f"/events/?district={urllib.parse.quote(district)}&only_free=1", None,
                 look_for=[r"\d+ upcoming events? found"])
    flow.database("SELECT COUNT(*) AS upcoming_with_free_seats FROM events e JOIN venues v ON v.venue_id = e.venue_id "
                  "WHERE e.status = 'scheduled' AND e.start_time > now() AND v.district = %s AND e.max_players > "
                  "(SELECT COUNT(*) FROM event_registrations r WHERE r.event_id = e.event_id AND r.status = 'confirmed')",
                  (district,))
    flow.request("GET", "/venues/popular", None)

    check.close()
    return "\n".join(flow.lines) + "\n"


# ---------------------------------------------------------------------------------------------------------
# The development server
# ---------------------------------------------------------------------------------------------------------

def flask_server():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    command = [sys.executable, "-m", "flask", "--app", "app", "run", "--port", str(port)]
    server = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                              env={**os.environ, "PYTHONUNBUFFERED": "1", "TZ": "Europe/Istanbul"})
    answers = []
    try:
        for _ in range(60):
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=1):
                    break
            except OSError:
                time.sleep(0.5)
        for url, pattern in [("/", r"<title>.*?</title>"),
                             ("/games/?q=ticket", r"\d+ games? found"),
                             ("/games/?players=4&max_time=60", r"\d+ games? found"),
                             ("/plays/games", r"<title>.*?</title>")]:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{url}", timeout=30) as answer:
                page = answer.read().decode("utf8")
                found = re.search(pattern, page, re.S)
                shown = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", found.group(0))).split()) if found else "-"
                answers.append(f"GET {url} -> {answer.status}, the page says: {shown}")
    finally:
        server.terminate()
        output, _ = server.communicate(timeout=20)
    output = re.sub(r"\x1b\[[0-9;]*m", "", output)             # the colours of the terminal
    lines = [f"$ flask --app app run --port {port}", f"(started by scripts/report_evidence.py, {now_istanbul()})", ""]
    lines += ["The server's own output:", ""] + [f"    {line}" for line in output.splitlines()]
    lines += ["", "What the requests got back (read by the script from each answer):", ""]
    lines += [f"    {line}" for line in answers]
    return "\n".join(lines) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    part("2.3-structure.txt", lambda: psql("2.3-structure"))
    part("3.3-constraints.txt", lambda: psql("3.3-constraints"))
    part("4.3-data.txt", lambda: psql("4.3-data"))
    part("6.3-flask-server.txt", flask_server)
    part("7.3-flask-flow.txt", flask_flow)              # last, because it writes to the database
    if failures:
        print("These parts failed and their files hold the error:", ", ".join(failures))
        sys.exit(1)


if __name__ == "__main__":
    main()
