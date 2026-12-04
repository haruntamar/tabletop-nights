"""Data access for the home page (shared): database status and the next game nights.

All SQL of the main blueprint is in this file (NFR-09); the route in __init__.py contains none.
"""

from ..db import query_all, query_one

# The 13 tables of the schema, in dependency order. The names are fixed in the code, never user input.
TABLES = ["users", "user_profiles", "games", "categories", "game_categories", "collection_items",
          "venues", "events", "event_registrations", "event_games", "play_sessions",
          "play_results", "game_reviews"]

# Row count of every table in one query.
TABLE_COUNTS_SQL = " UNION ALL ".join(
    f"SELECT '{t}' AS table_name, COUNT(*) AS row_count FROM {t}" for t in TABLES)

DATABASE_INFO_SQL = "SELECT version() AS version, current_database() AS db, now() AS now"

# Upcoming scheduled events with their free seats (max_players - confirmed registrations).
NEXT_EVENTS_SQL = """
SELECT e.event_id, e.title, e.start_time, v.district, e.max_players,
       e.max_players - COUNT(r.user_id) FILTER (WHERE r.status = 'confirmed') AS free_seats
FROM events e
JOIN venues v ON v.venue_id = e.venue_id
LEFT JOIN event_registrations r ON r.event_id = e.event_id
WHERE e.status = 'scheduled' AND e.start_time > now()
GROUP BY e.event_id, v.district
ORDER BY e.start_time
LIMIT %s
"""


def table_counts():
    return query_all(TABLE_COUNTS_SQL)


def database_info():
    return query_one(DATABASE_INFO_SQL)


def next_events(limit=5):
    return query_all(NEXT_EVENTS_SQL, (limit,))
