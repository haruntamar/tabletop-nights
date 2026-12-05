"""Tests of the home page against the seeded database. Every section is drawn from live rows."""

import re

import pytest

from app import create_app
from app.db import query_one


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app):
    return app.test_client()


def test_home_page_draws_every_section(client, app):
    page = client.get("/")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    with app.app_context():
        games = query_one("SELECT COUNT(*) AS n FROM games")["n"]
        upcoming = query_one("SELECT COUNT(*) AS n FROM events WHERE status = 'scheduled' AND start_time > now()")["n"]
        played = query_one("SELECT COUNT(DISTINCT game_id) AS n FROM play_sessions")["n"]
    assert f"Browse {games:,} games" in html
    assert html.count('class="night panel') == min(6, upcoming)          # one card per upcoming game night
    assert html.count('class="hex h') == min(19, played)                 # the board: the most played games
    assert html.count('class="cal-week"') == 26                          # the calendar: 26 weeks
    assert html.count('<span class="cal-cell') == 26 * 7 + 5             # ... of 7 days, plus the key
    assert html.count('class="sql"') == 6                                # every section shows its SQL
    assert "RANK() OVER (PARTITION BY game_id" in html                   # Q-08 is on the page
    assert "event_registrations" in html                                 # database status


def test_seat_map_matches_the_registrations(client, app):
    """The dots of the first game night are its seats, and the filled ones are its confirmed registrations."""
    with app.app_context():
        event = query_one(
            """SELECT e.max_players,
                      (SELECT COUNT(*) FROM event_registrations r
                       WHERE r.event_id = e.event_id AND r.status = 'confirmed') AS confirmed
               FROM events e
               WHERE e.status = 'scheduled' AND e.start_time > now()
               ORDER BY e.start_time, e.event_id LIMIT 1""")
    html = client.get("/").get_data(as_text=True)
    first = html.split('class="night panel', 2)[1].split("</article>")[0]
    assert first.count('class="seat ') == event["max_players"]
    assert first.count('class="seat taken"') == event["confirmed"]
    assert f">{event['confirmed']}/{event['max_players']}<" in first


def test_calendar_heading_counts_the_plays_in_its_squares(client):
    """The total above the calendar is the sum of the plays of the days it shows, not of a longer range."""
    html = client.get("/").get_data(as_text=True)
    total = int(re.search(r"([\d,]+) plays in the last 26 weeks", html).group(1).replace(",", ""))
    squares = re.findall(r'class="cal-cell l\d"\s+title="[^"]*, (\d+) plays? of', html)
    assert sum(int(n) for n in squares) == total


def test_suggestion_is_a_game_that_fits(client, app):
    for players in range(1, 7):
        answer = client.get(f"/suggest?players={players}")
        assert answer.status_code == 200
        data = answer.get_json()
        assert data["players"] == players
        with app.app_context():
            # only games that an active member owns are in the draw
            fitting = query_one(
                """SELECT COUNT(*) AS n FROM games g
                   WHERE %s BETWEEN g.min_players AND g.max_players
                     AND EXISTS (SELECT 1 FROM collection_items ci JOIN users u ON u.user_id = ci.user_id
                                 WHERE ci.game_id = g.game_id AND u.is_active)""", (players,))["n"]
        if fitting == 0:
            assert data["game"] is None
            continue
        game = data["game"]
        assert game["candidates"] == fitting
        assert game["owners"] >= 1
        assert game["drawn"].startswith(f"Drawn from {fitting} game")      # the sentence says the same number
        with app.app_context():
            row = query_one("SELECT min_players, max_players FROM games WHERE name = %s "
                            "AND %s BETWEEN min_players AND max_players", (game["name"], players))
        assert row is not None, f"{game['name']} does not fit {players} players"
        assert client.get(game["url"]).status_code == 200


def test_suggestion_refuses_other_numbers(client):
    for bad in ("0", "7", "abc", ""):
        assert client.get(f"/suggest?players={bad}").status_code == 400
    assert client.get("/suggest").status_code == 400


def test_static_files_are_served(client):
    for path in ("/static/css/app.css", "/static/js/app.js", "/static/js/home.js"):
        assert client.get(path).status_code == 200
