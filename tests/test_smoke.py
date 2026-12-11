"""Smoke tests: the app starts, talks to the seeded database and the main pages answer.

Needs the database created by `python db/seed.py`. Every test that writes cleans up after itself.
"""

import pytest

from app import create_app
from app.db import query_one

TABLES = ["users", "user_profiles", "games", "categories", "game_categories", "collection_items",
          "venues", "events", "event_registrations", "event_games", "play_sessions",
          "play_results", "game_reviews"]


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


def test_every_table_has_data(app):
    with app.app_context():
        for table in TABLES:
            assert query_one(f"SELECT COUNT(*) AS n FROM {table}")["n"] > 0, table


def test_home_page_shows_table_counts(client):
    page = client.get("/")
    assert page.status_code == 200
    assert b"event_registrations" in page.data


def test_catalog_search_filters(client):
    page = client.get("/games/?players=4&max_time=60")
    assert page.status_code == 200
    assert b"Carcassonne" in page.data          # 2-5 players, 45 minutes
    assert b"Twilight Imperium" not in page.data  # 240+ minutes


def test_collection_add_edit_delete(client, app):
    user_id = login(client, "demo")
    with app.app_context():
        game_id = query_one(
            """SELECT game_id FROM games
               WHERE game_id NOT IN (SELECT game_id FROM collection_items WHERE user_id = %s)
               LIMIT 1""", (user_id,))["game_id"]

    client.post("/collection/add", data={"game_id": game_id, "condition": "new", "note": "smoke"})
    with app.app_context():
        item = query_one("SELECT item_id, condition FROM collection_items WHERE user_id = %s AND game_id = %s",
                         (user_id, game_id))
    assert item["condition"] == "new"

    client.post(f"/collection/{item['item_id']}/edit", data={"condition": "worn", "note": ""})
    with app.app_context():
        assert query_one("SELECT condition FROM collection_items WHERE item_id = %s",
                         (item["item_id"],))["condition"] == "worn"

    client.post(f"/collection/{item['item_id']}/delete")
    with app.app_context():
        assert query_one("SELECT COUNT(*) AS n FROM collection_items WHERE item_id = %s",
                         (item["item_id"],))["n"] == 0


def test_only_admins_manage_the_catalog(client):
    login(client, "demo")
    assert client.get("/games/new").status_code == 403
    login(client, "admin")
    assert client.get("/games/new").status_code == 200
