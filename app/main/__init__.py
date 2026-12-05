"""Home page (shared): what is happening in the community, drawn from the database. The SQL is in queries.py.

The functions below only turn rows into shapes and words: the seats around a table, the rows of the board,
the weeks of the calendar, "in 3 days". They contain no SQL. The words follow docs/Glossary.md.
"""

import math
import time
from datetime import timedelta

from flask import Blueprint, jsonify, render_template, request, url_for

from ..plays import queries as play_queries
from . import queries

bp = Blueprint("main", __name__)

BOARD_ROWS = [3, 4, 5, 4, 3]          # 19 hexagons, the shape of a classic game board
ACTIVITY_WEEKS = 26
PLAYER_COUNTS = range(1, 7)            # the choices of "What to play tonight", one face of a die each
NUMBER_WORDS = ["no", "one", "two", "three", "four", "five", "six"]
# The level of a game night in words. "any" is the default and gets no tag, so a tag marks a restriction.
LEVELS = {"beginner": "For beginners", "intermediate": "For intermediate players",
          "experienced": "For experienced players"}


def _seats(night):
    """The seats around the table of one game night. Confirmed registrations fill them in order."""
    n = night["max_players"]
    radius = max(2.6, min(7.0, 2 * math.pi * 44 / n * 0.34))
    seats = []
    for i in range(n):
        angle = 2 * math.pi * i / n - math.pi / 2
        seats.append({"x": round(60 + 44 * math.cos(angle), 2), "y": round(60 + 44 * math.sin(angle), 2),
                      "r": round(radius, 2), "taken": i < night["confirmed"]})
    return seats


def _when(start, now):
    """How far away a game night is, in words: "Within the hour", "In 5 hours", "Tomorrow", "In 3 days"."""
    hours = (start - now).total_seconds() / 3600
    if hours < 1:
        return "Within the hour"
    if hours < 24 and start.date() == now.date():
        return f"In {int(hours)} hour{'s' if int(hours) != 1 else ''}"
    days = (start.date() - now.date()).days
    return "Tomorrow" if days == 1 else f"In {days} days"


def _heat(counts):
    """Colour 1-5 for each play count, from the fewest to the most plays among the shown games.

    Equal counts get the same colour. The distinct counts are spread over the five colours, so the whole
    scale is used even when the shown games were all played about as often."""
    levels = sorted(set(counts))
    if len(levels) <= 1:
        return {c: 5 for c in levels}
    return {c: 1 + round(4 * i / (len(levels) - 1)) for i, c in enumerate(levels)}


def _board(games):
    """The most played games as rows of hexagons. `heat` 1-5 says how often a game was played."""
    heat = _heat([g["times_played"] for g in games])
    tiles = [{"rank": i + 1, "game_id": g["game_id"], "name": g["name"], "times_played": g["times_played"],
              "avg_players": g["avg_players"], "top_winners": g["top_winners"],
              "heat": heat[g["times_played"]]} for i, g in enumerate(games)]
    rows, start = [], 0
    for size in BOARD_ROWS:
        if start >= len(tiles):
            break
        rows.append(tiles[start:start + size])
        start += size
    return rows


def _calendar(days, today):
    """Weeks of seven squares, Monday first, ending with the current week."""
    by_day = {d["day"]: d for d in days}
    top = max((d["plays"] for d in days), default=1)
    first = today - timedelta(days=today.weekday()) - timedelta(weeks=ACTIVITY_WEEKS - 1)
    weeks, months, last_month = [], [], None
    for w in range(ACTIVITY_WEEKS):
        week = []
        for d in range(7):
            day = first + timedelta(days=7 * w + d)
            row = by_day.get(day)
            plays = row["plays"] if row else 0
            week.append({"day": day, "plays": plays, "games": row["games"] if row else 0, "future": day > today,
                         "level": 0 if not plays else 1 + min(3, int(3 * plays / top))})
        weeks.append(week)
        month = week[0]["day"].strftime("%b")
        months.append(month if month != last_month else "")
        last_month = month
    total = sum(d["plays"] for d in days)
    return {"weeks": weeks, "months": months, "total": total, "active_days": len(days),
            "per_day": round(total / len(days), 1) if days else 0,
            "busiest": max(days, key=lambda d: d["plays"]) if days else None}


def _plural(n, word, words=None):
    return f"{n} {word if n == 1 else (words or word + 's')}"


def _suggestion(game, players):
    """A suggested game as plain values, for the page and for the JSON answer of /suggest."""
    who = f"{NUMBER_WORDS[players]} player{'s' if players != 1 else ''}"
    if game is None:
        return {"players": players, "who": who, "game": None}

    def span(low, high):
        return str(low) if low == high else f"{low}–{high}"

    owners, played = game["owners"], game["times_played"]
    rating = float(game["avg_rating"]) if game["avg_rating"] is not None else None
    facts = [f"{span(game['min_players'], game['max_players'])} players",
             f"{span(game['min_playtime'], game['max_playtime'])} min", f"Ages {game['min_age']}+"]
    if rating is not None:
        facts.append(f"★ {rating:.1f}")
    return {"players": players, "who": who, "game": {
        "game_id": game["game_id"], "name": game["name"], "year": game["publication_year"],
        "categories": game["categories"], "owners": owners, "times_played": played, "rating": rating,
        "candidates": game["candidates"],
        # The same values in words, so that the page and home.js say them the same way.
        "facts": facts,
        "notes": [f"Owned by {_plural(owners, 'member')}",
                  f"Played {_plural(played, 'time')} here" if played else "Not played here yet"],
        "drawn": f"Drawn from {_plural(game['candidates'], 'game')} that members own and that suit {who}.",
        "url": url_for("catalog.game_detail", game_id=game["game_id"]),
    }}


@bp.route("/")
def index():
    started = time.perf_counter()
    counts = queries.table_counts()
    info = queries.database_info()
    rows = {c["table_name"]: c["row_count"] for c in counts}
    now = info["now"]

    nights = queries.next_events()
    for n in nights:
        n["seats"] = _seats(n)
        n["when"] = _when(n["start_time"], now)
        n["level"] = LEVELS.get(n["experience_level"])

    fame = queries.hall_of_fame()
    top_wins = max((p["wins"] for p in fame), default=1) or 1
    for p in fame:
        p["bar"] = round(100 * p["wins"] / top_wins)

    board = _board(play_queries.most_played_games(1, sum(BOARD_ROWS)))          # Q-08
    calendar = _calendar(queries.activity(ACTIVITY_WEEKS), now.date())
    feed = queries.recent_plays()
    tonight = _suggestion(queries.random_game(4), 4)
    statements = 8                                  # the queries above, each run once for this page
    elapsed_ms = round((time.perf_counter() - started) * 1000)

    return render_template(
        "index.html", counts=counts, info=info, upcoming=nights, statements=statements, elapsed_ms=elapsed_ms,
        # One number for each area of the project, in the colour of that area (app.css).
        stats=[("members", rows["users"]), ("games in the catalog", rows["games"]), ("game nights", rows["events"]),
               ("registrations", rows["event_registrations"]), ("plays", rows["play_sessions"])],
        board=board, calendar=calendar, feed=feed, fame=fame, total_rows=sum(rows.values()),
        tonight=tonight, player_counts=PLAYER_COUNTS,
        # The statements behind the sections, shown on the page on request.
        sql={"nights": queries.NEXT_EVENTS_SQL, "board": play_queries.GAME_STATS_SQL,
             "season": queries.ACTIVITY_SQL, "feed": queries.RECENT_PLAYS_SQL,
             "fame": queries.HALL_OF_FAME_SQL, "tonight": queries.RANDOM_GAME_SQL},
    )


@bp.route("/suggest")
def suggest():
    """What to play tonight: a random game that a member owns and that suits the given number of players."""
    players = request.args.get("players", type=int)
    if players is None or players not in PLAYER_COUNTS:
        return jsonify(error="players must be a number from 1 to 6"), 400
    return jsonify(_suggestion(queries.random_game(players), players))
