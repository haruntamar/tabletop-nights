"""Data access for the game catalog - Osman Nurullah Okutan (FR-05, FR-06, FR-08; Q-03).

Tables written: games, game_categories. Tables read: categories, collection_items, game_reviews,
users, user_profiles.

All SQL of the catalog blueprint is in this file (NFR-09). The route functions in __init__.py call
these functions and never contain SQL. Every value is passed as a parameter.
"""

import psycopg2

from ..db import execute, get_db, query_all, query_one

PAGE_SIZE = 20

# Q-03: catalog search with filters and popularity.
# Every filter is optional: a NULL parameter switches its condition off.
CATALOG_SEARCH_SQL = """
SELECT g.game_id, g.name, g.publication_year,
       g.min_players, g.max_players, g.min_playtime, g.max_playtime, g.min_age,
       COALESCE(o.owner_count, 0)  AS owner_count,
       r.avg_rating,
       COALESCE(r.review_count, 0) AS review_count,
       COUNT(*) OVER ()            AS total_count
FROM games g
LEFT JOIN (SELECT ci.game_id, COUNT(*) AS owner_count      -- active owners only, as in the owners list
           FROM collection_items ci
           JOIN users u ON u.user_id = ci.user_id
           WHERE u.is_active
           GROUP BY ci.game_id) o ON o.game_id = g.game_id
LEFT JOIN (SELECT game_id, ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS review_count
           FROM game_reviews
           GROUP BY game_id) r ON r.game_id = g.game_id
WHERE (%(q)s::text IS NULL OR g.name ILIKE '%%' || %(q)s::text || '%%')
  AND (%(players)s::int IS NULL OR %(players)s::int BETWEEN g.min_players AND g.max_players)
  AND (%(max_time)s::int IS NULL OR g.max_playtime <= %(max_time)s::int)
  AND (%(age)s::int IS NULL OR g.min_age <= %(age)s::int)
  AND (%(category)s::int IS NULL OR EXISTS (
         SELECT 1 FROM game_categories gc
         WHERE gc.game_id = g.game_id AND gc.category_id = %(category)s::int))
ORDER BY owner_count DESC, g.name
LIMIT %(limit)s OFFSET %(offset)s
"""

CATEGORIES_SQL = "SELECT category_id, name FROM categories ORDER BY name"

GAME_SQL = "SELECT * FROM games WHERE game_id = %s"

GAME_CATEGORIES_SQL = """
SELECT c.category_id, c.name
FROM game_categories gc JOIN categories c ON c.category_id = gc.category_id
WHERE gc.game_id = %s ORDER BY c.name
"""

GAME_CATEGORY_IDS_SQL = "SELECT category_id FROM game_categories WHERE game_id = %s"

# FR-08: who owns this game, with their district.
GAME_OWNERS_SQL = """
SELECT u.user_id, u.username, p.display_name, p.district, ci.condition, ci.added_at
FROM collection_items ci
JOIN users u         ON u.user_id = ci.user_id
JOIN user_profiles p ON p.user_id = ci.user_id
WHERE ci.game_id = %s AND u.is_active
ORDER BY p.district, p.display_name
"""

GAME_RATING_SQL = "SELECT ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS n FROM game_reviews WHERE game_id = %s"

# FR-06: catalog management (admin).
INSERT_GAME_SQL = """
INSERT INTO games (name, publication_year, min_players, max_players,
                   min_playtime, max_playtime, min_age, description)
VALUES (%(name)s, %(publication_year)s, %(min_players)s, %(max_players)s,
        %(min_playtime)s, %(max_playtime)s, %(min_age)s, %(description)s)
RETURNING game_id
"""

UPDATE_GAME_SQL = """
UPDATE games SET name = %(name)s, publication_year = %(publication_year)s,
       min_players = %(min_players)s, max_players = %(max_players)s,
       min_playtime = %(min_playtime)s, max_playtime = %(max_playtime)s,
       min_age = %(min_age)s, description = %(description)s
WHERE game_id = %(game_id)s
"""

DELETE_GAME_CATEGORIES_SQL = "DELETE FROM game_categories WHERE game_id = %s"

INSERT_GAME_CATEGORY_SQL = "INSERT INTO game_categories (game_id, category_id) VALUES (%s, %s)"

# ON DELETE RESTRICT: a game that is owned or was played cannot be deleted.
DELETE_GAME_SQL = "DELETE FROM games WHERE game_id = %s"


# FR-06: category management (admin). name is UNIQUE; deleting a category removes only its
# game_categories rows (ON DELETE CASCADE), the games stay.
CATEGORY_LIST_SQL = """
SELECT c.category_id, c.name, c.description, COUNT(gc.game_id) AS game_count
FROM categories c
LEFT JOIN game_categories gc ON gc.category_id = c.category_id
GROUP BY c.category_id
ORDER BY c.name
"""

CATEGORY_SQL = "SELECT category_id, name, description FROM categories WHERE category_id = %s"

INSERT_CATEGORY_SQL = "INSERT INTO categories (name, description) VALUES (%s, %s) RETURNING category_id"

UPDATE_CATEGORY_SQL = "UPDATE categories SET name = %s, description = %s WHERE category_id = %s"

DELETE_CATEGORY_SQL = "DELETE FROM categories WHERE category_id = %s"


def search_games(params):
    """Q-03, one page. params: q, players, max_time, age, category, limit, offset (None = filter off)."""
    return query_all(CATALOG_SEARCH_SQL, params)


def all_categories():
    return query_all(CATEGORIES_SQL)


def get_game(game_id):
    return query_one(GAME_SQL, (game_id,))


def game_categories(game_id):
    return query_all(GAME_CATEGORIES_SQL, (game_id,))


def game_category_ids(game_id):
    return [r["category_id"] for r in query_all(GAME_CATEGORY_IDS_SQL, (game_id,))]


def game_owners(game_id):
    return query_all(GAME_OWNERS_SQL, (game_id,))


def game_rating(game_id):
    return query_one(GAME_RATING_SQL, (game_id,))


def _save_categories(cur, game_id, category_ids):
    # Replace the category assignment in the same transaction as the game row.
    cur.execute(DELETE_GAME_CATEGORIES_SQL, (game_id,))
    for cid in category_ids:
        cur.execute(INSERT_GAME_CATEGORY_SQL, (game_id, cid))


def create_game(values, category_ids):
    """FR-06 create. One transaction: the game row, then its category links. Returns the new game_id."""
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(INSERT_GAME_SQL, values)
            game_id = cur.fetchone()[0]
            _save_categories(cur, game_id, category_ids)
        db.commit()
        return game_id
    except psycopg2.Error:
        db.rollback()
        raise


def update_game(values, category_ids):
    """FR-06 edit. One transaction: update the game row and replace its category links."""
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(UPDATE_GAME_SQL, values)
            _save_categories(cur, values["game_id"], category_ids)
        db.commit()
    except psycopg2.Error:
        db.rollback()
        raise


def delete_game(game_id):
    """FR-06 delete. Raises psycopg2.errors.ForeignKeyViolation if the game is owned or was played."""
    return execute(DELETE_GAME_SQL, (game_id,))


def category_list():
    """Every category with the number of games in it."""
    return query_all(CATEGORY_LIST_SQL)


def get_category(category_id):
    return query_one(CATEGORY_SQL, (category_id,))


def create_category(name, description):
    """Raises psycopg2.errors.UniqueViolation if the name exists."""
    return execute(INSERT_CATEGORY_SQL, (name, description), returning=True)["category_id"]


def update_category(category_id, name, description):
    """Raises psycopg2.errors.UniqueViolation if another category has the name. Returns rows changed."""
    return execute(UPDATE_CATEGORY_SQL, (name, description, category_id))


def delete_category(category_id):
    """Its game_categories rows go with it (CASCADE); the games stay. Returns rows deleted."""
    return execute(DELETE_CATEGORY_SQL, (category_id,))
