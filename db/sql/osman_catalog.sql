-- =====================================================================
-- Osman Nurullah Okutan - games, categories, game_categories, collection_items
-- FR-05, FR-06, FR-07, FR-08 · complex query Q-03
--
-- Run:  docker exec -i tabletop_db psql -U tabletop -d tabletop < db/sql/osman_catalog.sql
-- Write operations run inside BEGIN ... ROLLBACK so the demo can be repeated
-- without changing the data. In the Flask app the same statements end with COMMIT
-- (app/catalog/__init__.py, app/collection/__init__.py).
-- =====================================================================
\set ON_ERROR_STOP on
\pset pager off

-- ---------------------------------------------------------------------
-- FR-06  Catalog management (admin): CREATE / UPDATE / DELETE a game
-- ---------------------------------------------------------------------
BEGIN;

-- C: insert a game and assign its categories in the same transaction
INSERT INTO games (name, publication_year, min_players, max_players,
                   min_playtime, max_playtime, min_age, description)
VALUES ('Mysterious Island Demo', 2024, 2, 4, 45, 60, 10, 'Inserted by the CRUD demo.')
RETURNING game_id \gset new_

INSERT INTO game_categories (game_id, category_id)
SELECT :new_game_id, category_id FROM categories WHERE name IN ('Cooperative', 'Thematic');

-- R: read it back with its categories
SELECT g.game_id, g.name, g.min_players, g.max_players, string_agg(c.name, ', ') AS categories
FROM games g
JOIN game_categories gc ON gc.game_id = g.game_id
JOIN categories c       ON c.category_id = gc.category_id
WHERE g.game_id = :new_game_id
GROUP BY g.game_id;

-- U: update attributes; replace the category assignment (delete old rows, insert new ones)
UPDATE games SET max_players = 5, max_playtime = 75 WHERE game_id = :new_game_id;
DELETE FROM game_categories WHERE game_id = :new_game_id;
INSERT INTO game_categories (game_id, category_id)
SELECT :new_game_id, category_id FROM categories WHERE name = 'Family';

-- A CHECK constraint protects the player range (max_players >= min_players):
SAVEPOINT bad_update;
\set ON_ERROR_STOP off
UPDATE games SET max_players = 1 WHERE game_id = :new_game_id;   -- fails: games_players_range
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT bad_update;

-- D: a game nobody owns or played can be deleted (game_categories rows cascade)
DELETE FROM games WHERE game_id = :new_game_id;

-- ON DELETE RESTRICT: Catan is owned by users, so it cannot be deleted
SAVEPOINT restrict_demo;
\set ON_ERROR_STOP off
DELETE FROM games WHERE name = 'Catan';                           -- fails: foreign key violation
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT restrict_demo;

-- UNIQUE NULLS NOT DISTINCT (name, publication_year): the same name with no year twice is a duplicate
INSERT INTO games (name, min_players, max_players, min_playtime, max_playtime)
VALUES ('No Year Demo', 2, 4, 30, 45);
SAVEPOINT dup_game;
\set ON_ERROR_STOP off
INSERT INTO games (name, min_players, max_players, min_playtime, max_playtime)
VALUES ('No Year Demo', 2, 4, 30, 45);                            -- fails: games_name_year_uq
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT dup_game;

-- Categories: simple CRUD
INSERT INTO categories (name, description) VALUES ('Legacy', 'The game changes permanently between plays.')
RETURNING category_id \gset cat_
UPDATE categories SET description = 'Campaign games with permanent changes.' WHERE category_id = :cat_category_id;
DELETE FROM categories WHERE category_id = :cat_category_id;

ROLLBACK;

-- ---------------------------------------------------------------------
-- FR-07  Manage own collection (user "demo"). Ownership is in every WHERE clause.
-- ---------------------------------------------------------------------
BEGIN;
SELECT user_id AS me FROM users WHERE username = 'demo' \gset

-- C: add a game the user does not own yet
INSERT INTO collection_items (user_id, game_id, condition, note)
SELECT :me, game_id, 'new', 'Birthday present'
FROM games
WHERE game_id NOT IN (SELECT game_id FROM collection_items WHERE user_id = :me)
ORDER BY name LIMIT 1
RETURNING item_id, game_id \gset added_

-- UNIQUE (user_id, game_id): the same game cannot be listed twice
SAVEPOINT dup;
\set ON_ERROR_STOP off
INSERT INTO collection_items (user_id, game_id) VALUES (:me, :added_game_id);   -- fails: unique
\set ON_ERROR_STOP on
ROLLBACK TO SAVEPOINT dup;

-- R: my collection
SELECT ci.item_id, g.name, ci.condition, ci.note, ci.added_at
FROM collection_items ci JOIN games g ON g.game_id = ci.game_id
WHERE ci.user_id = :me
ORDER BY g.name;

-- U: change condition and note (only my own copy)
UPDATE collection_items SET condition = 'good', note = 'Played twice'
WHERE item_id = :added_item_id AND user_id = :me;

-- D: remove it again
DELETE FROM collection_items WHERE item_id = :added_item_id AND user_id = :me;
ROLLBACK;

-- ---------------------------------------------------------------------
-- FR-08  Owners of a game, with their district
-- ---------------------------------------------------------------------
SELECT p.display_name, u.username, p.district, ci.condition
FROM collection_items ci
JOIN users u         ON u.user_id = ci.user_id
JOIN user_profiles p ON p.user_id = ci.user_id
WHERE ci.game_id = (SELECT game_id FROM games WHERE name = 'Azul') AND u.is_active
ORDER BY p.district, p.display_name;

-- ---------------------------------------------------------------------
-- Q-03  Catalog search with filters and popularity
--   filters (all optional, NULL = no filter): name text, number of players,
--   maximum play time, player age, category. Owner count and average rating
--   come from aggregated subqueries; COUNT(*) OVER () gives the total for paging.
--   The same SQL is used by the /games page (app/catalog/__init__.py).
-- ---------------------------------------------------------------------
WITH params AS (
    SELECT NULL::text AS q, 4 AS players, 60 AS max_time, 12 AS age,
           (SELECT category_id FROM categories WHERE name = 'Family') AS category,
           20 AS page_size, 0 AS page_offset
)
SELECT g.game_id, g.name,
       g.min_players || '-' || g.max_players     AS players,
       g.max_playtime                            AS max_minutes,
       COALESCE(o.owner_count, 0)                AS owners,
       r.avg_rating,
       COALESCE(r.review_count, 0)               AS reviews,
       COUNT(*) OVER ()                          AS total_matches
FROM games g
CROSS JOIN params prm
LEFT JOIN (SELECT ci.game_id, COUNT(*) AS owner_count      -- active owners only (suspended users hidden)
           FROM collection_items ci JOIN users u ON u.user_id = ci.user_id
           WHERE u.is_active GROUP BY ci.game_id) o ON o.game_id = g.game_id
LEFT JOIN (SELECT game_id, ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS review_count
           FROM game_reviews GROUP BY game_id) r ON r.game_id = g.game_id
WHERE (prm.q IS NULL OR g.name ILIKE '%' || prm.q || '%')
  AND (prm.players IS NULL OR prm.players BETWEEN g.min_players AND g.max_players)
  AND (prm.max_time IS NULL OR g.max_playtime <= prm.max_time)
  AND (prm.age IS NULL OR g.min_age <= prm.age)
  AND (prm.category IS NULL OR EXISTS (
         SELECT 1 FROM game_categories gc
         WHERE gc.game_id = g.game_id AND gc.category_id = prm.category))
ORDER BY owners DESC, g.name
LIMIT (SELECT page_size FROM params) OFFSET (SELECT page_offset FROM params);

-- ---------------------------------------------------------------------
-- NFR-03  Index for the name filter of Q-03
--   name ILIKE '%text%' cannot use a B-tree index (a B-tree only serves 'text%').
--   idx_games_name_trgm is a GIN index on trigrams (pg_trgm), so a match in the middle of a
--   name is found through the index. With ~500 rows the planner may still prefer a sequential
--   scan because it is cheap; switching it off shows that the index can serve the condition.
-- ---------------------------------------------------------------------
SET enable_seqscan = off;
EXPLAIN SELECT game_id, name FROM games WHERE name ILIKE '%icket%';
RESET enable_seqscan;
