-- Milestone 3 report, section 3.3: every statement marked T breaks one constraint on purpose.
-- All of it runs in one transaction that is rolled back at the end, so no test row stays in the database.
-- ON_ERROR_ROLLBACK undoes only the failed statement, and the script goes on with the next one.
--   psql "$DATABASE_URL" -X -a -f docs/milestone3/evidence/3.3-constraints.sql
\set ON_ERROR_ROLLBACK on
\pset null '(null)'
SET TIME ZONE 'Europe/Istanbul';
BEGIN;

-- T1. FOREIGN KEY collection_items.user_id: a copy for a member who does not exist.
INSERT INTO collection_items (user_id, game_id) VALUES (999999, 1);

-- T2. UNIQUE users.username: a second account named demo.
INSERT INTO users (username, email, password_hash) VALUES ('demo', 'second.demo@example.com', 'x');

-- T3. CHECK users.email = lower(email): an address with capital letters.
INSERT INTO users (username, email, password_hash) VALUES ('test_member', 'Test.Member@Example.com', 'x');

-- T4. NOT NULL users.password_hash: an account without a password.
INSERT INTO users (username, email) VALUES ('test_member', 'test.member@example.com');

-- T5. PRIMARY KEY user_profiles.user_id: a second profile for one member (1:1).
INSERT INTO user_profiles (user_id, display_name)
SELECT user_id, 'A second profile' FROM users WHERE username = 'demo';

-- T6. CHECK games_players_range: fewer maximum players than minimum players.
INSERT INTO games (name, min_players, max_players, min_playtime, max_playtime)
VALUES ('Test game', 4, 2, 30, 60);

-- T7. UNIQUE NULLS NOT DISTINCT (name, publication_year): the same game twice without a year.
--     The first INSERT is accepted, the second is refused.
INSERT INTO games (name, min_players, max_players, min_playtime, max_playtime)
VALUES ('Test game', 2, 4, 30, 60);
INSERT INTO games (name, min_players, max_players, min_playtime, max_playtime)
VALUES ('Test game', 2, 4, 30, 60);

-- T8. UNIQUE collection_items (user_id, game_id): the same game twice in one collection.
INSERT INTO collection_items (user_id, game_id)
SELECT user_id, game_id FROM collection_items ORDER BY item_id LIMIT 1;

-- T9. CHECK events_time_order: a game night that ends before it starts.
INSERT INTO events (venue_id, title, start_time, end_time, max_players)
SELECT venue_id, 'Test night', now() + interval '1 day', now() + interval '1 day' - interval '1 hour', 2
FROM venues ORDER BY venue_id LIMIT 1;

-- T10. Trigger events_capacity_check: more seats than the venue holds.
INSERT INTO events (venue_id, title, start_time, end_time, max_players)
SELECT venue_id, 'Test night', now() + interval '1 day', now() + interval '1 day 3 hours', capacity + 1
FROM venues WHERE capacity < 30 ORDER BY capacity, venue_id LIMIT 1;

-- T10b. Trigger venues_capacity_check: lowering a venue's capacity below a scheduled event's max_players.
UPDATE venues v
SET capacity = e.max_players - 1
FROM (SELECT venue_id, max_players FROM events WHERE status = 'scheduled' AND max_players > 2 ORDER BY event_id LIMIT 1) e
WHERE v.venue_id = e.venue_id;

-- T11. CHECK events.max_players BETWEEN 2 AND 30: a game night for one player.
INSERT INTO events (venue_id, title, start_time, end_time, max_players)
SELECT venue_id, 'Test night', now() + interval '1 day', now() + interval '1 day 3 hours', 1
FROM venues ORDER BY venue_id LIMIT 1;

-- T12. PRIMARY KEY event_registrations (event_id, user_id): a member registered twice for one game night.
INSERT INTO event_registrations (event_id, user_id, status)
SELECT event_id, user_id, 'confirmed' FROM event_registrations ORDER BY event_id, user_id LIMIT 1;

-- T13. CHECK event_registrations.status: a status outside the list.
UPDATE event_registrations SET status = 'maybe'
WHERE (event_id, user_id) = (SELECT event_id, user_id FROM event_registrations
                             ORDER BY event_id, user_id LIMIT 1);

-- T14. CHECK event_registrations_attendance_confirmed: attendance for a waitlisted registration.
UPDATE event_registrations SET attendance = 'attended'
WHERE (event_id, user_id) = (SELECT event_id, user_id FROM event_registrations
                             WHERE status = 'waitlisted' ORDER BY event_id, user_id LIMIT 1);

-- T15. PRIMARY KEY event_games (event_id, item_id): the same copy offered twice for one game night.
INSERT INTO event_games (event_id, item_id)
SELECT event_id, item_id FROM event_games ORDER BY event_id, item_id LIMIT 1;

-- T16. CHECK play_sessions.duration_minutes BETWEEN 1 AND 1440: a play of 0 minutes.
INSERT INTO play_sessions (event_id, game_id, duration_minutes)
SELECT event_id, game_id, 0 FROM play_sessions ORDER BY session_id LIMIT 1;

-- T17. PRIMARY KEY play_results (session_id, user_id): one player twice in one play.
INSERT INTO play_results (session_id, user_id)
SELECT session_id, user_id FROM play_results ORDER BY session_id, user_id LIMIT 1;

-- T18. CHECK game_reviews.rating BETWEEN 1 AND 5: a rating of 6.
INSERT INTO game_reviews (user_id, game_id, rating)
SELECT pr.user_id, ps.game_id, 6
FROM play_results pr JOIN play_sessions ps ON ps.session_id = pr.session_id
WHERE NOT EXISTS (SELECT 1 FROM game_reviews r WHERE r.user_id = pr.user_id AND r.game_id = ps.game_id)
ORDER BY ps.session_id, pr.user_id LIMIT 1;

-- T19. ON DELETE RESTRICT collection_items.game_id: a game that members own cannot be deleted.
DELETE FROM games WHERE game_id = (SELECT game_id FROM collection_items ORDER BY item_id LIMIT 1);

-- T20. ON DELETE RESTRICT events.venue_id: a venue with game nights cannot be deleted.
DELETE FROM venues WHERE venue_id = (SELECT venue_id FROM events ORDER BY event_id LIMIT 1);

-- T21. ON DELETE CASCADE and SET DEFAULT: deleting a member deletes his profile, copies and reviews
--      in the same statement. The game nights he hosted, his registrations and play results stay,
--      reassigned to the anonymous sentinel user (user_id = 0, 'Deleted User').
SELECT u.user_id AS member_id, u.username AS member
FROM users u
WHERE u.role = 'user' AND u.username NOT IN ('demo', 'admin')
  AND EXISTS (SELECT 1 FROM events e WHERE e.host_id = u.user_id)
  AND EXISTS (SELECT 1 FROM game_reviews r WHERE r.user_id = u.user_id)
ORDER BY u.user_id LIMIT 1 \gset
SELECT string_agg(event_id::text, ',' ORDER BY event_id) AS hosted FROM events WHERE host_id = :member_id \gset
\echo 'The member:' :member_id :member ' Game nights he hosted:' :hosted
SELECT (SELECT COUNT(*) FROM user_profiles       WHERE user_id = :member_id) AS profiles,
       (SELECT COUNT(*) FROM collection_items    WHERE user_id = :member_id) AS copies,
       (SELECT COUNT(*) FROM event_registrations WHERE user_id = :member_id) AS registrations,
       (SELECT COUNT(*) FROM play_results        WHERE user_id = :member_id) AS results,
       (SELECT COUNT(*) FROM game_reviews        WHERE user_id = :member_id) AS reviews,
       (SELECT COUNT(*) FROM events              WHERE host_id = :member_id) AS hosted_nights;
DELETE FROM users WHERE user_id = :member_id;
SELECT (SELECT COUNT(*) FROM user_profiles       WHERE user_id = :member_id) AS profiles,
       (SELECT COUNT(*) FROM collection_items    WHERE user_id = :member_id) AS copies,
       (SELECT COUNT(*) FROM event_registrations WHERE user_id = :member_id) AS registrations,
       (SELECT COUNT(*) FROM play_results        WHERE user_id = :member_id) AS results,
       (SELECT COUNT(*) FROM game_reviews        WHERE user_id = :member_id) AS reviews;
SELECT event_id, title, host_id FROM events WHERE event_id IN (:hosted) ORDER BY event_id;

-- T22. A correct row is accepted: the constraints do not stop valid data.
INSERT INTO categories (name, description) VALUES ('Test category', 'Accepted, then rolled back')
RETURNING category_id, name;

ROLLBACK;

-- After the rollback: no test row is left, and the deleted member is back with his rows.
SELECT (SELECT COUNT(*) FROM games      WHERE name = 'Test game')      AS test_games,
       (SELECT COUNT(*) FROM categories WHERE name = 'Test category') AS test_categories,
       (SELECT COUNT(*) FROM users      WHERE user_id = :member_id)    AS member_back,
       (SELECT COUNT(*) FROM events     WHERE host_id = :member_id)    AS hosted_nights;
