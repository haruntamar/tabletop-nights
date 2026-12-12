"""Raw SQL queries for accounts (Harun Yahya Tamar — FR-01, FR-02, FR-03).

Tables: users, user_profiles (and cancels upcoming hosted events on account deletion).
All queries use psycopg2 parameterized statements; multi-table writes run in one transaction.
"""

import psycopg2

from ..db import execute, get_db, query_one


def register_user(username, email, password_hash, display_name, city, district, experience_level):
    """FR-01: Insert into users and user_profiles in a single transaction. Returns user_id."""
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(
                """INSERT INTO users (username, email, password_hash)
                   VALUES (%s, lower(%s), %s)
                   RETURNING user_id""",
                (username, email, password_hash),
            )
            user_id = cur.fetchone()[0]
            cur.execute(
                """INSERT INTO user_profiles (user_id, display_name, city, district, experience_level)
                   VALUES (%s, %s, %s, %s, %s)""",
                (user_id, display_name, city, district, experience_level),
            )
        db.commit()
        return user_id
    except psycopg2.Error:
        db.rollback()
        raise


def find_user_for_login(identifier):
    """FR-02: Look up an account by username or lower-case e-mail (excludes sentinel user_id = 0)."""
    return query_one(
        """SELECT user_id, username, email, password_hash, role, is_active
           FROM users
           WHERE user_id > 0 AND (username = %s OR email = lower(%s))""",
        (identifier, identifier),
    )


def record_login(user_id):
    """FR-02: Update last_login_at for an active account."""
    execute(
        "UPDATE users SET last_login_at = now() WHERE user_id = %s AND is_active",
        (user_id,),
    )


def get_profile(user_id):
    """FR-03: Read account and profile fields together."""
    return query_one(
        """SELECT u.user_id, u.username, u.email, u.role, u.is_active,
                  u.created_at, u.last_login_at,
                  p.display_name, p.city, p.district, p.bio, p.experience_level, p.updated_at
           FROM users u
           JOIN user_profiles p ON p.user_id = u.user_id
           WHERE u.user_id = %s""",
        (user_id,),
    )


def update_profile(user_id, display_name, city, district, bio, experience_level):
    """FR-03: Update editable profile fields."""
    execute(
        """UPDATE user_profiles
           SET display_name = %s,
               city = %s,
               district = %s,
               bio = %s,
               experience_level = %s,
               updated_at = now()
           WHERE user_id = %s""",
        (display_name, city, district, bio, experience_level, user_id),
    )


def get_password_hash(user_id):
    """FR-03: Fetch the stored password hash for verification before password change."""
    row = query_one("SELECT password_hash FROM users WHERE user_id = %s", (user_id,))
    return row["password_hash"] if row else None


def update_password(user_id, password_hash):
    """FR-03: Store a new Werkzeug password hash."""
    execute(
        "UPDATE users SET password_hash = %s WHERE user_id = %s",
        (password_hash, user_id),
    )


def delete_account(user_id):
    """FR-03 & #88: Cancel upcoming hosted events, free upcoming confirmed seats with
    waitlist promotion, and delete the user in one transaction.

    Past events, venues, past registrations, play sessions and play results keep their rows
    pointing to the anonymous deleted user (user_id = 0) via ON DELETE SET DEFAULT.
    Upcoming active registrations are removed before deletion so confirmed seats are freed
    and the first waitlisted member is promoted using the registrations row lock.
    """
    from ..registrations.queries import _promote

    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(
                """UPDATE events
                   SET status = 'cancelled', updated_at = now()
                   WHERE host_id = %s AND start_time > now()""",
                (user_id,),
            )
            cur.execute(
                """SELECT e.event_id, r.status
                   FROM events e
                   JOIN event_registrations r ON r.event_id = e.event_id
                   WHERE r.user_id = %s
                     AND e.start_time > now()
                     AND e.status = 'scheduled'
                     AND r.status IN ('confirmed', 'waitlisted')
                   ORDER BY e.event_id
                   FOR UPDATE OF e""",
                (user_id,),
            )
            upcoming_regs = cur.fetchall()
            for event_id, reg_status in upcoming_regs:
                cur.execute(
                    "DELETE FROM event_registrations WHERE event_id = %s AND user_id = %s",
                    (event_id, user_id),
                )
                if reg_status == "confirmed":
                    _promote(cur, event_id)
            cur.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
        db.commit()
    except psycopg2.Error:
        db.rollback()
        raise
