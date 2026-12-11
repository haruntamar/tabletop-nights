"""Raw SQL queries for admin pages (Harun Yahya Tamar — FR-04, Q-01, Q-02).

Tables: users, user_profiles (+ reads events, event_registrations, play_sessions).
"""

from ..db import execute, query_all, query_one

PAGE_SIZE = 15


def list_users(q=None, limit=PAGE_SIZE, offset=0):
    """Q-01: Admin user overview with events hosted, attended, no-shows and no-show rate."""
    pattern = f"%{q}%" if q else None
    return query_all(
        """SELECT u.user_id, u.username, u.email, p.display_name, u.role, u.is_active,
                  COALESCE(h.hosted, 0)    AS events_hosted,
                  COALESCE(a.attended, 0)  AS events_attended,
                  COALESCE(a.no_shows, 0)  AS no_shows,
                  ROUND(100.0 * a.no_shows / NULLIF(a.attended + a.no_shows, 0), 1) AS no_show_rate_pct,
                  COUNT(*) OVER () AS total_count
           FROM users u
           JOIN user_profiles p ON p.user_id = u.user_id
           LEFT JOIN (SELECT host_id AS user_id, COUNT(*) AS hosted
                      FROM events WHERE status = 'scheduled' GROUP BY host_id) h ON h.user_id = u.user_id
           LEFT JOIN (SELECT user_id,
                             COUNT(*) FILTER (WHERE attendance = 'attended') AS attended,
                             COUNT(*) FILTER (WHERE attendance = 'no_show')  AS no_shows
                      FROM event_registrations GROUP BY user_id) a ON a.user_id = u.user_id
           WHERE u.user_id > 0
             AND (%s IS NULL
                  OR u.username ILIKE %s
                  OR p.display_name ILIKE %s
                  OR u.email ILIKE %s)
           ORDER BY no_show_rate_pct DESC NULLS LAST, u.username
           LIMIT %s OFFSET %s""",
        (pattern, pattern, pattern, pattern, limit, offset),
    )


def get_user(user_id):
    return query_one(
        "SELECT user_id, username, role, is_active FROM users WHERE user_id = %s",
        (user_id,),
    )


def set_active(user_id, is_active):
    """FR-04: Suspend or reactivate a user account."""
    execute(
        "UPDATE users SET is_active = %s WHERE user_id = %s",
        (is_active, user_id),
    )


def set_role(user_id, role):
    """FR-04: Change a user's role ('user' or 'admin')."""
    execute(
        "UPDATE users SET role = %s WHERE user_id = %s",
        (role, user_id),
    )


def monthly_report():
    """Q-02: Monthly activity report (CTEs + FULL OUTER JOIN)."""
    return query_all(
        """WITH m_users AS (
               SELECT date_trunc('month', created_at) AS month, COUNT(*) AS new_users
               FROM users WHERE user_id > 0 GROUP BY 1
           ), m_events AS (
               SELECT date_trunc('month', created_at) AS month, COUNT(*) AS events_created
               FROM events WHERE status = 'scheduled' GROUP BY 1
           ), m_plays AS (
               SELECT date_trunc('month', started_at) AS month, COUNT(*) AS plays_recorded
               FROM play_sessions WHERE started_at IS NOT NULL GROUP BY 1
           ), m_participants AS (
               SELECT date_trunc('month', e.start_time) AS month, ROUND(AVG(c.confirmed), 2) AS avg_confirmed
               FROM events e
               JOIN (SELECT event_id, COUNT(*) AS confirmed
                     FROM event_registrations WHERE status = 'confirmed'
                     GROUP BY event_id) c ON c.event_id = e.event_id
               WHERE e.status = 'scheduled'
               GROUP BY 1
           )
           SELECT to_char(month, 'YYYY-MM')       AS month,
                  COALESCE(new_users, 0)          AS new_users,
                  COALESCE(events_created, 0)     AS events_created,
                  COALESCE(plays_recorded, 0)     AS plays_recorded,
                  avg_confirmed
           FROM m_users
           FULL OUTER JOIN m_events       USING (month)
           FULL OUTER JOIN m_plays        USING (month)
           FULL OUTER JOIN m_participants USING (month)
           ORDER BY month"""
    )
