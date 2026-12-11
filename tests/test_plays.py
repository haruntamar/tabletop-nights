"""Tests of the plays blueprint (FR-17 - FR-20) against the seeded database.

Needs the database created by `python db/seed.py`. Every test that writes cleans up after itself.
"""

import importlib.util
from pathlib import Path

import pytest

from app import create_app
from app.db import execute, query_all, query_one

NOTE = "pytest play"

# A past scheduled event with an active host and at least 3 participants (confirmed, not marked as no-show).
EVENT_SQL = """
SELECT e.event_id, e.host_id
FROM events e
JOIN users hu ON hu.user_id = e.host_id AND hu.is_active
WHERE e.start_time < now() AND e.status = 'scheduled'
  AND (SELECT COUNT(*) FROM event_registrations r
       WHERE r.event_id = e.event_id AND r.status = 'confirmed'
         AND r.attendance IS DISTINCT FROM 'no_show') >= 3
ORDER BY e.event_id
LIMIT 1
"""


@pytest.fixture
def app():
    application = create_app()
    application.config["CSRF_ENABLED"] = False
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, user_id):
    with client.session_transaction() as sess:
        sess["user_id"] = user_id


def user_id_of(app, username):
    with app.app_context():
        return query_one("SELECT user_id FROM users WHERE username = %s", (username,))["user_id"]


@pytest.fixture
def played_event(app):
    """An event, its host, two other participants, a game for 2-3 players and a user who was not there."""
    with app.app_context():
        event = query_one(EVENT_SQL)
        others = query_all(
            """SELECT r.user_id FROM event_registrations r
               WHERE r.event_id = %s AND r.user_id <> %s AND r.status = 'confirmed'
                 AND r.attendance IS DISTINCT FROM 'no_show'
               ORDER BY r.user_id LIMIT 2""", (event["event_id"], event["host_id"]))
        game = query_one(
            "SELECT game_id FROM games WHERE min_players <= 2 AND max_players >= 3 ORDER BY game_id LIMIT 1")
        outsider = query_one(
            """SELECT u.user_id FROM users u
               WHERE u.is_active AND u.role = 'user' AND u.user_id <> %s
                 AND NOT EXISTS (SELECT 1 FROM event_registrations r
                                 WHERE r.event_id = %s AND r.user_id = u.user_id)
               ORDER BY u.user_id LIMIT 1""", (event["host_id"], event["event_id"]))
    data = {"event_id": event["event_id"], "host": event["host_id"],
            "players": [event["host_id"]] + [o["user_id"] for o in others],
            "game_id": game["game_id"], "outsider": outsider["user_id"]}
    yield data
    with app.app_context():
        execute("DELETE FROM play_sessions WHERE notes = %s", (NOTE,))


def saved_play(app, event_id):
    with app.app_context():
        play = query_one("SELECT session_id, duration_minutes, recorded_by FROM play_sessions "
                         "WHERE event_id = %s AND notes = %s", (event_id, NOTE))
        if play is None:
            return None, []
        results = query_all("SELECT user_id, score, is_winner FROM play_results WHERE session_id = %s "
                            "ORDER BY score DESC NULLS LAST", (play["session_id"],))
    return play, results


def test_statistics_pages_answer(client, app):
    assert client.get("/plays/games").status_code == 200
    with app.app_context():
        top = query_one("SELECT game_id, COUNT(*) AS n FROM play_sessions GROUP BY game_id ORDER BY n DESC LIMIT 1")
        never = query_one("SELECT game_id FROM games g WHERE NOT EXISTS "
                          "(SELECT 1 FROM play_sessions ps WHERE ps.game_id = g.game_id) LIMIT 1")
    page = client.get(f"/plays/games/{top['game_id']}")
    assert page.status_code == 200
    assert b">Plays</dt>" in page.data
    # The catalog's game page shows the same statistics and links to the plays page.
    catalog_page = client.get(f"/games/{top['game_id']}")
    assert catalog_page.status_code == 200
    assert b">Plays</dt>" in catalog_page.data and b"Plays and reviews of this game" in catalog_page.data
    if never:
        assert b"has not been played" in client.get(f"/plays/games/{never['game_id']}").data
        assert b"has not been played" in client.get(f"/games/{never['game_id']}").data
    assert client.get("/plays/games/999999").status_code == 404
    assert client.get("/plays/games?page=999").status_code == 200


def test_seed_has_the_promised_play_records(app):
    with app.app_context():
        assert query_one("SELECT COUNT(*) AS n FROM play_sessions")["n"] >= 500
        assert query_one("SELECT COUNT(*) AS n FROM play_results")["n"] >= 1800
        # exactly one winner in every session
        assert query_one(
            """SELECT COUNT(*) AS n FROM (
                   SELECT session_id FROM play_results GROUP BY session_id
                   HAVING COUNT(*) FILTER (WHERE is_winner) <> 1) x""")["n"] == 0


def test_dashboard(client, app):
    assert client.get("/plays/").status_code == 302          # login needed
    with app.app_context():
        # Suspended users cannot log in, so the most active player is chosen among active accounts.
        most_active = query_one(
            """SELECT pr.user_id, COUNT(*) AS n
               FROM play_results pr JOIN users u ON u.user_id = pr.user_id
               WHERE u.is_active
               GROUP BY pr.user_id ORDER BY n DESC, pr.user_id LIMIT 1""")
    login(client, most_active["user_id"])
    page = client.get("/plays/")
    assert page.status_code == 200
    assert b"My games" in page.data and b"Win rate" in page.data


def test_record_edit_delete_a_play(client, app, played_event):
    ev = played_event
    a, b, c = ev["players"]
    login(client, ev["host"])
    assert client.get(f"/plays/events/{ev['event_id']}/new").status_code == 200

    # Record: no winner chosen, so the highest score wins.
    response = client.post(f"/plays/events/{ev['event_id']}/new", data={
        "game_id": ev["game_id"], "duration": "45", "notes": NOTE, "players": [a, b, c],
        f"score_{a}": "30", f"score_{b}": "20", f"score_{c}": "10"})
    assert response.status_code == 302
    play, results = saved_play(app, ev["event_id"])
    assert play["recorded_by"] == ev["host"] and play["duration_minutes"] == 45
    saved = [(r["user_id"], r["score"], r["is_winner"]) for r in results]
    assert saved == [(a, 30, True), (b, 20, False), (c, 10, False)]
    session_id = play["session_id"]
    assert client.get(f"/plays/{session_id}").status_code == 200
    assert client.get(f"/plays/events/{ev['event_id']}").status_code == 200

    # Edit: results are replaced.
    response = client.post(f"/plays/{session_id}/edit", data={
        "game_id": ev["game_id"], "duration": "50", "notes": NOTE, "players": [a, b],
        f"score_{a}": "5", f"score_{b}": "3", "winner": b})
    assert response.status_code == 302
    play, results = saved_play(app, ev["event_id"])
    assert play["duration_minutes"] == 50
    assert {(r["user_id"], r["is_winner"]) for r in results} == {(a, False), (b, True)}

    # Someone who was not at the event can neither edit nor delete it.
    login(client, ev["outsider"])
    assert client.get(f"/plays/{session_id}/edit").status_code == 403
    assert client.post(f"/plays/{session_id}/delete").status_code == 403
    assert saved_play(app, ev["event_id"])[0] is not None

    # Delete: the results go with the session (ON DELETE CASCADE).
    login(client, ev["host"])
    assert client.post(f"/plays/{session_id}/delete").status_code == 302
    assert saved_play(app, ev["event_id"])[0] is None
    with app.app_context():
        assert query_one("SELECT COUNT(*) AS n FROM play_results WHERE session_id = %s", (session_id,))["n"] == 0


def test_play_rules(client, app, played_event):
    ev = played_event
    a, b, _ = ev["players"]
    url = f"/plays/events/{ev['event_id']}/new"

    # Not a participant: sent back to the event page, nothing saved.
    login(client, ev["outsider"])
    response = client.post(url, data={"game_id": ev["game_id"], "notes": NOTE, "players": [a, b], "winner": a})
    assert response.status_code == 302 and response.headers["Location"].endswith(f"/plays/events/{ev['event_id']}")
    assert saved_play(app, ev["event_id"])[0] is None

    login(client, ev["host"])
    # A tie without a chosen winner.
    page = client.post(url, data={"game_id": ev["game_id"], "notes": NOTE, "players": [a, b],
                                  f"score_{a}": "7", f"score_{b}": "7"})
    assert page.status_code == 200 and b"Choose the winner" in page.data
    # A player who is not a participant of the event: the whole transaction is rolled back.
    page = client.post(url, data={"game_id": ev["game_id"], "notes": NOTE,
                                  "players": [a, ev["outsider"]], "winner": a})
    assert page.status_code == 200 and b"participant of this game night" in page.data
    # More players than the game allows.
    with app.app_context():
        small = query_one("SELECT game_id FROM games WHERE max_players = 2 ORDER BY game_id LIMIT 1")
    if small:
        page = client.post(url, data={"game_id": small["game_id"], "notes": NOTE,
                                      "players": ev["players"], "winner": a})
        assert page.status_code == 200 and b"3 were chosen" in page.data
    assert saved_play(app, ev["event_id"])[0] is None


def test_reviews(client, app):
    with app.app_context():
        pair = query_one(
            """SELECT pr.user_id, ps.game_id
               FROM play_results pr
               JOIN play_sessions ps ON ps.session_id = pr.session_id
               JOIN users u ON u.user_id = pr.user_id
               WHERE u.is_active AND u.role = 'user'
                 AND NOT EXISTS (SELECT 1 FROM game_reviews gr
                                 WHERE gr.user_id = pr.user_id AND gr.game_id = ps.game_id)
               ORDER BY pr.user_id, ps.game_id LIMIT 1""")
        stranger = query_one(
            """SELECT u.user_id FROM users u
               WHERE u.is_active AND u.role = 'user'
                 AND NOT EXISTS (SELECT 1 FROM play_results pr
                                 JOIN play_sessions ps ON ps.session_id = pr.session_id
                                 WHERE pr.user_id = u.user_id AND ps.game_id = %s)
                 AND NOT EXISTS (SELECT 1 FROM game_reviews gr
                                 WHERE gr.user_id = u.user_id AND gr.game_id = %s)
               ORDER BY u.user_id LIMIT 1""", (pair["game_id"], pair["game_id"]))
    user_id, game_id = pair["user_id"], pair["game_id"]
    url = f"/plays/games/{game_id}"

    def reviews_of(uid):
        with app.app_context():
            return query_all("SELECT rating, comment FROM game_reviews WHERE user_id = %s AND game_id = %s",
                             (uid, game_id))

    try:
        # Never played the game: nothing is inserted.
        login(client, stranger["user_id"])
        client.post(f"{url}/review", data={"rating": "5", "comment": "pytest"})
        assert reviews_of(stranger["user_id"]) == []

        # Played it: write, then edit. Still one row (primary key user_id, game_id).
        login(client, user_id)
        assert b"Save my review" in client.get(url).data
        client.post(f"{url}/review", data={"rating": "4", "comment": "pytest"})
        assert [dict(r) for r in reviews_of(user_id)] == [{"rating": 4, "comment": "pytest"}]
        client.post(f"{url}/review", data={"rating": "2", "comment": ""})
        assert [dict(r) for r in reviews_of(user_id)] == [{"rating": 2, "comment": None}]
        client.post(f"{url}/review", data={"rating": "9"})          # refused by the form check
        assert reviews_of(user_id)[0]["rating"] == 2

        # Another normal user cannot remove it; an admin can.
        login(client, stranger["user_id"])
        assert client.post(f"{url}/reviews/{user_id}/delete").status_code == 403
        assert len(reviews_of(user_id)) == 1
        login(client, user_id_of(app, "admin"))
        assert client.post(f"{url}/reviews/{user_id}/delete").status_code == 302
        assert reviews_of(user_id) == []

        # Own review: write again and delete it.
        login(client, user_id)
        client.post(f"{url}/review", data={"rating": "3"})
        assert len(reviews_of(user_id)) == 1
        client.post(f"{url}/review/delete")
        assert reviews_of(user_id) == []
    finally:
        with app.app_context():
            execute("DELETE FROM game_reviews WHERE game_id = %s AND user_id IN (%s, %s) AND comment = 'pytest'",
                    (game_id, user_id, stranger["user_id"]))
            execute("DELETE FROM game_reviews WHERE game_id = %s AND user_id = %s", (game_id, user_id))


def test_report_screenshot_pages_render(app):
    """scripts/screenshots.py renders the seven pages of the report and saves nothing."""
    path = Path(__file__).resolve().parent.parent / "scripts" / "screenshots.py"
    spec = importlib.util.spec_from_file_location("screenshots", path)
    screenshots = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(screenshots)
    with app.app_context():
        before = query_one("SELECT COUNT(*) AS n FROM play_sessions")["n"]
    pages = dict(screenshots.render_pages(app))
    assert len(pages) == 7
    assert "My dashboard" in pages["01-dashboard.html"]
    assert "Plays (" in pages["02-event-plays.html"]
    assert "Choose the winner" in pages["03-record-play-validation.html"]
    assert "Winner" in pages["04-play-detail.html"]
    assert "Most played games" in pages["05-most-played.html"]
    assert "Save my review" in pages["06-game-statistics-review-form.html"]
    assert "Remove" in pages["07-game-statistics-admin.html"]
    with app.app_context():
        assert query_one("SELECT COUNT(*) AS n FROM play_sessions")["n"] == before
