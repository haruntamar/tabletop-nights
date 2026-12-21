"""Tests for the registrations blueprint (FR-13 - FR-16, Q-06, Q-07; issue #27 & M3 feedback).

Needs the database created by `python db/seed.py`. Every test that writes cleans up after itself.
"""

import pytest

from app import create_app
from app.db import execute, query_one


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


def create_temp_user(app, username, experience_level="beginner"):
    with app.app_context():
        execute("DELETE FROM users WHERE username = %s", (username,))
        uid = execute(
            """INSERT INTO users (username, email, password_hash)
               VALUES (%s, lower(%s), 'scrypt:32768:8:1$test$hash')
               RETURNING user_id""",
            (username, f"{username}@example.com"),
            returning=True,
        )["user_id"]
        execute(
            """INSERT INTO user_profiles (user_id, display_name, district, experience_level)
               VALUES (%s, %s, 'Kadıköy', %s)""",
            (uid, f"User {username}", experience_level),
        )
        return uid


def create_temp_event(app, host_id, max_players=2, experience_level="any", past=False, status="scheduled"):
    with app.app_context():
        venue_id = query_one(
            "SELECT venue_id FROM venues WHERE capacity >= %s ORDER BY venue_id LIMIT 1",
            (max_players,),
        )["venue_id"]
        if past:
            start_expr = "now() - interval '3 days'"
            end_expr = "now() - interval '3 days' + interval '2 hours'"
        else:
            start_expr = "now() + interval '3 days'"
            end_expr = "now() + interval '3 days' + interval '2 hours'"
        event_id = execute(
            f"""INSERT INTO events (host_id, venue_id, title, start_time, end_time,
                                    max_players, experience_level, status)
                VALUES (%s, %s, 'Pytest Reg Event', {start_expr}, {end_expr}, %s, %s, %s)
                RETURNING event_id""",
            (host_id, venue_id, max_players, experience_level, status),
            returning=True,
        )["event_id"]
        execute(
            "INSERT INTO event_registrations (event_id, user_id, status) VALUES (%s, %s, 'confirmed')",
            (event_id, host_id),
        )
        return event_id


def cleanup(app, event_ids=(), usernames=()):
    with app.app_context():
        for eid in event_ids:
            if eid is not None:
                execute("DELETE FROM events WHERE event_id = %s", (eid,))
        for uname in usernames:
            execute("DELETE FROM users WHERE username = %s", (uname,))


# ---------------------------------------------------------------------------
# Page access and 404
# ---------------------------------------------------------------------------
def test_participants_page_and_404(client, app):
    assert client.get("/events/999999/participants").status_code == 404
    with app.app_context():
        ev = query_one("SELECT event_id, host_id FROM events ORDER BY event_id LIMIT 1")
    res = client.get(f"/events/{ev['event_id']}/participants")
    assert res.status_code == 200
    login(client, ev["host_id"])
    host_res = client.get(f"/events/{ev['event_id']}/participants")
    assert host_res.status_code == 200


# ---------------------------------------------------------------------------
# FR-14: Experience level enforcement (#27 / M3 feedback)
# ---------------------------------------------------------------------------
def test_register_enforces_experience_level(client, app):
    host = create_temp_user(app, "pytest_reg_host_lvl", "experienced")
    beginner = create_temp_user(app, "pytest_reg_beg", "beginner")
    experienced = create_temp_user(app, "pytest_reg_exp", "experienced")
    event_id = None
    try:
        event_id = create_temp_event(app, host, max_players=3, experience_level="experienced")

        # Beginner must be refused on an 'experienced' game night
        login(client, beginner)
        res = client.post(f"/events/{event_id}/register", follow_redirects=True)
        assert res.status_code == 200
        assert b"This game night is for experienced players" in res.data
        with app.app_context():
            row = query_one(
                "SELECT status FROM event_registrations WHERE event_id = %s AND user_id = %s",
                (event_id, beginner),
            )
        assert row is None

        # Experienced player is allowed
        login(client, experienced)
        ok = client.post(f"/events/{event_id}/register", follow_redirects=True)
        assert ok.status_code == 200
        assert b"You are registered." in ok.data
        with app.app_context():
            row = query_one(
                "SELECT status FROM event_registrations WHERE event_id = %s AND user_id = %s",
                (event_id, experienced),
            )
        assert row["status"] == "confirmed"
    finally:
        cleanup(app, [event_id], ["pytest_reg_host_lvl", "pytest_reg_beg", "pytest_reg_exp"])


# ---------------------------------------------------------------------------
# FR-14 & FR-15: Register, waitlist, cancel, promotion, re-register
# ---------------------------------------------------------------------------
def test_register_waitlist_cancel_and_promote(client, app):
    host = create_temp_user(app, "pytest_reg_host_wl", "beginner")
    u1 = create_temp_user(app, "pytest_reg_u1", "beginner")
    u2 = create_temp_user(app, "pytest_reg_u2", "beginner")
    event_id = None
    try:
        event_id = create_temp_event(app, host, max_players=2, experience_level="any")

        # u1 takes the 2nd (last) confirmed seat
        login(client, u1)
        r1 = client.post(f"/events/{event_id}/register", follow_redirects=True)
        assert b"You are registered." in r1.data

        # Duplicate registration is refused
        dup = client.post(f"/events/{event_id}/register", follow_redirects=True)
        assert b"already registered" in dup.data

        # u2 joins waitlist at position 1
        login(client, u2)
        r2 = client.post(f"/events/{event_id}/register", follow_redirects=True)
        assert b"number 1 on the waitlist" in r2.data

        # Host cannot cancel own registration
        login(client, host)
        host_cancel = client.post(f"/events/{event_id}/cancel", follow_redirects=True)
        assert b"host cannot cancel" in host_cancel.data.lower()

        # u1 cancels -> u2 is automatically promoted to confirmed
        login(client, u1)
        client.post(f"/events/{event_id}/cancel", follow_redirects=True)
        with app.app_context():
            s1 = query_one(
                "SELECT status FROM event_registrations WHERE event_id = %s AND user_id = %s",
                (event_id, u1),
            )["status"]
            s2 = query_one(
                "SELECT status FROM event_registrations WHERE event_id = %s AND user_id = %s",
                (event_id, u2),
            )["status"]
        assert s1 == "cancelled"
        assert s2 == "confirmed"

        # u1 re-registers via ON CONFLICT -> goes to waitlist since event is full again
        r1_again = client.post(f"/events/{event_id}/register", follow_redirects=True)
        assert b"waitlist" in r1_again.data
    finally:
        cleanup(app, [event_id], ["pytest_reg_host_wl", "pytest_reg_u1", "pytest_reg_u2"])


# ---------------------------------------------------------------------------
# FR-16: Host removes participant (promotes waitlist) & marks attendance
# ---------------------------------------------------------------------------
def test_host_remove_participant_and_attendance(client, app):
    host = create_temp_user(app, "pytest_reg_host_16", "beginner")
    u1 = create_temp_user(app, "pytest_reg_16_u1", "beginner")
    u2 = create_temp_user(app, "pytest_reg_16_u2", "beginner")
    future_ev = None
    past_ev = None
    try:
        future_ev = create_temp_event(app, host, max_players=2, experience_level="any", past=False)
        login(client, u1)
        client.post(f"/events/{future_ev}/register")
        login(client, u2)
        client.post(f"/events/{future_ev}/register")

        # Non-host cannot remove u1
        client.post(f"/events/{future_ev}/participants/{u1}/remove")
        with app.app_context():
            assert query_one(
                "SELECT status FROM event_registrations WHERE event_id = %s AND user_id = %s",
                (future_ev, u1),
            )["status"] == "confirmed"

        # Host removes u1 -> u2 is promoted
        login(client, host)
        rem = client.post(f"/events/{future_ev}/participants/{u1}/remove", follow_redirects=True)
        assert b"Participant removed." in rem.data
        with app.app_context():
            assert query_one(
                "SELECT COUNT(*) AS n FROM event_registrations WHERE event_id = %s AND user_id = %s",
                (future_ev, u1),
            )["n"] == 0
            assert query_one(
                "SELECT status FROM event_registrations WHERE event_id = %s AND user_id = %s",
                (future_ev, u2),
            )["status"] == "confirmed"

        # Attendance on a past event
        past_ev = create_temp_event(app, host, max_players=3, experience_level="any", past=True)
        with app.app_context():
            execute(
                "INSERT INTO event_registrations (event_id, user_id, status) VALUES (%s, %s, 'confirmed')",
                (past_ev, u1),
            )
        att = client.post(
            f"/events/{past_ev}/participants/{u1}/attendance",
            data={"attendance": "attended"},
            follow_redirects=True,
        )
        assert b"Attendance saved." in att.data
        with app.app_context():
            assert query_one(
                "SELECT attendance FROM event_registrations WHERE event_id = %s AND user_id = %s",
                (past_ev, u1),
            )["attendance"] == "attended"
    finally:
        cleanup(app, [future_ev, past_ev], ["pytest_reg_host_16", "pytest_reg_16_u1", "pytest_reg_16_u2"])


# ---------------------------------------------------------------------------
# FR-13: Offer, approve, reject and remove games for an event
# ---------------------------------------------------------------------------
def test_event_games_offer_approve_and_remove(client, app):
    host = create_temp_user(app, "pytest_reg_host_13", "beginner")
    guest = create_temp_user(app, "pytest_reg_guest_13", "beginner")
    event_id = None
    try:
        event_id = create_temp_event(app, host, max_players=3, experience_level="any")
        with app.app_context():
            game_id = query_one("SELECT game_id FROM games ORDER BY game_id LIMIT 1")["game_id"]
            item_id = execute(
                "INSERT INTO collection_items (user_id, game_id, condition) VALUES (%s, %s, 'good') RETURNING item_id",
                (guest, game_id),
                returning=True,
            )["item_id"]

        # Unregistered guest cannot offer
        login(client, guest)
        client.post(f"/events/{event_id}/games/offer", data={"item_id": item_id})
        with app.app_context():
            assert query_one(
                "SELECT COUNT(*) AS n FROM event_games WHERE event_id = %s AND item_id = %s",
                (event_id, item_id),
            )["n"] == 0

        # Confirmed guest offers -> pending
        client.post(f"/events/{event_id}/register")
        off = client.post(f"/events/{event_id}/games/offer", data={"item_id": item_id}, follow_redirects=True)
        assert b"Game offered." in off.data
        with app.app_context():
            assert query_one(
                "SELECT status FROM event_games WHERE event_id = %s AND item_id = %s",
                (event_id, item_id),
            )["status"] == "pending"

        # Host approves
        login(client, host)
        app_res = client.post(f"/events/{event_id}/games/{item_id}/approve", follow_redirects=True)
        assert b"Game approved." in app_res.data
        with app.app_context():
            assert query_one(
                "SELECT status FROM event_games WHERE event_id = %s AND item_id = %s",
                (event_id, item_id),
            )["status"] == "approved"

        # Host removes offered game
        del_res = client.post(f"/events/{event_id}/games/{item_id}/delete", follow_redirects=True)
        assert b"Game removed from the list." in del_res.data
        with app.app_context():
            assert query_one(
                "SELECT COUNT(*) AS n FROM event_games WHERE event_id = %s AND item_id = %s",
                (event_id, item_id),
            )["n"] == 0
    finally:
        cleanup(app, [event_id], ["pytest_reg_host_13", "pytest_reg_guest_13"])
