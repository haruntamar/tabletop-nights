-- Milestone 3 report, sections 4.1 and 4.3: the rows of every table, the rules that the sample data keeps,
-- and one game night with every row that refers to it. Read-only.
--   psql "$DATABASE_URL" -X -a -f docs/milestone3/evidence/4.3-data.sql
\pset null '(null)'
SET TIME ZONE 'Europe/Istanbul';

-- D1. Rows per table, as loaded by python db/seed.py
WITH counts (table_name, row_count) AS (
              SELECT 'users',               COUNT(*) FROM users
    UNION ALL SELECT 'user_profiles',       COUNT(*) FROM user_profiles
    UNION ALL SELECT 'games',               COUNT(*) FROM games
    UNION ALL SELECT 'categories',          COUNT(*) FROM categories
    UNION ALL SELECT 'game_categories',     COUNT(*) FROM game_categories
    UNION ALL SELECT 'collection_items',    COUNT(*) FROM collection_items
    UNION ALL SELECT 'venues',              COUNT(*) FROM venues
    UNION ALL SELECT 'events',              COUNT(*) FROM events
    UNION ALL SELECT 'event_registrations', COUNT(*) FROM event_registrations
    UNION ALL SELECT 'event_games',         COUNT(*) FROM event_games
    UNION ALL SELECT 'play_sessions',       COUNT(*) FROM play_sessions
    UNION ALL SELECT 'play_results',        COUNT(*) FROM play_results
    UNION ALL SELECT 'game_reviews',        COUNT(*) FROM game_reviews)
SELECT table_name, row_count FROM counts
UNION ALL SELECT 'all tables', SUM(row_count) FROM counts;

-- D2. What the data looks like: accounts, game nights and registrations
SELECT role, COUNT(*) AS accounts, COUNT(*) FILTER (WHERE NOT is_active) AS suspended
FROM users GROUP BY role ORDER BY role;
SELECT CASE WHEN status = 'cancelled' THEN 'cancelled'
            WHEN start_time > now() THEN 'upcoming' ELSE 'past' END AS game_nights,
       COUNT(*) AS count, MIN(start_time)::date AS first, MAX(start_time)::date AS last
FROM events GROUP BY 1 ORDER BY 1;
SELECT status, COUNT(*) AS registrations,
       COUNT(*) FILTER (WHERE attendance = 'attended') AS attended,
       COUNT(*) FILTER (WHERE attendance = 'no_show')  AS no_shows
FROM event_registrations GROUP BY status ORDER BY status;

-- D3. Rules that the sample data keeps. Each line counts the rows that would break one rule: 0 means kept.
SELECT 'D3.1 no game night has more confirmed participants than seats' AS rule, COUNT(*) AS rows_breaking_it
FROM (SELECT e.event_id FROM events e
      JOIN event_registrations r ON r.event_id = e.event_id AND r.status = 'confirmed'
      GROUP BY e.event_id, e.max_players HAVING COUNT(*) > e.max_players) x
UNION ALL
SELECT 'D3.2 no game night has more seats than its venue holds', COUNT(*)
FROM events e JOIN venues v ON v.venue_id = e.venue_id WHERE e.max_players > v.capacity
UNION ALL
SELECT 'D3.3 every member has exactly one profile', COUNT(*)
FROM users u WHERE NOT EXISTS (SELECT 1 FROM user_profiles p WHERE p.user_id = u.user_id)
UNION ALL
SELECT 'D3.4 the host of a game night has a confirmed seat at it', COUNT(*)
FROM events e WHERE e.host_id IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM event_registrations r
                  WHERE r.event_id = e.event_id AND r.user_id = e.host_id AND r.status = 'confirmed')
UNION ALL
SELECT 'D3.5 a game night with a waitlist has no free seat', COUNT(*)
FROM events e
WHERE EXISTS (SELECT 1 FROM event_registrations r WHERE r.event_id = e.event_id AND r.status = 'waitlisted')
  AND (SELECT COUNT(*) FROM event_registrations r
       WHERE r.event_id = e.event_id AND r.status = 'confirmed') < e.max_players
UNION ALL
SELECT 'D3.6 attendance only for confirmed seats at game nights that have started', COUNT(*)
FROM event_registrations r JOIN events e ON e.event_id = r.event_id
WHERE r.attendance IS NOT NULL AND (r.status <> 'confirmed' OR e.start_time > now())
UNION ALL
SELECT 'D3.7 a brought copy belongs to the host or a confirmed participant', COUNT(*)
FROM event_games eg
JOIN collection_items ci ON ci.item_id = eg.item_id
JOIN events e ON e.event_id = eg.event_id
WHERE ci.user_id IS DISTINCT FROM e.host_id
  AND NOT EXISTS (SELECT 1 FROM event_registrations r
                  WHERE r.event_id = e.event_id AND r.user_id = ci.user_id AND r.status = 'confirmed')
UNION ALL
SELECT 'D3.8 a play is inside its game night, which is not cancelled', COUNT(*)
FROM play_sessions ps JOIN events e ON e.event_id = ps.event_id
WHERE e.status <> 'scheduled' OR ps.started_at < e.start_time OR ps.started_at >= e.end_time
   OR ps.started_at > now()
UNION ALL
SELECT 'D3.9 every player had a confirmed seat and was not a no-show', COUNT(*)
FROM play_results pr JOIN play_sessions ps ON ps.session_id = pr.session_id
WHERE NOT EXISTS (SELECT 1 FROM event_registrations r
                  WHERE r.event_id = ps.event_id AND r.user_id = pr.user_id
                    AND r.status = 'confirmed' AND r.attendance IS DISTINCT FROM 'no_show')
UNION ALL
SELECT 'D3.10 the number of players of a play fits the game', COUNT(*)
FROM (SELECT ps.session_id FROM play_sessions ps
      JOIN games g ON g.game_id = ps.game_id
      JOIN play_results pr ON pr.session_id = ps.session_id
      GROUP BY ps.session_id, g.min_players, g.max_players
      HAVING COUNT(*) NOT BETWEEN g.min_players AND g.max_players) x
UNION ALL
SELECT 'D3.11 every play has exactly one winner', COUNT(*)
FROM (SELECT ps.session_id FROM play_sessions ps
      LEFT JOIN play_results pr ON pr.session_id = ps.session_id AND pr.is_winner
      GROUP BY ps.session_id HAVING COUNT(pr.user_id) <> 1) x
UNION ALL
SELECT 'D3.12 a review is only for a game the member has played', COUNT(*)
FROM game_reviews gr
WHERE NOT EXISTS (SELECT 1 FROM play_results pr JOIN play_sessions ps ON ps.session_id = pr.session_id
                  WHERE pr.user_id = gr.user_id AND ps.game_id = gr.game_id);

-- D4. One game night and every row that refers to it: a past game night with at least two plays and
--     at most ten registrations, the one with the most plays.
SELECT e.event_id AS night
FROM events e
WHERE e.status = 'scheduled' AND e.start_time < now()
  AND (SELECT COUNT(*) FROM play_sessions ps WHERE ps.event_id = e.event_id) >= 2
  AND (SELECT COUNT(*) FROM event_registrations r WHERE r.event_id = e.event_id) <= 10
ORDER BY (SELECT COUNT(*) FROM play_sessions ps WHERE ps.event_id = e.event_id) DESC, e.event_id
LIMIT 1 \gset

-- D4.1 events, venues, users: the game night, its venue and its host
SELECT e.event_id, e.title, to_char(e.start_time, 'DD Mon YYYY HH24:MI') AS starts,
       to_char(e.end_time, 'HH24:MI') AS ends, e.max_players AS seats,
       v.name AS venue, v.venue_type, v.capacity, p.display_name AS host
FROM events e
JOIN venues v ON v.venue_id = e.venue_id
LEFT JOIN user_profiles p ON p.user_id = e.host_id
WHERE e.event_id = :night;

-- D4.2 event_registrations: who registered, in queue order
SELECT r.user_id, p.display_name AS member, r.status, r.attendance,
       to_char(r.registered_at, 'DD Mon HH24:MI') AS registered
FROM event_registrations r JOIN user_profiles p ON p.user_id = r.user_id
WHERE r.event_id = :night ORDER BY r.registered_at;

-- D4.3 event_games and collection_items: the copies brought to the night, and their owners
SELECT eg.item_id, g.name AS game, p.display_name AS brought_by, eg.status
FROM event_games eg
JOIN collection_items ci ON ci.item_id = eg.item_id
JOIN games g ON g.game_id = ci.game_id
JOIN user_profiles p ON p.user_id = ci.user_id
WHERE eg.event_id = :night ORDER BY eg.status, g.name;

-- D4.4 play_sessions and play_results: the plays of the night, with every player's score
SELECT ps.session_id, g.name AS game, to_char(ps.started_at, 'HH24:MI') AS started,
       ps.duration_minutes AS minutes, p.display_name AS player, pr.score,
       CASE WHEN pr.is_winner THEN 'winner' ELSE '' END AS result
FROM play_sessions ps
JOIN games g ON g.game_id = ps.game_id
JOIN play_results pr ON pr.session_id = ps.session_id
JOIN user_profiles p ON p.user_id = pr.user_id
WHERE ps.event_id = :night
ORDER BY ps.started_at, pr.is_winner DESC, pr.score DESC NULLS LAST;

-- D4.5 game_reviews and game_categories: what the players of the night wrote about the games they played there
SELECT g.name AS game,
       (SELECT string_agg(c.name, ', ' ORDER BY c.name) FROM game_categories gc
        JOIN categories c ON c.category_id = gc.category_id WHERE gc.game_id = g.game_id) AS categories,
       p.display_name AS reviewer, gr.rating, left(gr.comment, 40) AS comment
FROM game_reviews gr
JOIN games g ON g.game_id = gr.game_id
JOIN user_profiles p ON p.user_id = gr.user_id
WHERE (gr.user_id, gr.game_id) IN (SELECT pr.user_id, ps.game_id
                                   FROM play_sessions ps JOIN play_results pr ON pr.session_id = ps.session_id
                                   WHERE ps.event_id = :night)
ORDER BY g.name, p.display_name;
