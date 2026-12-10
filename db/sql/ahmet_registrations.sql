-- =====================================================================
-- Ahmet Arif Akçay - event_registrations, event_games
-- FR-13, FR-14, FR-15, FR-16 · complex queries Q-06, Q-07
--
-- Run:  docker exec -i tabletop_db psql -U tabletop -d tabletop < db/sql/ahmet_registrations.sql
-- Write operations run inside BEGIN ... ROLLBACK so the demo can be repeated.
-- =====================================================================
\set ON_ERROR_STOP on
\pset pager off

-- A full upcoming event that already has a waitlist, and a user who is not registered.
SELECT e.event_id AS ev, e.max_players AS ev_max, e.host_id AS ev_host
FROM events e
WHERE e.status = 'scheduled' AND e.start_time > now()
  AND EXISTS (SELECT 1 FROM event_registrations r WHERE r.event_id = e.event_id AND r.status = 'waitlisted')
ORDER BY e.start_time LIMIT 1 \gset

SELECT u.user_id AS newcomer
FROM users u
JOIN user_profiles up ON up.user_id = u.user_id
WHERE u.is_active
  AND (SELECT e.experience_level FROM events e WHERE e.event_id = :ev) IN ('any', up.experience_level)
  AND NOT EXISTS (SELECT 1 FROM event_registrations r WHERE r.event_id = :ev AND r.user_id = u.user_id)
ORDER BY u.user_id LIMIT 1 \gset

-- ---------------------------------------------------------------------
-- FR-14  Register for an event (NFR-07: the seat limit can never be exceeded)
--   1. lock the event row, 2. count confirmed seats, 3. insert confirmed or waitlisted.
--   ON CONFLICT re-activates an earlier cancelled registration.
-- ---------------------------------------------------------------------
BEGIN;
SELECT event_id, max_players FROM events WHERE event_id = :ev FOR UPDATE;

INSERT INTO event_registrations (event_id, user_id, status)
SELECT e.event_id, :newcomer,
       CASE WHEN (SELECT COUNT(*) FROM event_registrations r
                  WHERE r.event_id = e.event_id AND r.status = 'confirmed') < e.max_players
            THEN 'confirmed' ELSE 'waitlisted' END
FROM events e
WHERE e.event_id = :ev AND e.status = 'scheduled' AND e.start_time > now()
ON CONFLICT (event_id, user_id) DO UPDATE
    SET status = EXCLUDED.status, registered_at = now(), updated_at = now(), attendance = NULL
    WHERE event_registrations.status = 'cancelled'
RETURNING event_id, user_id, status;

-- PRIMARY KEY (event_id, user_id): a second plain insert for the same user fails
SAVEPOINT dup;
\set ON_ERROR_STOP off
INSERT INTO event_registrations (event_id, user_id, status) VALUES (:ev, :newcomer, 'confirmed');
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT dup;

-- ---------------------------------------------------------------------
-- FR-15  Cancel a confirmed registration and promote the first waitlisted user (Q-06)
--   Both statements run in the same transaction.
-- ---------------------------------------------------------------------
SELECT user_id AS leaving FROM event_registrations
WHERE event_id = :ev AND status = 'confirmed' AND user_id <> :ev_host
ORDER BY registered_at DESC LIMIT 1 \gset

UPDATE event_registrations SET status = 'cancelled', updated_at = now()
WHERE event_id = :ev AND user_id = :leaving AND status = 'confirmed';

UPDATE event_registrations SET status = 'confirmed', updated_at = now()
WHERE (event_id, user_id) = (
    SELECT event_id, user_id FROM event_registrations
    WHERE event_id = :ev AND status = 'waitlisted'
    ORDER BY registered_at
    LIMIT 1
    FOR UPDATE)
RETURNING user_id AS promoted_user, status;

-- Seats are still within the limit:
SELECT COUNT(*) FILTER (WHERE status = 'confirmed') AS confirmed, :ev_max AS max_players
FROM event_registrations WHERE event_id = :ev;

-- ---------------------------------------------------------------------
-- FR-13  Games at an event: an attendee offers a copy (pending), the host approves it
-- ---------------------------------------------------------------------
SELECT ci.item_id AS offered_item
FROM collection_items ci
JOIN event_registrations r ON r.user_id = ci.user_id AND r.event_id = :ev AND r.status = 'confirmed'
WHERE NOT EXISTS (SELECT 1 FROM event_games eg WHERE eg.event_id = :ev AND eg.item_id = ci.item_id)
LIMIT 1 \gset

INSERT INTO event_games (event_id, item_id, status) VALUES (:ev, :offered_item, 'pending');
UPDATE event_games SET status = 'approved' WHERE event_id = :ev AND item_id = :offered_item;

SELECT g.name, eg.status, p.display_name AS brought_by
FROM event_games eg
JOIN collection_items ci ON ci.item_id = eg.item_id
JOIN games g             ON g.game_id = ci.game_id
JOIN user_profiles p     ON p.user_id = ci.user_id
WHERE eg.event_id = :ev;

DELETE FROM event_games WHERE event_id = :ev AND item_id = :offered_item;

-- ---------------------------------------------------------------------
-- FR-16  Host removes a participant before the event / marks attendance after it
-- ---------------------------------------------------------------------
DELETE FROM event_registrations WHERE event_id = :ev AND user_id = :newcomer;

-- Attendance may only be set on confirmed registrations (CHECK constraint):
SAVEPOINT att;
\set ON_ERROR_STOP off
UPDATE event_registrations SET attendance = 'attended'
WHERE event_id = :ev AND status = 'waitlisted';     -- fails: event_registrations_attendance_confirmed
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT att;
ROLLBACK;

-- ---------------------------------------------------------------------
-- Q-06  Waitlist with positions (computed from registered_at, not stored)
-- ---------------------------------------------------------------------
SELECT r.event_id, p.display_name, r.status, r.registered_at,
       ROW_NUMBER() OVER (PARTITION BY r.event_id ORDER BY r.registered_at) AS waitlist_position
FROM event_registrations r
JOIN user_profiles p ON p.user_id = r.user_id
WHERE r.event_id = :ev AND r.status = 'waitlisted'
ORDER BY waitlist_position;

-- ---------------------------------------------------------------------
-- Q-07  Participant reliability list for the host (self-join on event_registrations):
--       for each confirmed participant, past events attended and no-shows elsewhere.
-- ---------------------------------------------------------------------
SELECT p.display_name,
       COUNT(h.event_id) FILTER (WHERE h.attendance = 'attended') AS attended_before,
       COUNT(h.event_id) FILTER (WHERE h.attendance = 'no_show')  AS no_shows_before,
       ROUND(100.0 * COUNT(h.event_id) FILTER (WHERE h.attendance = 'no_show')
             / NULLIF(COUNT(h.attendance), 0), 1)                  AS no_show_rate_pct
FROM event_registrations r
JOIN user_profiles p ON p.user_id = r.user_id
LEFT JOIN event_registrations h ON h.user_id = r.user_id AND h.event_id <> r.event_id
WHERE r.event_id = :ev AND r.status = 'confirmed'
GROUP BY r.user_id, p.display_name
ORDER BY no_shows_before DESC, attended_before DESC;
