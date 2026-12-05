"""Data access for the home page (shared): what is happening in the community, and the database status.

All SQL of the main blueprint is in this file (NFR-09); the routes in __init__.py contain none.
Every picture on the home page is drawn from the rows these statements return.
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

# The next scheduled game nights with their seats: confirmed, on the waitlist and free (computed, never stored).
NEXT_EVENTS_SQL = """
SELECT e.event_id, e.title, e.start_time, e.end_time, e.experience_level, e.max_players,
       v.name AS venue, v.district, v.venue_type,
       hp.display_name AS host,
       COUNT(r.user_id) FILTER (WHERE r.status = 'confirmed')  AS confirmed,
       COUNT(r.user_id) FILTER (WHERE r.status = 'waitlisted') AS waitlisted,
       e.max_players - COUNT(r.user_id) FILTER (WHERE r.status = 'confirmed') AS free_seats
FROM events e
JOIN venues v ON v.venue_id = e.venue_id
LEFT JOIN user_profiles hp ON hp.user_id = e.host_id
LEFT JOIN event_registrations r ON r.event_id = e.event_id
WHERE e.status = 'scheduled' AND e.start_time > now()
GROUP BY e.event_id, v.venue_id, hp.user_id
ORDER BY e.start_time, e.event_id
LIMIT %s
"""

# Plays per day (Istanbul time) for the calendar on the home page. The calendar starts on a Monday, so the
# range starts on the Monday of the current week and goes back the given number of weeks minus one. That
# way the total above the calendar is exactly the sum of its squares.
ACTIVITY_SQL = """
SELECT (ps.started_at AT TIME ZONE 'Europe/Istanbul')::date AS day,
       COUNT(*)                   AS plays,
       COUNT(DISTINCT ps.game_id) AS games
FROM play_sessions ps
WHERE ps.started_at >= date_trunc('week', now(), 'Europe/Istanbul') - make_interval(weeks => %s - 1)
  AND ps.started_at <= now()
GROUP BY 1
ORDER BY 1
"""

# The latest recorded plays with their winner.
RECENT_PLAYS_SQL = """
SELECT ps.session_id, ps.started_at, ps.duration_minutes,
       g.game_id, g.name AS game,
       e.title AS event_title, v.district,
       n.n_players,
       w.display_name AS winner, wr.score AS winner_score
FROM play_sessions ps
JOIN games g  ON g.game_id = ps.game_id
JOIN events e ON e.event_id = ps.event_id
JOIN venues v ON v.venue_id = e.venue_id
JOIN (SELECT session_id, COUNT(*) AS n_players
      FROM play_results GROUP BY session_id) n ON n.session_id = ps.session_id
LEFT JOIN play_results wr ON wr.session_id = ps.session_id AND wr.is_winner
LEFT JOIN user_profiles w ON w.user_id = wr.user_id
WHERE ps.started_at <= now()
ORDER BY ps.started_at DESC NULLS LAST, ps.session_id DESC
LIMIT %s
"""

# The members with the most wins. Only active members with a minimum number of plays are ranked.
HALL_OF_FAME_SQL = """
SELECT p.user_id, p.display_name, p.district,
       COUNT(*)                                      AS plays,
       SUM(CASE WHEN pr.is_winner THEN 1 ELSE 0 END) AS wins,
       ROUND(100.0 * SUM(CASE WHEN pr.is_winner THEN 1 ELSE 0 END) / COUNT(*), 1) AS win_rate_pct,
       COUNT(DISTINCT ps.game_id)                    AS games
FROM play_results pr
JOIN play_sessions ps ON ps.session_id = pr.session_id
JOIN user_profiles p  ON p.user_id = pr.user_id
JOIN users u          ON u.user_id = pr.user_id AND u.is_active
GROUP BY p.user_id
HAVING COUNT(*) >= %s
ORDER BY wins DESC, win_rate_pct DESC, p.display_name
LIMIT %s
"""

# "What to play tonight". One random game for a given number of players, drawn only from the games that
# at least one active member owns (a game nobody can bring cannot be played tonight), with its owners,
# rating and number of plays. COUNT(*) OVER () says how many games were in the draw.
RANDOM_GAME_SQL = """
SELECT g.game_id, g.name, g.publication_year, g.min_players, g.max_players,
       g.min_playtime, g.max_playtime, g.min_age,
       o.owners,
       r.avg_rating,
       COALESCE(pl.times_played, 0) AS times_played,
       (SELECT string_agg(c.name, ', ' ORDER BY c.name)
        FROM game_categories gc JOIN categories c ON c.category_id = gc.category_id
        WHERE gc.game_id = g.game_id) AS categories,
       COUNT(*) OVER ()             AS candidates
FROM games g
JOIN (SELECT ci.game_id, COUNT(*) AS owners
      FROM collection_items ci
      JOIN users u ON u.user_id = ci.user_id AND u.is_active
      GROUP BY ci.game_id) o ON o.game_id = g.game_id
LEFT JOIN (SELECT game_id, ROUND(AVG(rating), 1) AS avg_rating
           FROM game_reviews GROUP BY game_id) r ON r.game_id = g.game_id
LEFT JOIN (SELECT game_id, COUNT(*) AS times_played
           FROM play_sessions GROUP BY game_id) pl ON pl.game_id = g.game_id
WHERE %(players)s BETWEEN g.min_players AND g.max_players
ORDER BY random()
LIMIT 1
"""


def table_counts():
    return query_all(TABLE_COUNTS_SQL)


def database_info():
    return query_one(DATABASE_INFO_SQL)


def next_events(limit=6):
    return query_all(NEXT_EVENTS_SQL, (limit,))


def activity(weeks=26):
    """One row per day with plays, in the current week and the `weeks - 1` weeks before it."""
    return query_all(ACTIVITY_SQL, (weeks,))


def recent_plays(limit=8):
    return query_all(RECENT_PLAYS_SQL, (limit,))


def hall_of_fame(min_plays=5, limit=8):
    return query_all(HALL_OF_FAME_SQL, (min_plays, limit))


def random_game(players):
    """A random owned game that `players` people can play, or None if there is none."""
    return query_one(RANDOM_GAME_SQL, {"players": players})
