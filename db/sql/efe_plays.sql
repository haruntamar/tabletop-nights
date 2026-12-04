-- =====================================================================
-- Efe Bekteş - play_sessions, play_results, game_reviews
-- FR-17, FR-18, FR-19, FR-20 · complex queries Q-08, Q-09
--
-- Run:  docker exec -i tabletop_db psql -U tabletop -d tabletop < db/sql/efe_plays.sql
-- Write operations run inside BEGIN ... ROLLBACK so the demo can be repeated.
-- =====================================================================
\set ON_ERROR_STOP on
\pset pager off

-- A past event with at least 3 attendees and an approved game that fits them.
SELECT e.event_id AS ev, ci.game_id AS ev_game
FROM events e
JOIN event_games eg      ON eg.event_id = e.event_id AND eg.status = 'approved'
JOIN collection_items ci ON ci.item_id = eg.item_id
JOIN games g             ON g.game_id = ci.game_id
WHERE e.start_time < now() AND e.status = 'scheduled'
  AND g.min_players <= 3 AND g.max_players >= 3
  AND (SELECT COUNT(*) FROM event_registrations r
       WHERE r.event_id = e.event_id AND r.attendance = 'attended') >= 3
ORDER BY e.start_time DESC LIMIT 1 \gset

BEGIN;
-- ---------------------------------------------------------------------
-- FR-17  Record a played game: session + one result row per player, one transaction
-- ---------------------------------------------------------------------
SELECT array_agg(user_id ORDER BY user_id) AS players_arr
FROM (SELECT user_id FROM event_registrations
      WHERE event_id = :ev AND attendance = 'attended'
      ORDER BY user_id LIMIT 3) x \gset

INSERT INTO play_sessions (event_id, game_id, recorded_by, started_at, duration_minutes, notes)
SELECT :ev, :ev_game, (:'players_arr'::int[])[1],
       e.start_time + interval '30 minutes', 50, 'Recorded by the CRUD demo'
FROM events e WHERE e.event_id = :ev
RETURNING session_id \gset new_

-- Only attended participants of this event can get a result row.
INSERT INTO play_results (session_id, user_id, score, is_winner)
SELECT :new_session_id, r.user_id, 40 + 10 * row_number() OVER (ORDER BY r.user_id), FALSE
FROM event_registrations r
WHERE r.event_id = :ev AND r.attendance = 'attended'
  AND r.user_id = ANY (:'players_arr'::int[]);

-- the highest score wins
UPDATE play_results SET is_winner = TRUE
WHERE session_id = :new_session_id
  AND score = (SELECT MAX(score) FROM play_results WHERE session_id = :new_session_id);

-- R: the recorded session
SELECT ps.session_id, g.name AS game, p.display_name, pr.score, pr.is_winner
FROM play_sessions ps
JOIN games g          ON g.game_id = ps.game_id
JOIN play_results pr  ON pr.session_id = ps.session_id
JOIN user_profiles p  ON p.user_id = pr.user_id
WHERE ps.session_id = :new_session_id
ORDER BY pr.score DESC;

-- U: edit the session; results are replaced (DELETE + INSERT) in the app
UPDATE play_sessions SET duration_minutes = 65, notes = 'Edited' WHERE session_id = :new_session_id;
UPDATE play_results SET score = score + 5
WHERE session_id = :new_session_id AND NOT is_winner;

-- CHECK: duration must be between 1 and 1440 minutes
SAVEPOINT dur;
\set ON_ERROR_STOP off
UPDATE play_sessions SET duration_minutes = 0 WHERE session_id = :new_session_id;   -- fails
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT dur;

-- ---------------------------------------------------------------------
-- FR-20  Reviews: only allowed if the user has played the game (EXISTS check)
-- ---------------------------------------------------------------------
SELECT user_id AS reviewer FROM play_results WHERE session_id = :new_session_id LIMIT 1 \gset

INSERT INTO game_reviews (user_id, game_id, rating, comment)
SELECT :reviewer, :ev_game, 4, 'Çok keyifliydi, tekrar oynarız.'
WHERE EXISTS (SELECT 1 FROM play_results pr JOIN play_sessions ps ON ps.session_id = pr.session_id
              WHERE pr.user_id = :reviewer AND ps.game_id = :ev_game)
ON CONFLICT (user_id, game_id) DO UPDATE
    SET rating = EXCLUDED.rating, comment = EXCLUDED.comment, updated_at = now()
RETURNING user_id, game_id, rating;

UPDATE game_reviews SET rating = 5, updated_at = now() WHERE user_id = :reviewer AND game_id = :ev_game;

-- CHECK (rating BETWEEN 1 AND 5)
SAVEPOINT rating;
\set ON_ERROR_STOP off
UPDATE game_reviews SET rating = 7 WHERE user_id = :reviewer AND game_id = :ev_game;   -- fails
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT rating;

DELETE FROM game_reviews WHERE user_id = :reviewer AND game_id = :ev_game;

-- D: deleting a session cascades to its results
DELETE FROM play_sessions WHERE session_id = :new_session_id;
SELECT COUNT(*) AS results_left FROM play_results WHERE session_id = :new_session_id;   -- 0
ROLLBACK;

-- ---------------------------------------------------------------------
-- Q-08  Game statistics: times played, average players, top 3 winners per game
-- ---------------------------------------------------------------------
WITH session_size AS (
    SELECT session_id, COUNT(*) AS n_players FROM play_results GROUP BY session_id
), game_stats AS (
    SELECT ps.game_id, COUNT(*) AS times_played, ROUND(AVG(ss.n_players), 2) AS avg_players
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
SELECT g.name, gs.times_played, gs.avg_players,
       string_agg(p.display_name || ' (' || r.wins || ')', ', ' ORDER BY r.rnk, p.display_name) AS top_winners
FROM game_stats gs
JOIN games g ON g.game_id = gs.game_id
LEFT JOIN ranked r        ON r.game_id = gs.game_id AND r.rnk <= 3
LEFT JOIN user_profiles p ON p.user_id = r.user_id
GROUP BY g.name, gs.times_played, gs.avg_players
ORDER BY gs.times_played DESC, g.name
LIMIT 10;

-- ---------------------------------------------------------------------
-- Q-09  Personal play history summary: plays, wins and win rate per game
--       (for the most active player in the data set)
-- ---------------------------------------------------------------------
SELECT user_id AS player FROM play_results GROUP BY user_id ORDER BY COUNT(*) DESC LIMIT 1 \gset

SELECT g.name,
       COUNT(*)                                          AS plays,
       SUM(CASE WHEN pr.is_winner THEN 1 ELSE 0 END)     AS wins,
       ROUND(SUM(CASE WHEN pr.is_winner THEN 1 ELSE 0 END)::numeric / COUNT(*) * 100, 1) AS win_rate_pct
FROM play_results pr
JOIN play_sessions ps ON ps.session_id = pr.session_id
JOIN games g          ON g.game_id = ps.game_id
WHERE pr.user_id = :player
GROUP BY g.game_id, g.name
ORDER BY plays DESC, g.name;
