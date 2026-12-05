"""Data access for plays, results and reviews - Efe Bekteş (FR-17 - FR-20, Q-08, Q-09).

Tables written: play_sessions, play_results, game_reviews.
Tables read:    events, venues, event_registrations, event_games, collection_items, games, user_profiles.

All SQL of the plays blueprint is in this file (NFR-09). The route functions in __init__.py call
these functions and never contain SQL. Every value is passed as a parameter.
"""

from ..db import execute, get_db, query_all, query_one

PAGE_SIZE = 20


class PlayError(Exception):
    """A play could not be saved because a rule was broken. The message is shown to the user."""


# ---------------------------------------------------------------------------
# Events: what a play is recorded for
# ---------------------------------------------------------------------------

# A user takes part in an event if his registration is confirmed and he was not marked as a no-show.
# Attendance is filled in by the host after the event (FR-16); until then a confirmed seat counts.
PARTICIPANT_CONDITION = "r.status = 'confirmed' AND r.attendance IS DISTINCT FROM 'no_show'"

EVENT_SQL = f"""
SELECT e.event_id, e.title, e.start_time, e.end_time, e.status, e.host_id,
       v.name AS venue, v.district,
       hp.display_name AS host_name,
       e.start_time <= now() AS has_started,
       (e.host_id = %(user_id)s OR EXISTS (
            SELECT 1 FROM event_registrations r
            WHERE r.event_id = e.event_id AND r.user_id = %(user_id)s AND {PARTICIPANT_CONDITION}
       )) AS user_took_part
FROM events e
JOIN venues v ON v.venue_id = e.venue_id
LEFT JOIN user_profiles hp ON hp.user_id = e.host_id
WHERE e.event_id = %(event_id)s
"""

EVENT_PARTICIPANTS_SQL = f"""
SELECT r.user_id, p.display_name, r.attendance
FROM event_registrations r
JOIN user_profiles p ON p.user_id = r.user_id
WHERE r.event_id = %s AND {PARTICIPANT_CONDITION}
ORDER BY p.display_name
"""

# Games of the catalog; the ones approved for this event come first (event_games -> collection_items).
EVENT_GAME_CHOICES_SQL = """
SELECT g.game_id, g.name, g.min_players, g.max_players,
       EXISTS (SELECT 1 FROM event_games eg
               JOIN collection_items ci ON ci.item_id = eg.item_id
               WHERE eg.event_id = %s AND eg.status = 'approved' AND ci.game_id = g.game_id) AS planned
FROM games g
ORDER BY planned DESC, g.name
"""

EVENT_SESSIONS_SQL = """
SELECT ps.session_id, ps.started_at, ps.duration_minutes, ps.notes, ps.recorded_by,
       g.game_id, g.name AS game,
       COUNT(pr.user_id) AS n_players,
       string_agg(p.display_name, ', ' ORDER BY p.display_name) FILTER (WHERE pr.is_winner) AS winner
FROM play_sessions ps
JOIN games g              ON g.game_id = ps.game_id
LEFT JOIN play_results pr ON pr.session_id = ps.session_id
LEFT JOIN user_profiles p ON p.user_id = pr.user_id
WHERE ps.event_id = %s
GROUP BY ps.session_id, g.game_id
ORDER BY ps.started_at NULLS LAST, ps.session_id
"""


def get_event(event_id, user_id):
    """The event with two flags: has it started, and did this user take part (host or participant)."""
    return query_one(EVENT_SQL, {"event_id": event_id, "user_id": user_id})


def event_participants(event_id):
    return query_all(EVENT_PARTICIPANTS_SQL, (event_id,))


def event_game_choices(event_id):
    return query_all(EVENT_GAME_CHOICES_SQL, (event_id,))


def event_sessions(event_id):
    return query_all(EVENT_SESSIONS_SQL, (event_id,))


# ---------------------------------------------------------------------------
# FR-17: record, edit and delete a played game
# ---------------------------------------------------------------------------

SESSION_SQL = """
SELECT ps.session_id, ps.event_id, ps.game_id, ps.recorded_by, ps.started_at,
       ps.duration_minutes, ps.notes, ps.created_at,
       g.name AS game, g.min_players, g.max_players,
       e.title AS event_title, e.host_id, e.start_time AS event_start,
       rp.display_name AS recorded_by_name,
       (ps.recorded_by = %(user_id)s OR e.host_id = %(user_id)s) AS user_can_edit
FROM play_sessions ps
JOIN games g  ON g.game_id = ps.game_id
JOIN events e ON e.event_id = ps.event_id
LEFT JOIN user_profiles rp ON rp.user_id = ps.recorded_by
WHERE ps.session_id = %(session_id)s
"""

SESSION_RESULTS_SQL = """
SELECT pr.user_id, p.display_name, pr.score, pr.is_winner
FROM play_results pr
JOIN user_profiles p ON p.user_id = pr.user_id
WHERE pr.session_id = %s
ORDER BY pr.is_winner DESC, pr.score DESC NULLS LAST, p.display_name
"""

GAME_PLAYER_RANGE_SQL = "SELECT game_id, name, min_players, max_players FROM games WHERE game_id = %s"

# The session is inserted only for a scheduled event that has started, by its host or a participant.
INSERT_SESSION_SQL = f"""
INSERT INTO play_sessions (event_id, game_id, recorded_by, started_at, duration_minutes, notes)
SELECT e.event_id, %(game_id)s::int, %(user_id)s::int, %(started_at)s::timestamptz,
       %(duration)s::smallint, %(notes)s::varchar
FROM events e
WHERE e.event_id = %(event_id)s
  AND e.status = 'scheduled'
  AND e.start_time <= now()
  AND (e.host_id = %(user_id)s OR EXISTS (
         SELECT 1 FROM event_registrations r
         WHERE r.event_id = e.event_id AND r.user_id = %(user_id)s AND {PARTICIPANT_CONDITION}))
RETURNING session_id
"""

# One row per player. The join keeps only participants of the event, so the number of inserted
# rows tells whether every chosen player was allowed.
INSERT_RESULTS_SQL = f"""
INSERT INTO play_results (session_id, user_id, score, is_winner)
SELECT %(session_id)s::int, x.user_id, x.score, x.user_id = %(winner_id)s::int
FROM unnest(%(user_ids)s::int[], %(scores)s::int[]) AS x(user_id, score)
JOIN event_registrations r
  ON r.event_id = %(event_id)s AND r.user_id = x.user_id AND {PARTICIPANT_CONDITION}
"""

# Only the user who recorded the play or the host of the event may change it.
UPDATE_SESSION_SQL = """
UPDATE play_sessions ps
SET game_id = %(game_id)s::int, started_at = %(started_at)s::timestamptz,
    duration_minutes = %(duration)s::smallint, notes = %(notes)s::varchar
WHERE ps.session_id = %(session_id)s
  AND (ps.recorded_by = %(user_id)s
       OR EXISTS (SELECT 1 FROM events e WHERE e.event_id = ps.event_id AND e.host_id = %(user_id)s))
RETURNING ps.event_id
"""

DELETE_RESULTS_SQL = "DELETE FROM play_results WHERE session_id = %s"

# ON DELETE CASCADE removes the play_results rows of the session.
DELETE_SESSION_SQL = """
DELETE FROM play_sessions ps
WHERE ps.session_id = %(session_id)s
  AND (ps.recorded_by = %(user_id)s
       OR EXISTS (SELECT 1 FROM events e WHERE e.event_id = ps.event_id AND e.host_id = %(user_id)s))
RETURNING ps.event_id
"""


def get_session(session_id, user_id):
    return query_one(SESSION_SQL, {"session_id": session_id, "user_id": user_id})


def session_results(session_id):
    return query_all(SESSION_RESULTS_SQL, (session_id,))


def _check_table_size(cur, game_id, n_players):
    cur.execute(GAME_PLAYER_RANGE_SQL, (game_id,))
    game = cur.fetchone()
    if game is None:
        raise PlayError("This game is not in the catalog.")
    _, name, min_players, max_players = game
    if not min_players <= n_players <= max_players:
        raise PlayError(f"{name} is for {min_players} to {max_players} players, and "
                        f"{n_players} {'was' if n_players == 1 else 'were'} chosen.")


def _insert_results(cur, session_id, event_id, players, winner_id):
    if winner_id not in [user_id for user_id, _ in players]:
        raise PlayError("Choose the winner among the players.")
    cur.execute(INSERT_RESULTS_SQL, {
        "session_id": session_id, "event_id": event_id, "winner_id": winner_id,
        "user_ids": [user_id for user_id, _ in players],
        "scores": [score for _, score in players],
    })
    if cur.rowcount != len(players):
        raise PlayError("Every player must be a participant of this game night.")


def record_play(event_id, user_id, game_id, started_at, duration, notes, players, winner_id):
    """FR-17 create. One transaction: the play_sessions row, then one play_results row per player.

    players is a list of (user_id, score or None). Returns the new session_id.
    Raises PlayError if a rule is broken; nothing is saved then.
    """
    db = get_db()
    try:
        with db.cursor() as cur:
            _check_table_size(cur, game_id, len(players))
            cur.execute(INSERT_SESSION_SQL, {
                "event_id": event_id, "user_id": user_id, "game_id": game_id,
                "started_at": started_at, "duration": duration, "notes": notes})
            row = cur.fetchone()
            if row is None:
                raise PlayError("Only the host and the participants can record plays, "
                                "and only once the game night has started.")
            session_id = row[0]
            _insert_results(cur, session_id, event_id, players, winner_id)
        db.commit()
        return session_id
    except Exception:
        db.rollback()
        raise


def update_play(session_id, user_id, game_id, started_at, duration, notes, players, winner_id):
    """FR-17 edit. One transaction: UPDATE the session, DELETE its results, INSERT the new ones."""
    db = get_db()
    try:
        with db.cursor() as cur:
            _check_table_size(cur, game_id, len(players))
            cur.execute(UPDATE_SESSION_SQL, {
                "session_id": session_id, "user_id": user_id, "game_id": game_id,
                "started_at": started_at, "duration": duration, "notes": notes})
            row = cur.fetchone()
            if row is None:
                raise PlayError("Only the member who recorded this play or the host can change it.")
            cur.execute(DELETE_RESULTS_SQL, (session_id,))
            _insert_results(cur, session_id, row[0], players, winner_id)
        db.commit()
    except Exception:
        db.rollback()
        raise


def delete_play(session_id, user_id):
    """FR-17 delete. Returns the event_id of the deleted session, or None if nothing was deleted."""
    row = execute(DELETE_SESSION_SQL, {"session_id": session_id, "user_id": user_id}, returning=True)
    return row["event_id"] if row else None


# ---------------------------------------------------------------------------
# FR-18: personal dashboard (Q-09)
# ---------------------------------------------------------------------------

MY_UPCOMING_EVENTS_SQL = """
SELECT e.event_id, e.title, e.start_time, v.name AS venue, v.district,
       r.status, e.host_id = r.user_id AS is_host
FROM event_registrations r
JOIN events e ON e.event_id = r.event_id
JOIN venues v ON v.venue_id = e.venue_id
WHERE r.user_id = %s
  AND r.status IN ('confirmed', 'waitlisted')
  AND e.status = 'scheduled'
  AND e.start_time > now()
ORDER BY e.start_time
"""

MY_PAST_EVENTS_SQL = """
SELECT e.event_id, e.title, e.start_time, v.district, r.attendance,
       e.host_id = r.user_id AS is_host,
       COALESCE(s.sessions, 0) AS sessions,
       COALESCE(s.my_sessions, 0) AS my_sessions
FROM event_registrations r
JOIN events e ON e.event_id = r.event_id
JOIN venues v ON v.venue_id = e.venue_id
LEFT JOIN (SELECT ps.event_id,
                  COUNT(DISTINCT ps.session_id) AS sessions,
                  COUNT(DISTINCT ps.session_id) FILTER (WHERE pr.user_id = %(user_id)s) AS my_sessions
           FROM play_sessions ps
           LEFT JOIN play_results pr ON pr.session_id = ps.session_id
           GROUP BY ps.event_id) s ON s.event_id = e.event_id
WHERE r.user_id = %(user_id)s
  AND r.status = 'confirmed'
  AND e.status = 'scheduled'
  AND e.start_time <= now()
ORDER BY e.start_time DESC
LIMIT %(limit)s
"""

# Q-09: personal play history summary - plays, wins and win rate per game.
PLAY_SUMMARY_SQL = """
SELECT g.game_id, g.name,
       COUNT(*)                                          AS plays,
       SUM(CASE WHEN pr.is_winner THEN 1 ELSE 0 END)     AS wins,
       ROUND(SUM(CASE WHEN pr.is_winner THEN 1 ELSE 0 END)::numeric / COUNT(*) * 100, 1) AS win_rate_pct,
       MAX(ps.started_at)                                AS last_played,
       EXISTS (SELECT 1 FROM game_reviews gr
               WHERE gr.user_id = pr.user_id AND gr.game_id = g.game_id) AS reviewed
FROM play_results pr
JOIN play_sessions ps ON ps.session_id = pr.session_id
JOIN games g          ON g.game_id = ps.game_id
WHERE pr.user_id = %s
GROUP BY g.game_id, g.name, pr.user_id
ORDER BY plays DESC, g.name
"""

PLAY_TOTALS_SQL = """
SELECT COUNT(*)                                       AS plays,
       COALESCE(SUM(CASE WHEN pr.is_winner THEN 1 ELSE 0 END), 0) AS wins,
       COUNT(DISTINCT ps.game_id)                     AS games,
       COUNT(DISTINCT ps.event_id)                    AS events
FROM play_results pr
JOIN play_sessions ps ON ps.session_id = pr.session_id
WHERE pr.user_id = %s
"""

MY_RECENT_PLAYS_SQL = """
SELECT ps.session_id, ps.started_at, g.game_id, g.name AS game, e.title AS event_title,
       pr.score, pr.is_winner
FROM play_results pr
JOIN play_sessions ps ON ps.session_id = pr.session_id
JOIN games g          ON g.game_id = ps.game_id
JOIN events e         ON e.event_id = ps.event_id
WHERE pr.user_id = %s
ORDER BY ps.started_at DESC NULLS LAST, ps.session_id DESC
LIMIT %s
"""


def my_upcoming_events(user_id):
    return query_all(MY_UPCOMING_EVENTS_SQL, (user_id,))


def my_past_events(user_id, limit=10):
    return query_all(MY_PAST_EVENTS_SQL, {"user_id": user_id, "limit": limit})


def play_summary(user_id):
    """Q-09 for one user."""
    return query_all(PLAY_SUMMARY_SQL, (user_id,))


def play_totals(user_id):
    return query_one(PLAY_TOTALS_SQL, (user_id,))


def my_recent_plays(user_id, limit=10):
    return query_all(MY_RECENT_PLAYS_SQL, (user_id, limit))


# ---------------------------------------------------------------------------
# FR-19: game statistics and most played games (Q-08)
# ---------------------------------------------------------------------------

# Q-08: times played, average number of players and top 3 winners per game.
# game_id NULL = every game (the "most played games" list); otherwise the statistics of one game.
GAME_STATS_SQL = """
WITH session_size AS (
    SELECT session_id, COUNT(*) AS n_players FROM play_results GROUP BY session_id
), game_stats AS (
    SELECT ps.game_id, COUNT(*) AS times_played, ROUND(AVG(ss.n_players), 2) AS avg_players,
           MAX(ps.started_at) AS last_played
    FROM play_sessions ps JOIN session_size ss ON ss.session_id = ps.session_id
    GROUP BY ps.game_id
), wins AS (
    SELECT ps.game_id, pr.user_id, SUM(CASE WHEN pr.is_winner THEN 1 ELSE 0 END) AS wins
    FROM play_sessions ps JOIN play_results pr ON pr.session_id = ps.session_id
    GROUP BY ps.game_id, pr.user_id
), ranked AS (
    SELECT game_id, user_id, wins,
           RANK() OVER (PARTITION BY game_id ORDER BY wins DESC) AS rnk
    FROM wins WHERE wins > 0
)
SELECT g.game_id, g.name, gs.times_played, gs.avg_players, gs.last_played,
       string_agg(p.display_name || ' (' || r.wins || ')', ', ' ORDER BY r.rnk, p.display_name) AS top_winners,
       COUNT(*) OVER () AS total_count
FROM game_stats gs
JOIN games g ON g.game_id = gs.game_id
LEFT JOIN ranked r        ON r.game_id = gs.game_id AND r.rnk <= 3
LEFT JOIN user_profiles p ON p.user_id = r.user_id
WHERE %(game_id)s::int IS NULL OR g.game_id = %(game_id)s::int
GROUP BY g.game_id, g.name, gs.times_played, gs.avg_players, gs.last_played
ORDER BY gs.times_played DESC, g.name
LIMIT %(limit)s OFFSET %(offset)s
"""

GAME_SQL = """
SELECT g.game_id, g.name, g.publication_year, g.min_players, g.max_players
FROM games g WHERE g.game_id = %s
"""

GAME_RECENT_SESSIONS_SQL = """
SELECT ps.session_id, ps.started_at, ps.duration_minutes, e.event_id, e.title AS event_title,
       COUNT(pr.user_id) AS n_players,
       string_agg(p.display_name, ', ' ORDER BY p.display_name) FILTER (WHERE pr.is_winner) AS winner
FROM play_sessions ps
JOIN events e             ON e.event_id = ps.event_id
LEFT JOIN play_results pr ON pr.session_id = ps.session_id
LEFT JOIN user_profiles p ON p.user_id = pr.user_id
WHERE ps.game_id = %s
GROUP BY ps.session_id, e.event_id
ORDER BY ps.started_at DESC NULLS LAST, ps.session_id DESC
LIMIT %s
"""


def most_played_games(page=1, page_size=PAGE_SIZE):
    """Q-08 for every game that was played, one page. Each row carries total_count for paging."""
    return query_all(GAME_STATS_SQL, {"game_id": None, "limit": page_size,
                                      "offset": (page - 1) * page_size})


def game_stats(game_id):
    """Q-08 for one game, or None if the game was never played."""
    return query_one(GAME_STATS_SQL, {"game_id": game_id, "limit": 1, "offset": 0})


def get_game(game_id):
    return query_one(GAME_SQL, (game_id,))


def game_recent_sessions(game_id, limit=10):
    return query_all(GAME_RECENT_SESSIONS_SQL, (game_id, limit))


# ---------------------------------------------------------------------------
# FR-20: reviews
# ---------------------------------------------------------------------------

GAME_REVIEWS_SQL = """
SELECT gr.user_id, p.display_name, gr.rating, gr.comment, gr.created_at, gr.updated_at
FROM game_reviews gr
JOIN user_profiles p ON p.user_id = gr.user_id
WHERE gr.game_id = %s
ORDER BY gr.updated_at DESC
"""

GAME_RATING_SQL = """
SELECT ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS n
FROM game_reviews WHERE game_id = %s
"""

MY_REVIEW_SQL = "SELECT rating, comment, updated_at FROM game_reviews WHERE user_id = %s AND game_id = %s"

HAS_PLAYED_SQL = """
SELECT EXISTS (SELECT 1 FROM play_results pr
               JOIN play_sessions ps ON ps.session_id = pr.session_id
               WHERE pr.user_id = %s AND ps.game_id = %s) AS has_played
"""

# The row is inserted only if the user has a play result for the game (EXISTS).
# PRIMARY KEY (user_id, game_id): a second review of the same game updates the first one.
SAVE_REVIEW_SQL = """
INSERT INTO game_reviews (user_id, game_id, rating, comment)
SELECT %(user_id)s::int, %(game_id)s::int, %(rating)s::smallint, %(comment)s::varchar
WHERE EXISTS (SELECT 1 FROM play_results pr
              JOIN play_sessions ps ON ps.session_id = pr.session_id
              WHERE pr.user_id = %(user_id)s AND ps.game_id = %(game_id)s)
ON CONFLICT (user_id, game_id) DO UPDATE
    SET rating = EXCLUDED.rating, comment = EXCLUDED.comment, updated_at = now()
RETURNING rating
"""

DELETE_REVIEW_SQL = "DELETE FROM game_reviews WHERE user_id = %s AND game_id = %s"

MY_REVIEWS_SQL = """
SELECT gr.game_id, g.name, gr.rating, gr.comment, gr.updated_at
FROM game_reviews gr
JOIN games g ON g.game_id = gr.game_id
WHERE gr.user_id = %s
ORDER BY gr.updated_at DESC
"""


def game_reviews(game_id):
    return query_all(GAME_REVIEWS_SQL, (game_id,))


def game_rating(game_id):
    return query_one(GAME_RATING_SQL, (game_id,))


def my_review(user_id, game_id):
    return query_one(MY_REVIEW_SQL, (user_id, game_id))


def has_played(user_id, game_id):
    return query_one(HAS_PLAYED_SQL, (user_id, game_id))["has_played"]


def save_review(user_id, game_id, rating, comment):
    """FR-20 write / edit. Returns False if the user never played the game (nothing is saved then)."""
    row = execute(SAVE_REVIEW_SQL, {"user_id": user_id, "game_id": game_id,
                                    "rating": rating, "comment": comment}, returning=True)
    return row is not None


def delete_review(user_id, game_id):
    """FR-20 delete. Used for the user's own review and by admins for any review. Returns the row count."""
    return execute(DELETE_REVIEW_SQL, (user_id, game_id))


def my_reviews(user_id):
    return query_all(MY_REVIEWS_SQL, (user_id,))
