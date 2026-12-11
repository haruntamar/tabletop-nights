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
    """FR-03: Cancel upcoming hosted events, then delete the user in one transaction.

    user_profiles, collection_items and game_reviews cascade; events, venues,
    event_registrations, play_sessions and play_results keep their rows with FK set to
    the anonymous deleted user (user_id = 0) via ON DELETE SET DEFAULT.
    """
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(
                """UPDATE events
                   SET status = 'cancelled', updated_at = now()
                   WHERE host_id = %s AND start_time > now()""",
                (user_id,),
            )
            cur.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
        db.commit()
    except psycopg2.Error:
        db.rollback()
        raise
