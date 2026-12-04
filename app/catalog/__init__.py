"""Game catalog - Osman Nurullah Okutan (FR-05, FR-06, FR-08; complex query Q-03).

Tables: games, categories, game_categories (+ reads collection_items, game_reviews).
"""

import psycopg2
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..auth_helpers import admin_required
from ..db import execute, get_db, query_all, query_one
from ..plays import queries as play_queries

bp = Blueprint("catalog", __name__, url_prefix="/games")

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
LEFT JOIN (SELECT game_id, COUNT(*) AS owner_count
           FROM collection_items
           GROUP BY game_id) o ON o.game_id = g.game_id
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


def _int_arg(name):
    value = request.args.get(name, "").strip()
    return int(value) if value.isdigit() else None


@bp.route("/")
def list_games():
    page = max(_int_arg("page") or 1, 1)
    params = {
        "q": request.args.get("q", "").strip() or None,
        "players": _int_arg("players"),
        "max_time": _int_arg("max_time"),
        "age": _int_arg("age"),
        "category": _int_arg("category"),
        "limit": PAGE_SIZE,
        "offset": (page - 1) * PAGE_SIZE,
    }
    games = query_all(CATALOG_SEARCH_SQL, params)
    total = games[0]["total_count"] if games else 0
    categories = query_all("SELECT category_id, name FROM categories ORDER BY name")
    return render_template("catalog/list.html", games=games, categories=categories, total=total,
                           page=page, pages=max(1, -(-total // PAGE_SIZE)), args=request.args)


@bp.route("/<int:game_id>")
def game_detail(game_id):
    game = query_one("SELECT * FROM games WHERE game_id = %s", (game_id,))
    if game is None:
        abort(404)
    categories = query_all(
        """SELECT c.category_id, c.name
           FROM game_categories gc JOIN categories c ON c.category_id = gc.category_id
           WHERE gc.game_id = %s ORDER BY c.name""", (game_id,))
    # FR-08: who owns this game, with their district.
    owners = query_all(
        """SELECT u.user_id, u.username, p.display_name, p.district, ci.condition, ci.added_at
           FROM collection_items ci
           JOIN users u         ON u.user_id = ci.user_id
           JOIN user_profiles p ON p.user_id = ci.user_id
           WHERE ci.game_id = %s AND u.is_active
           ORDER BY p.district, p.display_name""", (game_id,))
    rating = query_one(
        "SELECT ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS n FROM game_reviews WHERE game_id = %s",
        (game_id,))
    # FR-19: play statistics of the game (Q-08, owned by the plays area); None if never played.
    stats = play_queries.game_stats(game_id)
    return render_template("catalog/detail.html", game=game, categories=categories,
                           owners=owners, rating=rating, stats=stats)


# ---------------------------------------------------------------------------
# FR-06: catalog management (admin)
# ---------------------------------------------------------------------------
def _game_form_values():
    f = request.form
    return {
        "name": f["name"].strip(),
        "publication_year": int(f["publication_year"]) if f.get("publication_year") else None,
        "min_players": int(f["min_players"]),
        "max_players": int(f["max_players"]),
        "min_playtime": int(f["min_playtime"]),
        "max_playtime": int(f["max_playtime"]),
        "min_age": int(f.get("min_age") or 0),
        "description": f.get("description", "").strip() or None,
    }, [int(c) for c in f.getlist("categories")]


def _save_categories(cur, game_id, category_ids):
    # Replace the category assignment in the same transaction as the game row.
    cur.execute("DELETE FROM game_categories WHERE game_id = %s", (game_id,))
    for cid in category_ids:
        cur.execute("INSERT INTO game_categories (game_id, category_id) VALUES (%s, %s)", (game_id, cid))


@bp.route("/new", methods=["GET", "POST"])
@admin_required
def create_game():
    categories = query_all("SELECT category_id, name FROM categories ORDER BY name")
    if request.method == "POST":
        values, category_ids = _game_form_values()
        db = get_db()
        try:
            with db.cursor() as cur:
                cur.execute(
                    """INSERT INTO games (name, publication_year, min_players, max_players,
                                          min_playtime, max_playtime, min_age, description)
                       VALUES (%(name)s, %(publication_year)s, %(min_players)s, %(max_players)s,
                               %(min_playtime)s, %(max_playtime)s, %(min_age)s, %(description)s)
                       RETURNING game_id""", values)
                game_id = cur.fetchone()[0]
                _save_categories(cur, game_id, category_ids)
            db.commit()
        except psycopg2.Error as e:
            db.rollback()
            flash(f"Could not save the game: {e.diag.message_primary}", "danger")
            return render_template("catalog/form.html", game=values, categories=categories,
                                   selected=category_ids)
        flash("Game added to the catalog.", "success")
        return redirect(url_for("catalog.game_detail", game_id=game_id))
    return render_template("catalog/form.html", game=None, categories=categories, selected=[])


@bp.route("/<int:game_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_game(game_id):
    game = query_one("SELECT * FROM games WHERE game_id = %s", (game_id,))
    if game is None:
        abort(404)
    categories = query_all("SELECT category_id, name FROM categories ORDER BY name")
    if request.method == "POST":
        values, category_ids = _game_form_values()
        values["game_id"] = game_id
        db = get_db()
        try:
            with db.cursor() as cur:
                cur.execute(
                    """UPDATE games SET name = %(name)s, publication_year = %(publication_year)s,
                              min_players = %(min_players)s, max_players = %(max_players)s,
                              min_playtime = %(min_playtime)s, max_playtime = %(max_playtime)s,
                              min_age = %(min_age)s, description = %(description)s
                       WHERE game_id = %(game_id)s""", values)
                _save_categories(cur, game_id, category_ids)
            db.commit()
        except psycopg2.Error as e:
            db.rollback()
            flash(f"Could not save the game: {e.diag.message_primary}", "danger")
            return render_template("catalog/form.html", game=values, categories=categories,
                                   selected=category_ids)
        flash("Game updated.", "success")
        return redirect(url_for("catalog.game_detail", game_id=game_id))
    selected = [r["category_id"] for r in query_all(
        "SELECT category_id FROM game_categories WHERE game_id = %s", (game_id,))]
    return render_template("catalog/form.html", game=game, categories=categories, selected=selected)


@bp.route("/<int:game_id>/delete", methods=["POST"])
@admin_required
def delete_game(game_id):
    try:
        execute("DELETE FROM games WHERE game_id = %s", (game_id,))
    except psycopg2.errors.ForeignKeyViolation:
        # ON DELETE RESTRICT: owned or played games cannot be deleted.
        flash("This game is in a collection or has recorded plays, so it cannot be deleted.", "danger")
        return redirect(url_for("catalog.game_detail", game_id=game_id))
    flash("Game deleted.", "success")
    return redirect(url_for("catalog.list_games"))
