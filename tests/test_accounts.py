"""Tests for accounts and admin blueprints - Harun Yahya Tamar (FR-01 - FR-04; issues #9-#14, #71).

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


def cleanup_user(app, username):
    with app.app_context():
        execute("DELETE FROM users WHERE username = %s", (username,))


def test_dev_login_removed(client):
    assert client.get("/dev/login-as").status_code == 404


def test_register_and_constraints(client, app):
    uname = "pytest_harun_reg"
    cleanup_user(app, uname)
    try:
        res = client.post(
            "/auth/register",
            data={
                "username": uname,
                "email": "PyTest.Harun@Example.com",
                "password": "password123",
                "display_name": "Pytest Harun",
                "city": "İstanbul",
                "district": "Kadıköy",
                "experience_level": "beginner",
            },
            follow_redirects=False,
        )
        assert res.status_code == 302
        with app.app_context():
            row = query_one(
                """SELECT u.username, u.email, u.password_hash, p.display_name, p.district
                   FROM users u JOIN user_profiles p ON p.user_id = u.user_id
                   WHERE u.username = %s""",
                (uname,),
            )
        assert row is not None
        assert row["email"] == "pytest.harun@example.com"
        assert row["password_hash"] != "password123"
        assert row["display_name"] == "Pytest Harun"

        # Log out before trying duplicate registration
        client.get("/auth/logout")
        dup = client.post(
            "/auth/register",
            data={
                "username": uname,
                "email": "other_pytest@example.com",
                "password": "password123",
                "display_name": "Other",
                "experience_level": "beginner",
            },
        )
        assert dup.status_code == 400
        assert b"This username is taken." in dup.data
    finally:
        cleanup_user(app, uname)


def test_register_rolls_back_user_if_profile_fails(client, app):
    uname = "pytest_rollback_user"
    cleanup_user(app, uname)
    try:
        res = client.post(
            "/auth/register",
            data={
                "username": uname,
                "email": "rollback_pytest@example.com",
                "password": "password123",
                "display_name": "A" * 51,
                "experience_level": "beginner",
            },
        )
        assert res.status_code == 400
        with app.app_context():
            count = query_one("SELECT COUNT(*) AS n FROM users WHERE username = %s", (uname,))["n"]
        assert count == 0
    finally:
        cleanup_user(app, uname)


def test_login_logout_and_suspended(client, app):
    # Wrong password
    bad = client.post("/auth/login", data={"identifier": "demo", "password": "wrong"})
    assert bad.status_code == 400
    assert b"Wrong username or password." in bad.data

    # Unknown user returns same message
    ghost = client.post("/auth/login", data={"identifier": "no_such_user_xyz", "password": "wrong"})
    assert ghost.status_code == 400
    assert b"Wrong username or password." in ghost.data

    # Login by e-mail works
    ok = client.post("/auth/login", data={"identifier": "demo@tabletop.test", "password": "demo123"})
    assert ok.status_code == 302

    # Logout redirects and protects /auth/profile
    client.get("/auth/logout")
    prot = client.get("/auth/profile")
    assert prot.status_code == 302
    assert "/auth/login" in prot.headers["Location"]

    # Suspended user cannot log in (exclude anonymous deleted_user sentinel user_id = 0)
    with app.app_context():
        susp = query_one("SELECT username FROM users WHERE NOT is_active AND user_id > 0 LIMIT 1")
    if susp:
        res = client.post("/auth/login", data={"identifier": susp["username"], "password": "password123"})
        assert res.status_code == 400
        assert b"This account is suspended." in res.data


def test_profile_edit_password_and_delete(client, app):
    uname = "pytest_harun_prof"
    cleanup_user(app, uname)
    try:
        client.post(
            "/auth/register",
            data={
                "username": uname,
                "email": "pytest_prof@example.com",
                "password": "oldpassword",
                "display_name": "Prof User",
                "district": "Kadıköy",
                "experience_level": "beginner",
            },
        )
        # Update profile
        upd = client.post(
            "/auth/profile",
            data={
                "display_name": "Prof Updated",
                "city": "İstanbul",
                "district": "Beşiktaş",
                "experience_level": "intermediate",
                "bio": "Strategy fan",
            },
        )
        assert upd.status_code == 302
        with app.app_context():
            prof = query_one(
                """SELECT p.display_name, p.district, p.experience_level
                   FROM user_profiles p JOIN users u ON u.user_id = p.user_id
                   WHERE u.username = %s""",
                (uname,),
            )
        assert prof["district"] == "Beşiktaş"
        assert prof["experience_level"] == "intermediate"

        # Wrong old password fails
        bad_pw = client.post(
            "/auth/profile/password",
            data={"old_password": "wrong", "new_password": "newpassword", "confirm_password": "newpassword"},
        )
        assert bad_pw.status_code == 400
        assert b"Current password is wrong." in bad_pw.data

        # Valid password change succeeds
        ok_pw = client.post(
            "/auth/profile/password",
            data={"old_password": "oldpassword", "new_password": "newpassword", "confirm_password": "newpassword"},
        )
        assert ok_pw.status_code == 302

        # Delete without confirmation fails
        no_conf = client.post("/auth/profile/delete", data={})
        assert no_conf.status_code == 400

        # Delete with confirmation removes user & cascades profile
        deleted = client.post("/auth/profile/delete", data={"confirm_delete": "yes"})
        assert deleted.status_code == 302
        with app.app_context():
            left = query_one("SELECT COUNT(*) AS n FROM users WHERE username = %s", (uname,))["n"]
        assert left == 0
    finally:
        cleanup_user(app, uname)


def test_admin_pages_and_self_protection(client, app):
    # Logged out -> redirect
    assert client.get("/admin/users").status_code == 302
    assert client.get("/admin/report").status_code == 302

    # Regular user -> 403
    client.post("/auth/login", data={"identifier": "demo", "password": "demo123"})
    assert client.get("/admin/users").status_code == 403
    assert client.get("/admin/report").status_code == 403
    client.get("/auth/logout")

    # Admin -> 200
    client.post("/auth/login", data={"identifier": "admin", "password": "admin123"})
    users_page = client.get("/admin/users")
    assert users_page.status_code == 200
    assert b"User management" in users_page.data

    report_page = client.get("/admin/report")
    assert report_page.status_code == 200
    assert b"Monthly activity report" in report_page.data

    # Admin cannot suspend or demote himself
    with app.app_context():
        admin_id = query_one("SELECT user_id FROM users WHERE username = 'admin'")["user_id"]
    client.post(f"/admin/users/{admin_id}/toggle-active")
    client.post(f"/admin/users/{admin_id}/role", data={"role": "user"})
    with app.app_context():
        admin_row = query_one("SELECT role, is_active FROM users WHERE user_id = %s", (admin_id,))
    assert admin_row["is_active"] is True
    assert admin_row["role"] == "admin"


def test_delete_account_promotes_waitlist(client, app):
    """Issue #88: Deleting an account frees upcoming confirmed seats and promotes waitlisted members."""
    uname_conf = "pytest_del_conf"
    uname_wait = "pytest_del_wait"
    cleanup_user(app, uname_conf)
    cleanup_user(app, uname_wait)
    event_id = None
    try:
        # Register waitlisted user first, then confirmed user
        client.post(
            "/auth/register",
            data={
                "username": uname_wait,
                "email": "pytest_del_wait@example.com",
                "password": "password123",
                "display_name": "Waitlisted Member",
                "experience_level": "beginner",
            },
        )
        client.get("/auth/logout")
        client.post(
            "/auth/register",
            data={
                "username": uname_conf,
                "email": "pytest_del_conf@example.com",
                "password": "password123",
                "display_name": "Confirmed Member",
                "experience_level": "beginner",
            },
        )

        with app.app_context():
            host_id = query_one("SELECT user_id FROM users WHERE username = 'demo'")["user_id"]
            venue_id = query_one("SELECT venue_id FROM venues WHERE capacity >= 2 ORDER BY venue_id LIMIT 1")["venue_id"]
            conf_id = query_one("SELECT user_id FROM users WHERE username = %s", (uname_conf,))["user_id"]
            wait_id = query_one("SELECT user_id FROM users WHERE username = %s", (uname_wait,))["user_id"]
            event_id = execute(
                """INSERT INTO events (host_id, venue_id, title, start_time, end_time, max_players)
                   VALUES (%s, %s, 'Pytest Waitlist Delete Test', now() + interval '3 days',
                           now() + interval '3 days 2 hours', 2)
                   RETURNING event_id""",
                (host_id, venue_id),
                returning=True,
            )["event_id"]
            execute(
                "INSERT INTO event_registrations (event_id, user_id, status) VALUES (%s, %s, 'confirmed')",
                (event_id, host_id),
            )
            execute(
                "INSERT INTO event_registrations (event_id, user_id, status) VALUES (%s, %s, 'confirmed')",
                (event_id, conf_id),
            )
            execute(
                "INSERT INTO event_registrations (event_id, user_id, status) VALUES (%s, %s, 'waitlisted')",
                (event_id, wait_id),
            )

        # Currently logged in as uname_conf; delete account
        res = client.post("/auth/profile/delete", data={"confirm_delete": "yes"})
        assert res.status_code == 302

        with app.app_context():
            assert query_one("SELECT COUNT(*) AS n FROM users WHERE username = %s", (uname_conf,))["n"] == 0
            wait_status = query_one(
                "SELECT status FROM event_registrations WHERE event_id = %s AND user_id = %s",
                (event_id, wait_id),
            )["status"]
            ghost_seat = query_one(
                "SELECT COUNT(*) AS n FROM event_registrations WHERE event_id = %s AND user_id = 0",
                (event_id,),
            )["n"]
        assert wait_status == "confirmed"
        assert ghost_seat == 0
    finally:
        if event_id is not None:
            with app.app_context():
                execute("DELETE FROM events WHERE event_id = %s", (event_id,))
        cleanup_user(app, uname_conf)
        cleanup_user(app, uname_wait)
