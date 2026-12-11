"""Raw SQL queries for venues and events - Muhammet Böler (FR-09 - FR-12, Q-04, Q-05).

Tables owned: venues, events.
Reads: users, user_profiles, event_registrations, event_games, collection_items, games.
All queries use psycopg2 parameterized statements (no ORM).
"""

import psycopg2
import psycopg2.extras

from ..db import execute, get_db, query_all, query_one

PAGE_SIZE = 20

# ---------------------------------------------------------------------------
# FR-09: Venues
# ---------------------------------------------------------------------------

LIST_VENUES_SQL = """
SELECT v.venue_id, v.created_by, v.name, v.venue_type, v.city, v.district,
       v.address, v.capacity, v.created_at,
       COALESCE(p.display_name, u.username) AS creator_name,
       COUNT(e.event_id) FILTER (WHERE e.status = 'scheduled') AS event_count
FROM venues v
LEFT JOIN users u ON u.user_id = v.created_by
LEFT JOIN user_profiles p ON p.user_id = v.created_by
LEFT JOIN events e ON e.venue_id = v.venue_id
GROUP BY v.venue_id, p.display_name, u.username
ORDER BY v.district, v.name
"""

GET_VENUE_SQL = """
SELECT v.venue_id, v.created_by, v.name, v.venue_type, v.city, v.district,
       v.address, v.capacity, v.created_at,
       COALESCE(p.display_name, u.username) AS creator_name
FROM venues v
LEFT JOIN users u ON u.user_id = v.created_by
LEFT JOIN user_profiles p ON p.user_id = v.created_by
WHERE v.venue_id = %s
"""

MAX_EVENT_PLAYERS_FOR_VENUE_SQL = """
SELECT COALESCE(MAX(max_players), 0) AS max_required
FROM events
WHERE venue_id = %s AND status = 'scheduled'
"""

INSERT_VENUE_SQL = """
INSERT INTO venues (created_by, name, venue_type, city, district, address, capacity)
VALUES (%(created_by)s, %(name)s, %(venue_type)s, %(city)s, %(district)s, %(address)s, %(capacity)s)
RETURNING venue_id
"""

UPDATE_VENUE_SQL = """
UPDATE venues
SET name = %(name)s, venue_type = %(venue_type)s, city = %(city)s,
    district = %(district)s, address = %(address)s, capacity = %(capacity)s
WHERE venue_id = %(venue_id)s AND created_by = %(created_by)s
"""

UPDATE_VENUE_ORPHAN_ADMIN_SQL = """
UPDATE venues
SET name = %(name)s, venue_type = %(venue_type)s, city = %(city)s,
    district = %(district)s, address = %(address)s, capacity = %(capacity)s
WHERE venue_id = %(venue_id)s AND created_by = 0
"""

DELETE_VENUE_BY_CREATOR_SQL = "DELETE FROM venues WHERE venue_id = %s AND created_by = %s"
DELETE_VENUE_BY_ADMIN_SQL = "DELETE FROM venues WHERE venue_id = %s"

# ---------------------------------------------------------------------------
# Q-05: Venue popularity (last 90 days)
# ---------------------------------------------------------------------------

POPULAR_VENUES_SQL = """
SELECT v.venue_id, v.name, v.venue_type, v.district,
       COUNT(e.event_id) AS events_held,
       ROUND(AVG(COALESCE(c.confirmed, 0)::numeric / e.max_players) * 100, 1) AS avg_fill_rate_pct
FROM venues v
JOIN events e ON e.venue_id = v.venue_id
LEFT JOIN (
    SELECT event_id, COUNT(*) AS confirmed
    FROM event_registrations
    WHERE status = 'confirmed'
    GROUP BY event_id
) c ON c.event_id = e.event_id
WHERE e.status = 'scheduled'
  AND e.start_time BETWEEN now() - interval '90 days' AND now()
GROUP BY v.venue_id
HAVING COUNT(e.event_id) >= 1
ORDER BY avg_fill_rate_pct DESC, events_held DESC
LIMIT 15
"""

# ---------------------------------------------------------------------------
# FR-10, FR-11, FR-12: Events + Q-04
# ---------------------------------------------------------------------------

UPCOMING_EVENTS_SQL = """
SELECT e.event_id, e.title, e.start_time, e.end_time, e.experience_level,
       e.max_players, e.status,
       v.venue_id, v.name AS venue_name, v.district,
       COALESCE(p.display_name, u.username) AS host_name,
       COALESCE(c.confirmed, 0) AS confirmed_count,
       e.max_players - COALESCE(c.confirmed, 0) AS available_seats,
       COUNT(*) OVER () AS total_count
FROM events e
JOIN venues v ON v.venue_id = e.venue_id
LEFT JOIN users u ON u.user_id = e.host_id
LEFT JOIN user_profiles p ON p.user_id = e.host_id
LEFT JOIN (
    SELECT event_id, COUNT(*) AS confirmed
    FROM event_registrations
    WHERE status = 'confirmed'
    GROUP BY event_id
) c ON c.event_id = e.event_id
WHERE e.start_time > now()
  AND (%(status)s::text IS NULL OR e.status = %(status)s::text)
  AND (%(date_from)s::date IS NULL OR (e.start_time AT TIME ZONE 'Europe/Istanbul')::date >= %(date_from)s::date)
  AND (%(date_to)s::date IS NULL OR (e.start_time AT TIME ZONE 'Europe/Istanbul')::date <= %(date_to)s::date)
  AND (%(district)s::text IS NULL OR v.district = %(district)s::text)
  AND (%(level)s::text IS NULL OR e.experience_level IN ('any', %(level)s::text))
  AND (%(game_id)s::int IS NULL OR EXISTS (
        SELECT 1
        FROM event_games eg
        JOIN collection_items ci ON ci.item_id = eg.item_id
        WHERE eg.event_id = e.event_id
          AND eg.status <> 'rejected'
          AND ci.game_id = %(game_id)s::int
      ))
  AND (NOT %(only_free)s::boolean OR e.max_players - COALESCE(c.confirmed, 0) > 0)
ORDER BY e.start_time ASC, e.event_id ASC
LIMIT %(limit)s OFFSET %(offset)s
"""

GET_EVENT_SQL = """
SELECT e.event_id, e.host_id, e.venue_id, e.title, e.description,
       e.start_time, e.end_time, e.max_players, e.experience_level,
       e.status, e.created_at, e.updated_at,
       (e.start_time <= now()) AS has_started,
       v.name AS venue_name, v.venue_type, v.city, v.district, v.address, v.capacity AS venue_capacity,
       COALESCE(p.display_name, u.username) AS host_name,
       COALESCE(c.confirmed, 0) AS confirmed_count,
       e.max_players - COALESCE(c.confirmed, 0) AS available_seats,
       COALESCE(w.waitlisted, 0) AS waitlisted_count
FROM events e
JOIN venues v ON v.venue_id = e.venue_id
LEFT JOIN users u ON u.user_id = e.host_id
LEFT JOIN user_profiles p ON p.user_id = e.host_id
LEFT JOIN (
    SELECT event_id, COUNT(*) AS confirmed
    FROM event_registrations WHERE status = 'confirmed'
    GROUP BY event_id
) c ON c.event_id = e.event_id
LEFT JOIN (
    SELECT event_id, COUNT(*) AS waitlisted
    FROM event_registrations WHERE status = 'waitlisted'
    GROUP BY event_id
) w ON w.event_id = e.event_id
WHERE e.event_id = %s
"""

EVENT_GAMES_SQL = """
SELECT g.game_id, g.name, eg.status,
       COALESCE(p.display_name, u.username) AS owner_name
FROM event_games eg
JOIN collection_items ci ON ci.item_id = eg.item_id
JOIN games g ON g.game_id = ci.game_id
JOIN users u ON u.user_id = ci.user_id
LEFT JOIN user_profiles p ON p.user_id = u.user_id
WHERE eg.event_id = %s
ORDER BY (eg.status = 'approved') DESC, g.name
"""

INSERT_EVENT_SQL = """
INSERT INTO events (host_id, venue_id, title, description, start_time, end_time,
                    max_players, experience_level)
VALUES (%(host_id)s, %(venue_id)s, %(title)s, %(description)s,
        %(start_time)s, %(end_time)s, %(max_players)s, %(experience_level)s)
RETURNING event_id
"""

INSERT_HOST_REG_SQL = """
INSERT INTO event_registrations (event_id, user_id, status)
VALUES (%s, %s, 'confirmed')
"""

UPDATE_EVENT_HOST_SQL = """
UPDATE events
SET venue_id = %(venue_id)s, title = %(title)s, description = %(description)s,
    start_time = %(start_time)s, end_time = %(end_time)s,
    max_players = %(max_players)s, experience_level = %(experience_level)s,
    updated_at = now()
WHERE event_id = %(event_id)s AND host_id = %(host_id)s AND start_time > now() AND status = 'scheduled'
"""

UPDATE_EVENT_ADMIN_SQL = """
UPDATE events
SET venue_id = %(venue_id)s, title = %(title)s, description = %(description)s,
    start_time = %(start_time)s, end_time = %(end_time)s,
    max_players = %(max_players)s, experience_level = %(experience_level)s,
    updated_at = now()
WHERE event_id = %(event_id)s
"""

CANCEL_EVENT_HOST_SQL = """
UPDATE events SET status = 'cancelled', updated_at = now()
WHERE event_id = %s AND host_id = %s AND start_time > now() AND status = 'scheduled'
"""

CANCEL_EVENT_ADMIN_SQL = """
UPDATE events SET status = 'cancelled', updated_at = now()
WHERE event_id = %s AND status = 'scheduled'
"""

DELETE_EVENT_SQL = "DELETE FROM events WHERE event_id = %s"

ALL_DISTRICTS_SQL = "SELECT DISTINCT district FROM venues ORDER BY district"
ALL_GAMES_SQL = "SELECT game_id, name FROM games ORDER BY name"
ALL_VENUES_CHOICE_SQL = "SELECT venue_id, name, district, capacity FROM venues ORDER BY name"


# ---------------------------------------------------------------------------
# Python wrappers
# ---------------------------------------------------------------------------

def list_venues():
    return query_all(LIST_VENUES_SQL)


def get_venue(venue_id):
    return query_one(GET_VENUE_SQL, (venue_id,))


def max_event_players_for_venue(venue_id):
    row = query_one(MAX_EVENT_PLAYERS_FOR_VENUE_SQL, (venue_id,))
    return row["max_required"] if row else 0


def create_venue(values):
    row = execute(INSERT_VENUE_SQL, values, returning=True)
    return row["venue_id"]


def update_venue(values, allow_orphan_admin=False):
    sql = UPDATE_VENUE_ORPHAN_ADMIN_SQL if allow_orphan_admin else UPDATE_VENUE_SQL
    return execute(sql, values)


def delete_venue(venue_id, user_id, is_admin=False):
    if is_admin:
        return execute(DELETE_VENUE_BY_ADMIN_SQL, (venue_id,))
    return execute(DELETE_VENUE_BY_CREATOR_SQL, (venue_id, user_id))


def popular_venues():
    return query_all(POPULAR_VENUES_SQL)


def upcoming_events(params):
    return query_all(UPCOMING_EVENTS_SQL, params)


def get_event(event_id):
    return query_one(GET_EVENT_SQL, (event_id,))


def event_games(event_id):
    return query_all(EVENT_GAMES_SQL, (event_id,))


def create_event(values):
    """FR-10: insert the event and the host's confirmed registration in one transaction."""
    db = get_db()
    try:
        with db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(INSERT_EVENT_SQL, values)
            event_id = cur.fetchone()["event_id"]
            cur.execute(INSERT_HOST_REG_SQL, (event_id, values["host_id"]))
        db.commit()
        return event_id
    except psycopg2.Error:
        db.rollback()
        raise


def update_event(values, is_admin=False):
    sql = UPDATE_EVENT_ADMIN_SQL if is_admin else UPDATE_EVENT_HOST_SQL
    return execute(sql, values)


def cancel_event(event_id, user_id, is_admin=False):
    if is_admin:
        return execute(CANCEL_EVENT_ADMIN_SQL, (event_id,))
    return execute(CANCEL_EVENT_HOST_SQL, (event_id, user_id))


def delete_event(event_id):
    return execute(DELETE_EVENT_SQL, (event_id,))


def all_districts():
    return [r["district"] for r in query_all(ALL_DISTRICTS_SQL)]


def all_games():
    return query_all(ALL_GAMES_SQL)


def all_venues_choice():
    return query_all(ALL_VENUES_CHOICE_SQL)
