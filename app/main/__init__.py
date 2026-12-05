"""Home page (shared): the community at a glance, drawn from live data. The SQL is in queries.py.

The functions below only turn rows into shapes: seats around a table, a board of hexagons, a calendar
of squares. They contain no SQL.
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


def _seats(event):
    """Seats around a round table for one event: confirmed seats are filled, the rest are free."""
    n = event["max_players"]
    radius = max(2.6, min(7.0, 2 * math.pi * 44 / n * 0.34))
    seats = []
    for i in range(n):
        angle = 2 * math.pi * i / n - math.pi / 2
        seats.append({"x": round(60 + 44 * math.cos(angle), 2), "y": round(60 + 44 * math.sin(angle), 2),
                      "r": round(radius, 2), "taken": i < event["confirmed"]})
    return seats


def _when(start, now):
    """'in 3 days', 'tomorrow', 'in 5 hours': how far away an event is."""
    hours = (start - now).total_seconds() / 3600
    if hours < 1:
        return "starting now"
    if hours < 24:
        return f"in {int(hours)} hour{'s' if int(hours) != 1 else ''}"
    days = (start.date() - now.date()).days
    return "tomorrow" if days == 1 else f"in {days} days"


def _heat(counts):
    """Colour 1-5 for each play count, from the fewest to the most plays among the shown games.

    Equal counts get the same colour. The distinct counts are spread over the five colours, so the whole
    scale is used even when the shown games were all played about as often."""
    levels = sorted(set(counts))
    if len(levels) <= 1:
        return {c: 5 for c in levels}
    return {c: 1 + round(4 * i / (len(levels) - 1)) for i, c in enumerate(levels)}


def _board(games):
    """The most played games as rows of hexagons; `heat` 1-5 says how often a game was played."""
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
    return {"weeks": weeks, "months": months, "total": sum(d["plays"] for d in days),
            "active_days": len(days), "busiest": max(days, key=lambda d: d["plays"]) if days else None}


def _suggestion(game, players):
    """A drawn game as plain values, for the page and for the JSON answer of /roll."""
    if game is None:
        return {"players": players, "game": None}

    def span(low, high):
        return str(low) if low == high else f"{low}–{high}"

    return {"players": players, "game": {
        "name": game["name"], "year": game["publication_year"],
        "players": span(game["min_players"], game["max_players"]),
        "minutes": span(game["min_playtime"], game["max_playtime"]),
        "age": game["min_age"], "categories": game["categories"],
        "owners": game["owners"], "times_played": game["times_played"],
        "rating": float(game["avg_rating"]) if game["avg_rating"] is not None else None,
        "candidates": game["candidates"],
        "url": url_for("catalog.game_detail", game_id=game["game_id"]),
    }}


@bp.route("/")
def index():
    started = time.perf_counter()
    counts = queries.table_counts()
    info = queries.database_info()
    rows = {c["table_name"]: c["row_count"] for c in counts}
    now = info["now"]

    events = queries.next_events()
    for e in events:
        e["seats"] = _seats(e)
        e["when"] = _when(e["start_time"], now)

    fame = queries.hall_of_fame()
    top_wins = max((p["wins"] for p in fame), default=1) or 1
    for p in fame:
        p["bar"] = round(100 * p["wins"] / top_wins)

    board = _board(play_queries.most_played_games(1, sum(BOARD_ROWS)))          # Q-08
    calendar = _calendar(queries.activity(ACTIVITY_WEEKS), now.date())
    feed = queries.recent_plays()
    first_roll = _suggestion(queries.random_game(4), 4)
    # Eight statements were run for this page; say how long the database and the rendering of rows took.
    elapsed_ms = round((time.perf_counter() - started) * 1000)

    return render_template(
        "index.html", counts=counts, info=info, upcoming=events, statements=8, elapsed_ms=elapsed_ms,
        stats=[("players", rows["users"]), ("games in the catalog", rows["games"]),
               ("game nights", rows["events"]), ("plays recorded", rows["play_sessions"]),
               ("reviews", rows["game_reviews"])],
        board=board, calendar=calendar, feed=feed, fame=fame, total_rows=sum(rows.values()),
        first_roll=first_roll,
        # The statements behind the sections, shown on the page on request.
        sql={"nights": queries.NEXT_EVENTS_SQL, "board": play_queries.GAME_STATS_SQL,
             "season": queries.ACTIVITY_SQL, "feed": queries.RECENT_PLAYS_SQL,
             "fame": queries.HALL_OF_FAME_SQL, "roll": queries.RANDOM_GAME_SQL},
    )


@bp.route("/roll")
def roll():
    """What should we play tonight? A random catalog game for the number of players on the die."""
    players = request.args.get("players", type=int)
    if players is None or not 1 <= players <= 6:
        return jsonify(error="players must be a number from 1 to 6"), 400
    return jsonify(_suggestion(queries.random_game(players), players))
