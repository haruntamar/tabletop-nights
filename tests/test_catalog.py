"""Catalog and collection - Osman Nurullah Okutan (FR-05 - FR-08, NFR-04; issues #16, #18 - #21).

Needs the database created by `python db/seed.py`. Every test that writes cleans up after itself.
"""

import pytest

from app import create_app
from app.catalog import queries
from app.db import execute, query_one


@pytest.fixture
def app():
    application = create_app()
    application.config["CSRF_ENABLED"] = False
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username):
    with client.application.app_context():
        user_id = query_one("SELECT user_id FROM users WHERE username = %s", (username,))["user_id"]
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
    return user_id


GAME = {"name": "Test Game Osman", "publication_year": "", "min_players": "2", "max_players": "4",
        "min_playtime": "30", "max_playtime": "60", "min_age": "8", "description": ""}


def cleanup_games(app):
    with app.app_context():
        execute("DELETE FROM games WHERE name LIKE 'Test Game Osman%%'")


# --- #19: Q-03 counts active owners only --------------------------------------------------------
def test_owner_count_ignores_suspended_users(app):
    with app.app_context():
        game = query_one(
            """SELECT ci.game_id FROM collection_items ci JOIN users u ON u.user_id = ci.user_id
               WHERE NOT u.is_active LIMIT 1""")
        assert game, "the seed has suspended users with collections"
        active = query_one(
            """SELECT COUNT(*) AS n FROM collection_items ci JOIN users u ON u.user_id = ci.user_id
               WHERE ci.game_id = %s AND u.is_active""", (game["game_id"],))["n"]
        name = query_one("SELECT name FROM games WHERE game_id = %s", (game["game_id"],))["name"]
        rows = queries.search_games({"q": name, "players": None, "max_time": None, "age": None,
                                     "category": None, "limit": 50, "offset": 0})
        row = next(r for r in rows if r["game_id"] == game["game_id"])
        assert row["owner_count"] == active == len(queries.game_owners(game["game_id"]))


def test_search_matches_the_middle_of_a_name(client):
    page = client.get("/games/?q=icket")                   # ILIKE '%icket%' (trigram index)
    assert b"Ticket to Ride" in page.data


# --- #18: guests do not see collections or owner lists ----------------------------------------
def test_guest_cannot_open_a_user_collection(client, app):
    with app.app_context():
        user_id = query_one("SELECT user_id FROM users WHERE username = 'demo'")["user_id"]
    assert client.get(f"/collection/user/{user_id}").status_code == 302


def test_owner_list_only_for_logged_in_users(client):
    guest = client.get("/games/1")
    assert b"to see who owns this game" in guest.data and b"<th>District</th>" not in guest.data
    login(client, "demo")
    member = client.get("/games/1")
    assert b"<th>District</th>" in member.data


# --- #16: category management -----------------------------------------------------------------
def test_category_add_duplicate_rename_delete(client, app):
    login(client, "admin")
    try:
        assert client.post("/games/categories", data={"name": "Test Cat Osman"}).status_code == 302
        dup = client.post("/games/categories", data={"name": "Test Cat Osman"})
        assert dup.status_code == 400 and b"A category with this name already exists." in dup.data
        with app.app_context():
            cid = query_one("SELECT category_id FROM categories WHERE name = 'Test Cat Osman'")["category_id"]
            execute("INSERT INTO game_categories (game_id, category_id) VALUES (1, %s)", (cid,))
        client.post(f"/games/categories/{cid}/edit", data={"name": "Test Cat Osman 2"})
        with app.app_context():
            assert query_one("SELECT name FROM categories WHERE category_id = %s", (cid,))["name"] == "Test Cat Osman 2"
        client.post(f"/games/categories/{cid}/delete")
        with app.app_context():
            assert query_one("SELECT 1 FROM categories WHERE category_id = %s", (cid,)) is None
            assert query_one("SELECT 1 FROM game_categories WHERE category_id = %s", (cid,)) is None
            assert query_one("SELECT 1 FROM games WHERE game_id = 1")          # the game stays
    finally:
        with app.app_context():
            execute("DELETE FROM categories WHERE name LIKE 'Test Cat Osman%%'")


def test_category_page_is_admin_only(client):
    login(client, "demo")
    assert client.get("/games/categories").status_code == 403


# --- #21 / #20: errors next to the field ------------------------------------------------------
def test_game_form_shows_errors_next_to_the_field(client, app):
    login(client, "admin")
    page = client.post("/games/new", data=dict(GAME, max_players="1", name=""))
    assert page.status_code == 400
    assert b"Name is required." in page.data
    assert b"Max players cannot be less than min players." in page.data
    assert page.data.count(b"is-invalid") >= 2


def test_duplicate_game_without_year_is_refused(client, app):
    login(client, "admin")
    try:
        assert client.post("/games/new", data=GAME).status_code == 302
        dup = client.post("/games/new", data=GAME)               # UNIQUE NULLS NOT DISTINCT
        assert dup.status_code == 400
        assert b"A game with this name and year is already in the catalog." in dup.data
    finally:
        cleanup_games(app)


def test_collection_add_twice_shows_field_error(client, app):
    user_id = login(client, "demo")
    with app.app_context():
        game_id = query_one("SELECT game_id FROM collection_items WHERE user_id = %s LIMIT 1",
                            (user_id,))["game_id"]
    page = client.post("/collection/add", data={"game_id": game_id, "condition": "good"})
    assert page.status_code == 400
    assert b"This game is already in your collection." in page.data


def test_collection_edit_rejects_unknown_condition(client, app):
    user_id = login(client, "demo")
    with app.app_context():
        item_id = query_one("SELECT item_id FROM collection_items WHERE user_id = %s LIMIT 1",
                            (user_id,))["item_id"]
    page = client.post(f"/collection/{item_id}/edit", data={"condition": "broken"})
    assert page.status_code == 400 and b"Choose new, good or worn." in page.data
