-- =====================================================================
-- Muhammet Böler - venues, events
-- FR-09, FR-10, FR-11, FR-12 · complex queries Q-04, Q-05
--
-- Run:  docker exec -i tabletop_db psql -U tabletop -d tabletop < db/sql/muhammet_events.sql
-- Write operations run inside BEGIN ... ROLLBACK so the demo can be repeated.
-- =====================================================================
\set ON_ERROR_STOP on
\pset pager off

BEGIN;
SELECT user_id AS me FROM users WHERE username = 'demo' \gset

-- ---------------------------------------------------------------------
-- FR-09  Venues: create / read / update (creator only) / delete
-- ---------------------------------------------------------------------
INSERT INTO venues (created_by, name, venue_type, city, district, address, capacity)
VALUES (:me, 'Demo Oyun Kafe', 'cafe', 'İstanbul', 'Kadıköy', 'Moda Cad. No: 12', 12)
RETURNING venue_id \gset new_

SELECT venue_id, name, venue_type, district, capacity FROM venues WHERE venue_id = :new_venue_id;

UPDATE venues SET capacity = 16, address = 'Moda Cad. No: 14'
WHERE venue_id = :new_venue_id AND created_by = :me;

-- ---------------------------------------------------------------------
-- FR-10  Create an event: event row + the host's confirmed registration, one transaction
-- ---------------------------------------------------------------------
INSERT INTO events (host_id, venue_id, title, description, start_time, end_time,
                    max_players, experience_level)
VALUES (:me, :new_venue_id, 'Demo Strateji Gecesi', 'Catan ve Azul oynayacağız.',
        now() + interval '7 days', now() + interval '7 days 4 hours', 6, 'any')
RETURNING event_id \gset new_

INSERT INTO event_registrations (event_id, user_id, status) VALUES (:new_event_id, :me, 'confirmed');

-- Trigger check_event_capacity(): max_players may not exceed the venue capacity (16)
SAVEPOINT cap;
\set ON_ERROR_STOP off
UPDATE events SET max_players = 20 WHERE event_id = :new_event_id;   -- fails: trigger
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT cap;

-- Trigger check_venue_capacity(): venue capacity may not drop below a scheduled event's max_players (6)
SAVEPOINT venue_cap;
\set ON_ERROR_STOP off
UPDATE venues SET capacity = 4 WHERE venue_id = :new_venue_id;       -- fails: reverse trigger
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT venue_cap;

-- CHECK (end_time > start_time)
SAVEPOINT times;
\set ON_ERROR_STOP off
UPDATE events SET end_time = start_time - interval '1 hour' WHERE event_id = :new_event_id;  -- fails
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT times;

-- ---------------------------------------------------------------------
-- FR-11  Edit (only the host, only before it starts), cancel, delete (admin)
-- ---------------------------------------------------------------------
UPDATE events SET title = 'Demo Strateji Gecesi (güncellendi)', max_players = 8, updated_at = now()
WHERE event_id = :new_event_id AND host_id = :me AND start_time > now() AND status = 'scheduled';

UPDATE events SET status = 'cancelled', updated_at = now()
WHERE event_id = :new_event_id AND host_id = :me AND start_time > now() AND status = 'scheduled';

-- ON DELETE RESTRICT: a venue used by an event cannot be deleted
SAVEPOINT venue_restrict;
\set ON_ERROR_STOP off
DELETE FROM venues WHERE venue_id = :new_venue_id;   -- fails: events still reference it
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT venue_restrict;

DELETE FROM events WHERE event_id = :new_event_id;   -- admin delete; registrations cascade
DELETE FROM venues WHERE venue_id = :new_venue_id;   -- now allowed
ROLLBACK;

-- ---------------------------------------------------------------------
-- Q-04  Upcoming events with free seats and filters
--   available_seats = max_players - confirmed registrations (computed, not stored).
--   Filters (NULL = off): district, experience level, a game that is planned at the event.
-- ---------------------------------------------------------------------
WITH params AS (
    SELECT NULL::text AS district, NULL::text AS level,
           (SELECT game_id FROM games WHERE name = 'Catan') AS game_id,
           'scheduled'::text AS status,
           TRUE AS only_free
)
SELECT e.event_id, e.title, to_char(e.start_time, 'DD.MM.YYYY HH24:MI') AS starts,
       v.name AS venue, v.district, e.experience_level, e.status,
       e.max_players,
       e.max_players - COALESCE(c.confirmed, 0) AS available_seats
FROM events e
CROSS JOIN params prm
JOIN venues v ON v.venue_id = e.venue_id
LEFT JOIN (SELECT event_id, COUNT(*) AS confirmed
           FROM event_registrations WHERE status = 'confirmed'
           GROUP BY event_id) c ON c.event_id = e.event_id
WHERE e.start_time > now()
  AND (prm.status IS NULL OR e.status = prm.status)
  AND (prm.district IS NULL OR v.district = prm.district)
  AND (prm.level IS NULL OR e.experience_level IN ('any', prm.level))
  AND (prm.game_id IS NULL OR EXISTS (
         SELECT 1 FROM event_games eg
         JOIN collection_items ci ON ci.item_id = eg.item_id
         WHERE eg.event_id = e.event_id AND eg.status <> 'rejected' AND ci.game_id = prm.game_id))
  AND (NOT prm.only_free OR e.max_players - COALESCE(c.confirmed, 0) > 0)
ORDER BY e.start_time;

-- ---------------------------------------------------------------------
-- Q-05  Venue popularity: events held and average fill rate in the last 90 days
-- ---------------------------------------------------------------------
SELECT v.venue_id, v.name, v.venue_type, v.district,
       COUNT(e.event_id)                                       AS events_held,
       ROUND(AVG(COALESCE(c.confirmed, 0)::numeric / e.max_players) * 100, 1) AS avg_fill_rate_pct
FROM venues v
JOIN events e ON e.venue_id = v.venue_id
LEFT JOIN (SELECT event_id, COUNT(*) AS confirmed
           FROM event_registrations WHERE status = 'confirmed'
           GROUP BY event_id) c ON c.event_id = e.event_id
WHERE e.status = 'scheduled'
  AND e.start_time BETWEEN now() - interval '90 days' AND now()
GROUP BY v.venue_id
HAVING COUNT(e.event_id) >= 1
ORDER BY avg_fill_rate_pct DESC, events_held DESC
LIMIT 15;
