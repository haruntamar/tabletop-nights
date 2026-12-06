"""Populate the TableTop Nights database with realistic sample data.

Usage (from the project root):
    python db/seed.py            # drop + recreate all tables (db/schema.sql), then insert data
    python db/seed.py --no-reset # insert into the existing (empty) tables

Follows Section 7 of the Milestone 2 report:
  * categories and games come from the team-prepared CSV files in db/data/
  * every other table is generated with a fixed random seed, members with popular first names and
    common surnames, texts and addresses with Faker (tr_TR)
  * tables are filled in dependency order with parameterized INSERT statements
"""

import argparse
import csv
import os
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_values
from faker import Faker
from werkzeug.security import generate_password_hash

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

ROOT = Path(__file__).resolve().parent
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://tabletop:tabletop@localhost:5432/tabletop")

SEED = 302
N_USERS = 100
N_VENUES = 50
N_EVENTS = 200

ISTANBUL_DISTRICTS = [
    "Kadıköy", "Beşiktaş", "Şişli", "Üsküdar", "Beyoğlu", "Sarıyer", "Ataşehir", "Maltepe",
    "Bakırköy", "Fatih", "Kartal", "Pendik", "Ümraniye", "Esenyurt", "Başakşehir", "Beylikdüzü",
    "Kağıthane", "Eyüpsultan", "Zeytinburnu", "Avcılar",
]
# Members are named like the people of an Istanbul board game club today. The first names were among the
# most given in Turkey to children born from the 1990s to the 2000s, and the surnames are among the most
# frequent ones. Faker's tr_TR lists are long and full of rare and old names, which made the sample
# community look invented. The first names of the team are left out, so that no sample member looks like
# one of us.
FIRST_NAMES = [
    "Zeynep", "Elif", "Defne", "Ecrin", "Nehir", "Ela", "Duru", "Eylül", "Azra", "Asya", "Ada", "Beren",
    "Selin", "Ece", "İrem", "Melis", "Dilara", "Sude", "Buse", "Ceren", "Damla", "Cansu", "Gizem", "Merve",
    "Büşra", "Esra", "Özge", "Yağmur", "Pelin", "Nazlı", "Begüm", "Aslı", "İpek", "Simge", "Nisa", "Lara",
    "Yusuf", "Eymen", "Ömer", "Mustafa", "Emir", "Kerem", "Ali", "Can", "Arda", "Burak", "Emre", "Mert",
    "Baran", "Ege", "Kaan", "Berk", "Onur", "Deniz", "Cem", "Barış", "Doruk", "Alp", "Batuhan", "Furkan",
    "Enes", "Eren", "Berat", "Yiğit", "Kuzey", "Aras", "Tuna", "Selim", "Kağan", "Umut", "Oğuz", "Alperen",
]
SURNAMES = [
    "Yılmaz", "Kaya", "Demir", "Çelik", "Şahin", "Yıldız", "Yıldırım", "Öztürk", "Aydın", "Özdemir", "Arslan",
    "Doğan", "Kılıç", "Aslan", "Çetin", "Kara", "Koç", "Kurt", "Özkan", "Şimşek", "Polat", "Özcan", "Korkmaz",
    "Çakır", "Yavuz", "Acar", "Şen", "Aktaş", "Güler", "Yalçın", "Güneş", "Bozkurt", "Bulut", "Keskin", "Ünal",
    "Gül", "Özer", "Işık", "Kaplan", "Avcı", "Sarı", "Tekin", "Taş", "Köse", "Yüksel", "Ateş", "Aksoy",
]
# Full names of well-known people that the lists above could produce. A sample member never gets one.
FAMOUS_NAMES = {"Cem Yılmaz", "Burak Yılmaz", "Emre Aydın", "Ali Koç", "Arda Güler", "Barış Yılmaz", "Deniz Çakır",
                "Burak Özdemir", "Kaan Yıldırım", "Umut Kurt"}
CAFE_NAMES =["Zar Atölyesi", "Kutu Kafe", "Piyon Cafe", "Meeple House", "Masa Başı", "Oyun Durağı",
              "Hamle Kafe", "Kart & Kahve", "Taş Cafe", "Strateji Evi"]
CLUB_NAMES = ["Üniversite Oyun Kulübü", "Gençlik Merkezi Oyun Odası", "Kültür Merkezi Salon B",
              "Kütüphane Etkinlik Odası", "Bilim Kulübü Odası"]

# Accounts with known passwords for demos (local test data only).
DEMO_ACCOUNTS = [
    # username, email, password, role, display name, experience
    ("admin", "admin@tabletop.test", "admin123", "admin", "Site Admin", "experienced"),
    ("demo", "demo@tabletop.test", "demo123", "user", "Demo Oyuncu", "intermediate"),
]

fake = Faker("tr_TR")
Faker.seed(SEED)
rnd = random.Random(SEED)
NOW = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)


def log(msg):
    print(msg, flush=True)


def ascii_slug(text):
    table = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return "".join(ch for ch in text.translate(table).lower() if ch.isalnum())


# ---------------------------------------------------------------------------
# Catalog (Osman)
# ---------------------------------------------------------------------------
def seed_catalog(cur):
    with open(ROOT / "data" / "categories.csv", encoding="utf-8") as f:
        categories = list(csv.DictReader(f))
    cat_ids = {}
    for c in categories:
        cur.execute(
            "INSERT INTO categories (name, description) VALUES (%s, %s) RETURNING category_id",
            (c["name"], c["description"]),
        )
        cat_ids[c["name"]] = cur.fetchone()[0]

    with open(ROOT / "data" / "games.csv", encoding="utf-8") as f:
        games = list(csv.DictReader(f))
    game_rows = []
    gc_rows = []
    for g in games:
        cur.execute(
            """INSERT INTO games (name, publication_year, min_players, max_players,
                                  min_playtime, max_playtime, min_age, description)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING game_id""",
            (g["name"], g["publication_year"] or None, g["min_players"], g["max_players"],
             g["min_playtime"], g["max_playtime"], g["min_age"],
             f"{g['name']} is a {g['categories'].replace(';', ', ').lower()} game for "
             f"{g['min_players']}-{g['max_players']} players."),
        )
        game_id = cur.fetchone()[0]
        game_rows.append({
            "game_id": game_id, "name": g["name"],
            "min_players": int(g["min_players"]), "max_players": int(g["max_players"]),
            "min_playtime": int(g["min_playtime"]), "max_playtime": int(g["max_playtime"]),
        })
        for cat in g["categories"].split(";"):
            gc_rows.append((game_id, cat_ids[cat.strip()]))
    execute_values(cur, "INSERT INTO game_categories (game_id, category_id) VALUES %s", gc_rows)
    log(f"  categories: {len(cat_ids)}, games: {len(game_rows)}, game_categories: {len(gc_rows)}")
    return game_rows


# ---------------------------------------------------------------------------
# Users and profiles (Harun)
# ---------------------------------------------------------------------------
def seed_users(cur):
    users = []  # dicts: user_id, experience, district
    levels = ["beginner", "intermediate", "experienced"]

    def insert_user(username, email, password, role, is_active, created_at, display, exp):
        # Same transaction as the profile (Milestone 2, CRUD "Register an account").
        cur.execute(
            """INSERT INTO users (username, email, password_hash, role, is_active, created_at, last_login_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING user_id""",
            (username, email.lower(), password, role, is_active, created_at,
             created_at + timedelta(days=rnd.randint(0, 30)) if rnd.random() < 0.8 else None),
        )
        uid = cur.fetchone()[0]
        district = rnd.choice(ISTANBUL_DISTRICTS)
        cur.execute(
            """INSERT INTO user_profiles (user_id, display_name, city, district, bio, experience_level, updated_at)
               VALUES (%s, %s, 'İstanbul', %s, %s, %s, %s)""",
            (uid, display, district, fake.sentence(nb_words=10) if rnd.random() < 0.6 else None,
             exp, created_at),
        )
        users.append({"user_id": uid, "experience": exp, "district": district})

    for username, email, pw, role, display, exp in DEMO_ACCOUNTS:
        insert_user(username, email, generate_password_hash(pw), role, True,
                    NOW - timedelta(days=360), display, exp)

    # One shared hash for generated accounts keeps seeding fast; their password is "password123".
    shared_hash = generate_password_hash("password123")
    used = {u[0] for u in DEMO_ACCOUNTS}
    names = set()
    n_admins = 1  # demo admin already counts; 3 admins in total
    while len(users) < N_USERS:
        # Names come from Faker's own random generator, so rnd and everything drawn from it stay the same.
        first, last = fake.random_element(FIRST_NAMES), fake.random_element(SURNAMES)
        if f"{first} {last}" in names or f"{first} {last}" in FAMOUS_NAMES:
            continue                       # no two members with one name, and no famous names
        names.add(f"{first} {last}")
        username = (ascii_slug(first) + "_" + ascii_slug(last))[:24] + str(rnd.randint(1, 99))
        if username in used:
            continue
        used.add(username)
        role = "user"
        if n_admins < 3:
            role, n_admins = "admin", n_admins + 1
        is_active = rnd.random() > 0.04  # a few suspended accounts (FR-04)
        created = NOW - timedelta(days=rnd.randint(200, 400), hours=rnd.randint(0, 23))
        insert_user(username, f"{username}@{rnd.choice(['gmail.com', 'hotmail.com', 'itu.edu.tr', 'outlook.com'])}",
                    shared_hash, role, is_active, created, f"{first} {last}",
                    rnd.choices(levels, weights=[4, 4, 2])[0])
    log(f"  users / user_profiles: {len(users)}")
    return users


# ---------------------------------------------------------------------------
# Collections (Osman)
# ---------------------------------------------------------------------------
def seed_collections(cur, users, games):
    # Popular games are weighted higher: earlier rows in the CSV are the best-known titles.
    weights = [max(1.0, 30 - i * 0.25) for i in range(len(games))]
    rows = []
    for u in users:
        k = min(len(games), int(rnd.triangular(0, 30, 8)))
        chosen = set()
        while len(chosen) < k:
            chosen.add(rnd.choices(range(len(games)), weights=weights)[0])
        for idx in chosen:
            rows.append((u["user_id"], games[idx]["game_id"],
                         rnd.choices(["new", "good", "worn"], weights=[2, 6, 2])[0],
                         rnd.choice([None, None, None, "Genişleme paketi de var", "Kutusu biraz yıpranmış",
                                     "Türkçe baskı", "Kartlar kılıflı", "Eksik parça yok"]),
                         NOW - timedelta(days=rnd.randint(190, 380))))
    result = execute_values(
        cur,
        """INSERT INTO collection_items (user_id, game_id, condition, note, added_at)
           VALUES %s RETURNING item_id, user_id, game_id""",
        rows, fetch=True, page_size=len(rows) or 1,
    )
    items_by_user = {}
    for item_id, user_id, game_id in result:
        items_by_user.setdefault(user_id, []).append((item_id, game_id))
    log(f"  collection_items: {len(result)}")
    return items_by_user


# ---------------------------------------------------------------------------
# Venues and events (Muhammet)
# ---------------------------------------------------------------------------
def seed_venues(cur, users):
    venues = []
    for _ in range(N_VENUES):
        vtype = rnd.choices(["home", "cafe", "club", "other"], weights=[4, 4, 2, 1])[0]
        district = rnd.choice(ISTANBUL_DISTRICTS)
        if vtype == "home":
            name, capacity = f"{fake.random_element(SURNAMES)} Ailesinin Evi", rnd.randint(4, 8)
        elif vtype == "cafe":
            name, capacity = f"{rnd.choice(CAFE_NAMES)} {district}", rnd.randint(12, 40)
        elif vtype == "club":
            name, capacity = f"{district} {rnd.choice(CLUB_NAMES)}", rnd.randint(15, 40)
        else:
            name, capacity = f"{district} Parkı Piknik Alanı", rnd.randint(6, 20)
        creator = rnd.choice(users)["user_id"]
        cur.execute(
            """INSERT INTO venues (created_by, name, venue_type, city, district, address, capacity, created_at)
               VALUES (%s, %s, %s, 'İstanbul', %s, %s, %s, %s) RETURNING venue_id""",
            (creator, name, vtype, district, fake.street_address(), capacity,
             NOW - timedelta(days=rnd.randint(190, 300))),
        )
        venues.append({"venue_id": cur.fetchone()[0], "capacity": capacity, "district": district,
                       "creator": creator, "type": vtype})
    log(f"  venues: {len(venues)}")
    return venues


def pick(options):
    """One of the options, with exactly one draw from rnd however many options there are.

    rnd.choice uses more or fewer random bits depending on the length of the list. Where the list depends
    on the date (a weekday or a weekend day), everything generated after it would change from one day to
    the next, and with it the number of plays. One rnd.random() keeps the sample data the same on every
    day the seed runs."""
    return options[int(rnd.random() * len(options))]


def event_title(start, hours, level, district):
    """A title that fits the game night: its day, its hour, its length and its level.

    No title promises a kind of game (strategy, party, two players), because the games of a night are the
    copies that its participants bring, whatever they are."""
    local = start + timedelta(hours=3)                    # Istanbul time
    evening = local.hour >= 17
    titles = [f"{district} Masa Oyunu Buluşması"]
    if evening:
        titles += [f"{district} Oyun Gecesi", f"{district} Kutu Oyunu Akşamı"]
        if local.weekday() == 4:
            titles.append("Cuma Akşamı Oyun Gecesi")
    if local.weekday() >= 5:
        titles.append("Hafta Sonu Oyun Buluşması")
        if local.weekday() == 6 and not evening:
            titles.append("Pazar Öğleden Sonra Oyunları")
    if hours >= 6:
        titles.append("Uzun Oyun Maratonu")
    if level == "beginner":
        titles.append("Yeni Başlayanlar için Oyun Gecesi" if evening else "Yeni Başlayanlar için Oyun Buluşması")
    elif level == "experienced":
        titles.append("Deneyimli Oyuncular Buluşması")
    return pick(titles)


def seed_events(cur, users, venues):
    events = []
    active_users = [u for u in users]
    for _ in range(N_EVENTS):
        venue = rnd.choice(venues)
        # A home venue is used by its owner; other venues by anyone.
        host = venue["creator"] if venue["type"] == "home" else rnd.choice(active_users)["user_id"]
        upcoming = rnd.random() < 0.35
        if upcoming:
            start = NOW + timedelta(days=rnd.randint(1, 60))
        else:
            start = NOW - timedelta(days=rnd.randint(1, 180))
        # Hours are UTC, and Istanbul is UTC+3. Game nights start at 18:00 or 19:00 local time on
        # weekdays, and at 13:00, 15:00 or 18:00 at the weekend.
        local_hours = [18, 19] if start.weekday() < 5 else [13, 15, 18]
        start = start.replace(hour=pick(local_hours) - 3)
        end = start + timedelta(hours=rnd.choice([3, 4, 5, 6]))
        max_players = rnd.randint(2, min(30, venue["capacity"]))
        if max_players < 4 and venue["capacity"] >= 4:
            max_players = rnd.randint(4, min(30, venue["capacity"]))
        level = rnd.choices(["any", "beginner", "intermediate", "experienced"], weights=[5, 2, 2, 1])[0]
        status = "cancelled" if rnd.random() < 0.05 else "scheduled"
        created = min(start - timedelta(days=rnd.randint(7, 30)), NOW - timedelta(hours=rnd.randint(2, 72)))
        cur.execute(
            """INSERT INTO events (host_id, venue_id, title, description, start_time, end_time,
                                   max_players, experience_level, status, created_at, updated_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING event_id""",
            (host, venue["venue_id"], event_title(start, (end - start).total_seconds() / 3600, level, venue["district"]),
             fake.paragraph(nb_sentences=2), start, end, max_players, level, status, created, created),
        )
        events.append({"event_id": cur.fetchone()[0], "host": host, "start": start, "end": end, "created": created,
                       "max_players": max_players, "status": status, "past": start < NOW})
    log(f"  events: {len(events)}")
    return events


# ---------------------------------------------------------------------------
# Registrations and event games (Ahmet)
# ---------------------------------------------------------------------------
def seed_registrations(cur, users, events):
    rows = []
    attended = {}  # event_id -> [user_id] (attended, confirmed)
    confirmed_by_event = {}
    for ev in events:
        others = [u["user_id"] for u in users if u["user_id"] != ev["host"]]
        n_candidates = min(len(others), int(ev["max_players"] * rnd.uniform(0.5, 1.4)))
        candidates = rnd.sample(others, n_candidates)
        # Registration times are spread between creation and start, in queue order.
        span = (min(ev["start"], NOW) - ev["created"]).total_seconds()
        times = sorted(ev["created"] + timedelta(seconds=rnd.uniform(60, max(120, span - 60)))
                       for _ in candidates)
        confirmed = [ev["host"]]
        regs = [(ev["host"], "confirmed", ev["created"])]
        for uid, t in zip(candidates, times):
            if len(confirmed) < ev["max_players"]:
                status = "confirmed"
                confirmed.append(uid)
            else:
                status = "waitlisted"
            regs.append((uid, status, t))
        # Some confirmed users cancelled later. Their seat was then given to the first in the waitlist.
        for i, (uid, status, t) in enumerate(regs):
            if uid != ev["host"] and status == "confirmed" and rnd.random() < 0.07:
                regs[i] = (uid, "cancelled", t)
                for j, (u2, s2, t2) in enumerate(regs):
                    if s2 == "waitlisted":
                        regs[j] = (u2, "confirmed", t2)
                        break
        event_attended = []
        for uid, status, t in regs:
            attendance = None
            if ev["past"] and ev["status"] == "scheduled" and status == "confirmed":
                attendance = "attended" if (uid == ev["host"] or rnd.random() < 0.9) else "no_show"
                if attendance == "attended":
                    event_attended.append(uid)
            rows.append((ev["event_id"], uid, status, attendance, t, t))
        attended[ev["event_id"]] = event_attended
        confirmed_by_event[ev["event_id"]] = [uid for uid, s, _ in regs if s == "confirmed"]
    execute_values(
        cur,
        """INSERT INTO event_registrations (event_id, user_id, status, attendance, registered_at, updated_at)
           VALUES %s""",
        rows, page_size=1000,
    )
    log(f"  event_registrations: {len(rows)}")
    return attended, confirmed_by_event


def seed_event_games(cur, events, items_by_user, confirmed_by_event):
    rows = []
    planned = {}  # event_id -> [game_id] (approved copies)
    for ev in events:
        host_items = [(i, g, True) for i, g in items_by_user.get(ev["host"], [])]
        guest_items = [(i, g, False) for uid in confirmed_by_event[ev["event_id"]] if uid != ev["host"]
                       for i, g in items_by_user.get(uid, [])]
        pool = host_items + guest_items
        rnd.shuffle(pool)
        chosen, seen_games = [], set()
        for item_id, game_id, is_host in pool:
            if game_id in seen_games:
                continue
            chosen.append((item_id, game_id, is_host))
            seen_games.add(game_id)
            if len(chosen) >= rnd.randint(2, 5):
                break
        approved = []
        for item_id, game_id, is_host in chosen:
            if is_host:
                status = "approved"
            elif ev["past"]:
                status = rnd.choices(["approved", "rejected"], weights=[9, 1])[0]
            else:
                status = rnd.choice(["pending", "approved", "approved", "rejected"])
            if status == "approved":
                approved.append(game_id)
            added = ev["created"] + timedelta(hours=rnd.randint(1, 48))
            rows.append((ev["event_id"], item_id, status, added))
        planned[ev["event_id"]] = approved
    execute_values(cur, "INSERT INTO event_games (event_id, item_id, status, added_at) VALUES %s",
                   rows, page_size=1000)
    log(f"  event_games: {len(rows)}")
    return planned


# ---------------------------------------------------------------------------
# Play sessions, results and reviews (Efe)
# ---------------------------------------------------------------------------
def seed_plays(cur, events, games, attended, planned):
    games_by_id = {g["game_id"]: g for g in games}
    session_count = result_count = 0
    played_pairs = set()  # (user_id, game_id)
    for ev in events:
        if not ev["past"] or ev["status"] != "scheduled":
            continue
        players_pool = attended[ev["event_id"]]
        if len(players_pool) < 1:
            continue
        candidates = [games_by_id[g] for g in planned[ev["event_id"]]]
        # Games that fit the number of people who came.
        candidates = [g for g in candidates if g["min_players"] <= len(players_pool)]
        if not candidates:
            continue
        t = ev["start"] + timedelta(minutes=rnd.randint(5, 30))
        # 5 to 8 games per night, but no game starts after the night has ended. Together with the
        # table-size rule this gives 539 sessions and 1,945 results on every day the seed runs (NFR-10 and
        # M2 section 7 ask for at least 500 sessions and about 2,000 results, tests/test_plays.py checks it).
        for _ in range(rnd.randint(5, 8)):
            g = rnd.choice(candidates)
            # People prefer a full table: take the larger of two draws within the game's player range.
            most = min(g["max_players"], len(players_pool))
            n = max(rnd.randint(g["min_players"], most), rnd.randint(g["min_players"], most))
            players = rnd.sample(players_pool, n)
            duration = rnd.randint(g["min_playtime"], max(g["min_playtime"], g["max_playtime"]))
            duration = min(duration, 1440)
            cur.execute(
                """INSERT INTO play_sessions (event_id, game_id, recorded_by, started_at,
                                              duration_minutes, notes, created_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING session_id""",
                (ev["event_id"], g["game_id"], rnd.choice(players), t, duration,
                 rnd.choice([None, None, "Çok çekişmeli geçti", "İlk kez oynayanlar vardı",
                             "Kuralları yeniden okuduk", "Rövanş istendi"]),
                 t + timedelta(minutes=duration)),
            )
            session_id = cur.fetchone()[0]
            session_count += 1
            has_score = rnd.random() < 0.8
            scores = {p: rnd.randint(10, 120) for p in players} if has_score else {p: None for p in players}
            if has_score:
                winner = max(players, key=lambda p: scores[p])
            else:
                winner = rnd.choice(players)
            execute_values(
                cur, "INSERT INTO play_results (session_id, user_id, score, is_winner) VALUES %s",
                [(session_id, p, scores[p], p == winner) for p in players],
            )
            result_count += len(players)
            for p in players:
                played_pairs.add((p, g["game_id"], t))
            t += timedelta(minutes=duration + rnd.randint(5, 20))
            if t >= ev["end"]:              # no new game starts after the night is over
                break
    log(f"  play_sessions: {session_count}, play_results: {result_count}")
    return played_pairs


def seed_reviews(cur, played_pairs):
    comments = ["Kesinlikle tekrar oynarım.", "Kuralları biraz karışık ama keyifli.",
                "Kalabalık grupla çok eğlenceli.", "İki kişiyle daha iyi.", "Biraz uzun sürüyor.",
                "Yeni başlayanlar için harika.", "Strateji sevenler için birebir.", "Beklediğim kadar iyi değildi.",
                "Bileşen kalitesi çok iyi.", None, None]
    first_play = {}
    for user_id, game_id, t in played_pairs:
        key = (user_id, game_id)
        if key not in first_play or t < first_play[key]:
            first_play[key] = t
    pairs = sorted(first_play)
    rnd.shuffle(pairs)
    rows = []
    for user_id, game_id in pairs[: int(len(pairs) * 0.35)]:
        t = first_play[(user_id, game_id)] + timedelta(days=rnd.randint(0, 5), hours=rnd.randint(1, 10))
        if t > NOW:
            t = NOW
        rows.append((user_id, game_id, rnd.choices([1, 2, 3, 4, 5], weights=[1, 2, 5, 9, 7])[0],
                     rnd.choice(comments), t, t))
    execute_values(cur, """INSERT INTO game_reviews (user_id, game_id, rating, comment, created_at, updated_at)
                           VALUES %s""", rows, page_size=1000)
    log(f"  game_reviews: {len(rows)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--no-reset", action="store_true", help="do not run db/schema.sql first")
    args = parser.parse_args()

    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn:  # one transaction: either everything is inserted or nothing
            with conn.cursor() as cur:
                if not args.no_reset:
                    log("Recreating tables from db/schema.sql ...")
                    cur.execute((ROOT / "schema.sql").read_text(encoding="utf-8"))
                log("Inserting data ...")
                games = seed_catalog(cur)
                users = seed_users(cur)
                items_by_user = seed_collections(cur, users, games)
                venues = seed_venues(cur, users)
                events = seed_events(cur, users, venues)
                attended, confirmed = seed_registrations(cur, users, events)
                planned = seed_event_games(cur, events, items_by_user, confirmed)
                played = seed_plays(cur, events, games, attended, planned)
                seed_reviews(cur, played)
        log("Done.")
    except psycopg2.Error as e:
        log(f"Seeding failed, nothing was saved: {e}")
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
