"""Data access for personal collections - Osman Nurullah Okutan (FR-07, FR-08).

Table written: collection_items. Ownership is always part of the WHERE clause
(... WHERE item_id = %s AND user_id = <current user>).

All SQL of the collection blueprint is in this file (NFR-09); the routes in __init__.py contain none.
"""

from ..db import execute, query_all, query_one

CONDITIONS = ["new", "good", "worn"]

COLLECTION_SQL = """
SELECT ci.item_id, ci.condition, ci.note, ci.added_at,
       g.game_id, g.name, g.min_players, g.max_players, g.max_playtime
FROM collection_items ci
JOIN games g ON g.game_id = ci.game_id
WHERE ci.user_id = %s
ORDER BY g.name
"""

GAMES_NOT_OWNED_SQL = """
SELECT game_id, name FROM games
WHERE game_id NOT IN (SELECT game_id FROM collection_items WHERE user_id = %s)
ORDER BY name
"""

OWNER_SQL = """
SELECT u.user_id, u.username, p.display_name, p.district
FROM users u JOIN user_profiles p ON p.user_id = u.user_id
WHERE u.user_id = %s AND u.is_active
"""

# UNIQUE (user_id, game_id): the same game cannot be listed twice.
INSERT_ITEM_SQL = """
INSERT INTO collection_items (user_id, game_id, condition, note)
VALUES (%s, %s, %s, %s)
"""

MY_ITEM_SQL = """
SELECT ci.*, g.name FROM collection_items ci JOIN games g ON g.game_id = ci.game_id
WHERE ci.item_id = %s AND ci.user_id = %s
"""

UPDATE_ITEM_SQL = """
UPDATE collection_items SET condition = %s, note = %s
WHERE item_id = %s AND user_id = %s
"""

DELETE_ITEM_SQL = "DELETE FROM collection_items WHERE item_id = %s AND user_id = %s"


def collection_of(user_id):
    return query_all(COLLECTION_SQL, (user_id,))


def games_not_owned(user_id):
    return query_all(GAMES_NOT_OWNED_SQL, (user_id,))


def get_owner(user_id):
    """The active user whose collection is shown, or None."""
    return query_one(OWNER_SQL, (user_id,))


def add_item(user_id, game_id, condition, note):
    """FR-07 create. Raises psycopg2.errors.UniqueViolation if the user already lists the game."""
    return execute(INSERT_ITEM_SQL, (user_id, game_id, condition, note))


def get_my_item(item_id, user_id):
    return query_one(MY_ITEM_SQL, (item_id, user_id))


def update_item(item_id, user_id, condition, note):
    return execute(UPDATE_ITEM_SQL, (condition, note, item_id, user_id))


def delete_item(item_id, user_id):
    """FR-07 delete. Returns the number of deleted rows (0 if the item is not the user's)."""
    return execute(DELETE_ITEM_SQL, (item_id, user_id))
