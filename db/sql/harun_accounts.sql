-- =====================================================================
-- Harun Yahya Tamar - users, user_profiles
-- FR-01, FR-02, FR-03, FR-04 · complex queries Q-01, Q-02
--
-- Run:  docker exec -i tabletop_db psql -U tabletop -d tabletop < db/sql/harun_accounts.sql
-- Write operations run inside BEGIN ... ROLLBACK so the demo can be repeated.
-- In Flask the same statements end with COMMIT and the password hash is made with
-- werkzeug.security.generate_password_hash (the value below is only a placeholder).
-- =====================================================================
\set ON_ERROR_STOP on
\pset pager off

-- ---------------------------------------------------------------------
-- FR-01  Register: users + user_profiles in ONE transaction (1:1 relationship)
-- ---------------------------------------------------------------------
BEGIN;
INSERT INTO users (username, email, password_hash)
VALUES ('yeni_oyuncu', lower('Yeni.Oyuncu@Example.com'), 'scrypt:32768:8:1$placeholder$hash')
RETURNING user_id \gset new_

INSERT INTO user_profiles (user_id, display_name, district, experience_level)
VALUES (:new_user_id, 'Yeni Oyuncu', 'Kadıköy', 'beginner');

-- UNIQUE username / e-mail: registering the same username again fails
SAVEPOINT dup;
\set ON_ERROR_STOP off
INSERT INTO users (username, email, password_hash) VALUES ('yeni_oyuncu', 'other@example.com', 'x');
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT dup;

-- ---------------------------------------------------------------------
-- FR-02  Log in: read the account, reject suspended ones, update last_login_at
-- ---------------------------------------------------------------------
SELECT user_id, username, password_hash, role, is_active
FROM users
WHERE username = 'yeni_oyuncu' OR email = lower('yeni_oyuncu');

UPDATE users SET last_login_at = now() WHERE user_id = :new_user_id AND is_active;

-- ---------------------------------------------------------------------
-- FR-03  View / edit profile, change password
-- ---------------------------------------------------------------------
SELECT u.username, u.email, p.display_name, p.city, p.district, p.experience_level, p.bio
FROM users u JOIN user_profiles p ON p.user_id = u.user_id
WHERE u.user_id = :new_user_id;

UPDATE user_profiles
SET district = 'Beşiktaş', experience_level = 'intermediate',
    bio = 'Strateji oyunlarını seviyorum.', updated_at = now()
WHERE user_id = :new_user_id;

UPDATE users SET password_hash = 'scrypt:32768:8:1$newsalt$newhash' WHERE user_id = :new_user_id;

-- ---------------------------------------------------------------------
-- FR-04  Admin: suspend / re-activate a user, change role
-- ---------------------------------------------------------------------
UPDATE users SET is_active = FALSE WHERE user_id = :new_user_id;
UPDATE users SET is_active = TRUE, role = 'admin' WHERE user_id = :new_user_id;

-- ---------------------------------------------------------------------
-- FR-03  Delete own account: cancel the user's upcoming events, then delete.
-- Profile, collection and reviews cascade; events, venues, registrations,
-- play sessions and play results keep their rows (FK set to anonymous user_id = 0).
-- ---------------------------------------------------------------------
UPDATE events SET status = 'cancelled', updated_at = now()
WHERE host_id = :new_user_id AND start_time > now();
DELETE FROM users WHERE user_id = :new_user_id;

SELECT count(*) AS profile_left FROM user_profiles WHERE user_id = :new_user_id;   -- 0 (cascade)
ROLLBACK;

-- ---------------------------------------------------------------------
-- Q-01  Admin user overview: events hosted, attended, no-shows and no-show rate
--   LEFT JOIN to pre-aggregated subqueries so users without activity appear with 0.
-- ---------------------------------------------------------------------
SELECT u.user_id, u.username, p.display_name, u.role, u.is_active,
       COALESCE(h.hosted, 0)    AS events_hosted,
       COALESCE(a.attended, 0)  AS events_attended,
       COALESCE(a.no_shows, 0)  AS no_shows,
       ROUND(100.0 * a.no_shows / NULLIF(a.attended + a.no_shows, 0), 1) AS no_show_rate_pct
FROM users u
JOIN user_profiles p ON p.user_id = u.user_id
LEFT JOIN (SELECT host_id AS user_id, COUNT(*) AS hosted
           FROM events WHERE status = 'scheduled' GROUP BY host_id) h ON h.user_id = u.user_id
LEFT JOIN (SELECT user_id,
                  COUNT(*) FILTER (WHERE attendance = 'attended') AS attended,
                  COUNT(*) FILTER (WHERE attendance = 'no_show')  AS no_shows
           FROM event_registrations GROUP BY user_id) a ON a.user_id = u.user_id
WHERE u.user_id > 0
ORDER BY no_show_rate_pct DESC NULLS LAST, u.username
LIMIT 15 OFFSET 0;

-- ---------------------------------------------------------------------
-- Q-02  Monthly activity report: new users, events created, plays recorded,
--       average confirmed participants per event (CTEs + FULL OUTER JOIN)
-- ---------------------------------------------------------------------
WITH m_users AS (
    SELECT date_trunc('month', created_at) AS month, COUNT(*) AS new_users
    FROM users WHERE user_id > 0 GROUP BY 1
), m_events AS (
    SELECT date_trunc('month', created_at) AS month, COUNT(*) AS events_created
    FROM events WHERE status = 'scheduled' GROUP BY 1
), m_plays AS (
    SELECT date_trunc('month', started_at) AS month, COUNT(*) AS plays_recorded
    FROM play_sessions GROUP BY 1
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
ORDER BY month;
