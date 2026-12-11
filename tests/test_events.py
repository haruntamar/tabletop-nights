"""Venues and events - Muhammet Böler (FR-09 - FR-12, NFR-05, NFR-06, Q-04, Q-05; issues #22 - #26).

Needs the database created by `python db/seed.py`. Every test that writes cleans up after itself.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app import create_app
from app.db import execute, query_one
from app.events import queries

ISTANBUL = ZoneInfo("Europe/Istanbul")


@pytest.fixture
def app():
    application = create_app()
    application.config["CSRF_ENABLED"] = False
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username):
    with client.application.app_context():
        user_id = query_one("SELECT user_id FROM users WHERE username = %s", (username,))["user_id"]
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
    return user_id


def future_times(days_ahead=7, hours=4):
    start = datetime.now(ISTANBUL).replace(second=0, microsecond=0) + timedelta(days=days_ahead)
    end = start + timedelta(hours=hours)
    return start.strftime("%Y-%m-%dT%H:%M"), end.strftime("%Y-%m-%dT%H:%M")


def cleanup(app):
    with app.app_context():
        execute("DELETE FROM events WHERE title LIKE 'Test Event Muhammet%%'")
        execute("DELETE FROM venues WHERE name LIKE 'Test Venue Muhammet%%'")


# --- #22: Venues CRUD (FR-09) ------------------------------------------------------------------

def test_venue_crud_and_permissions(client, app):
    assert client.get("/venues/new").status_code == 302

    login(client, "demo")
    try:
        # Create
        res = client.post("/venues/new", data={
            "name": "Test Venue Muhammet",
            "venue_type": "cafe",
            "city": "İstanbul",
            "district": "Kadıköy",
            "address": "Moda Cad. No: 12",
            "capacity": "12",
        })
        assert res.status_code == 302
        with app.app_context():
            v = query_one("SELECT venue_id, capacity, created_by FROM venues WHERE name = 'Test Venue Muhammet'")
            assert v and v["capacity"] == 12
            vid = v["venue_id"]

        # Invalid capacity & venue_type
        bad = client.post("/venues/new", data={
            "name": "Test Venue Muhammet Bad",
            "venue_type": "invalid",
            "city": "İstanbul",
            "district": "Kadıköy",
            "address": "Moda Cad. No: 12",
            "capacity": "101",
        })
        assert bad.status_code == 400
        assert b"Capacity must be at most 100." in bad.data
        assert b"Choose home, cafe, club or other." in bad.data

        # Edit by creator
        res = client.post(f"/venues/{vid}/edit", data={
            "name": "Test Venue Muhammet",
            "venue_type": "cafe",
            "city": "İstanbul",
            "district": "Kadıköy",
            "address": "Moda Cad. No: 14",
            "capacity": "16",
        })
        assert res.status_code == 302
        with app.app_context():
            assert query_one("SELECT capacity FROM venues WHERE venue_id = %s", (vid,))["capacity"] == 16

        # Edit by another user -> 403
        login(client, "admin")
        assert client.get(f"/venues/{vid}/edit").status_code == 403

        # Delete by creator
        login(client, "demo")
        assert client.post(f"/venues/{vid}/delete").status_code == 302
        with app.app_context():
            assert query_one("SELECT 1 FROM venues WHERE venue_id = %s", (vid,)) is None
    finally:
        cleanup(app)


def test_venue_restrict_and_capacity_floor(client, app):
    login(client, "demo")
    try:
        client.post("/venues/new", data={
            "name": "Test Venue Muhammet Restrict",
            "venue_type": "cafe",
            "city": "İstanbul",
            "district": "Kadıköy",
            "address": "Moda Cad. No: 1",
            "capacity": "12",
        })
        with app.app_context():
            vid = query_one("SELECT venue_id FROM venues WHERE name = 'Test Venue Muhammet Restrict'")["venue_id"]

        start, end = future_times()
        res = client.post("/events/new", data={
            "title": "Test Event Muhammet Restrict",
            "venue_id": str(vid),
            "start_time": start,
            "end_time": end,
            "max_players": "8",
            "experience_level": "any",
            "description": "",
        })
        assert res.status_code == 302

        # Lowering venue capacity below 8 is refused by both the form and the DB trigger
        low = client.post(f"/venues/{vid}/edit", data={
            "name": "Test Venue Muhammet Restrict",
            "venue_type": "cafe",
            "city": "İstanbul",
            "district": "Kadıköy",
            "address": "Moda Cad. No: 1",
            "capacity": "6",
        })
        assert low.status_code == 400
        assert b"Capacity cannot be less than 8" in low.data

        # Direct SQL UPDATE on venues.capacity also fails via venues_capacity_check trigger
        import psycopg2
        with app.app_context():
            with pytest.raises(psycopg2.errors.CheckViolation):
                execute("UPDATE venues SET capacity = 6 WHERE venue_id = %s", (vid,))

        # Deleting venue used by event -> RESTRICT flash, venue stays
        res = client.post(f"/venues/{vid}/delete", follow_redirects=True)
        assert b"This venue has events, so it cannot be deleted." in res.data
        with app.app_context():
            assert query_one("SELECT 1 FROM venues WHERE venue_id = %s", (vid,)) is not None
    finally:
        cleanup(app)


# --- #23 & #24: Create, edit, cancel and delete events (FR-10, FR-11) --------------------------

def test_event_lifecycle_and_constraints(client, app):
    assert client.get("/events/new").status_code == 302

    login(client, "demo")
    try:
        with app.app_context():
            venue = query_one(
                "SELECT venue_id, capacity FROM venues WHERE capacity BETWEEN 8 AND 16 ORDER BY venue_id LIMIT 1"
            )
            vid, cap = venue["venue_id"], venue["capacity"]

        start, end = future_times(days_ahead=7, hours=4)

        # Exceeding venue capacity -> trigger events_capacity_check
        over = client.post("/events/new", data={
            "title": "Test Event Muhammet Over",
            "venue_id": str(vid),
            "start_time": start,
            "end_time": end,
            "max_players": str(min(cap + 2, 30)),
            "experience_level": "any",
        })
        assert over.status_code == 400
        assert b"exceeds the selected venue" in over.data

        # End before start
        bad_time = client.post("/events/new", data={
            "title": "Test Event Muhammet Time",
            "venue_id": str(vid),
            "start_time": end,
            "end_time": start,
            "max_players": "6",
            "experience_level": "any",
        })
        assert bad_time.status_code == 400
        assert b"End time must be after start time." in bad_time.data

        # Past start time
        past_start, past_end = future_times(days_ahead=-2, hours=2)
        past = client.post("/events/new", data={
            "title": "Test Event Muhammet Past",
            "venue_id": str(vid),
            "start_time": past_start,
            "end_time": past_end,
            "max_players": "6",
            "experience_level": "any",
        })
        assert past.status_code == 400
        assert b"Start time must be in the future." in past.data

        # Valid create: event + host confirmed registration in one transaction
        res = client.post("/events/new", data={
            "title": "Test Event Muhammet",
            "venue_id": str(vid),
            "start_time": start,
            "end_time": end,
            "max_players": "6",
            "experience_level": "any",
            "description": "Catan night",
        })
        assert res.status_code == 302
        with app.app_context():
            ev = query_one(
                """SELECT e.event_id, e.status, r.status AS host_reg
                   FROM events e
                   JOIN event_registrations r ON r.event_id = e.event_id AND r.user_id = e.host_id
                   WHERE e.title = 'Test Event Muhammet'"""
            )
            assert ev and ev["status"] == "scheduled" and ev["host_reg"] == "confirmed"
            eid = ev["event_id"]

        # Detail page shows 5 free seats and links to participants & plays
        detail = client.get(f"/events/{eid}")
        assert detail.status_code == 200
        assert b"5</strong> free seats" in detail.data
        assert f"/events/{eid}/participants".encode() in detail.data
        assert f"/plays/events/{eid}".encode() in detail.data

        # Host edits event
        res = client.post(f"/events/{eid}/edit", data={
            "title": "Test Event Muhammet Edited",
            "venue_id": str(vid),
            "start_time": start,
            "end_time": end,
            "max_players": "8",
            "experience_level": "beginner",
            "description": "Updated",
        })
        assert res.status_code == 302
        with app.app_context():
            updated = query_one("SELECT title, max_players FROM events WHERE event_id = %s", (eid,))
            assert updated["title"] == "Test Event Muhammet Edited" and updated["max_players"] == 8

        # Normal user cannot delete -> 403
        assert client.post(f"/events/{eid}/delete").status_code == 403

        # Host cancels event -> status='cancelled', stays visible, registrations remain, gone from /events/
        res = client.post(f"/events/{eid}/cancel-event")
        assert res.status_code == 302
        with app.app_context():
            row = query_one(
                """SELECT e.status, COUNT(r.user_id) AS regs
                   FROM events e LEFT JOIN event_registrations r ON r.event_id = e.event_id
                   WHERE e.event_id = %s GROUP BY e.event_id""",
                (eid,),
            )
            assert row["status"] == "cancelled" and row["regs"] >= 1
        assert b"Test Event Muhammet Edited" not in client.get("/events/").data
        assert b"Test Event Muhammet Edited" in client.get("/events/?status=cancelled").data
        assert b"Test Event Muhammet Edited" in client.get("/events/?status=all").data

        # Cancelling an already-cancelled event warns cleanly
        again = client.post(f"/events/{eid}/cancel-event", follow_redirects=True)
        assert b"This event is already cancelled." in again.data

        # Admin deletes event -> CASCADE
        login(client, "admin")
        assert client.post(f"/events/{eid}/delete").status_code == 302
        with app.app_context():
            assert query_one("SELECT 1 FROM events WHERE event_id = %s", (eid,)) is None
            assert query_one("SELECT 1 FROM event_registrations WHERE event_id = %s", (eid,)) is None
    finally:
        cleanup(app)


# --- #25 & #26: Upcoming events filters (Q-04) & Popular venues (Q-05) -------------------------

def test_upcoming_events_filters_and_popular_venues(client, app):
    page = client.get("/events/")
    assert page.status_code == 200
    assert b"Upcoming game nights" in page.data

    # Free seats filter hides full events
    free_page = client.get("/events/?only_free=1")
    assert free_page.status_code == 200
    assert b">0 free</span>" not in free_page.data

    # Unmatched filters show empty text cleanly
    empty = client.get("/events/?district=NonExistentDistrict")
    assert empty.status_code == 200
    assert b"No upcoming game nights match these filters." in empty.data

    # Popular venues (Q-05)
    pop = client.get("/venues/popular")
    assert pop.status_code == 200
    with app.app_context():
        rows = queries.popular_venues()
        assert len(rows) > 0
        assert rows[0]["name"].encode("utf-8") in pop.data
