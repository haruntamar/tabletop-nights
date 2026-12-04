"""Game catalog - Osman Nurullah Okutan (FR-05, FR-06, FR-08; complex query Q-03).

Tables: games, categories, game_categories (+ reads collection_items, game_reviews).
The SQL is in queries.py; the functions here read the request, call queries.py and render a template.
"""

import psycopg2
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..auth_helpers import admin_required
from ..plays import queries as play_queries
from . import queries

bp = Blueprint("catalog", __name__, url_prefix="/games")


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
        "limit": queries.PAGE_SIZE,
        "offset": (page - 1) * queries.PAGE_SIZE,
    }
    games = queries.search_games(params)          # Q-03
    total = games[0]["total_count"] if games else 0
    return render_template("catalog/list.html", games=games, categories=queries.all_categories(),
                           total=total, page=page, pages=max(1, -(-total // queries.PAGE_SIZE)),
                           args=request.args)


@bp.route("/<int:game_id>")
def game_detail(game_id):
    game = queries.get_game(game_id)
    if game is None:
        abort(404)
    # FR-19: play statistics of the game (Q-08, owned by the plays area); None if never played.
    stats = play_queries.game_stats(game_id)
    return render_template("catalog/detail.html", game=game, categories=queries.game_categories(game_id),
                           owners=queries.game_owners(game_id),          # FR-08
                           rating=queries.game_rating(game_id), stats=stats)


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


@bp.route("/new", methods=["GET", "POST"])
@admin_required
def create_game():
    categories = queries.all_categories()
    if request.method == "POST":
        values, category_ids = _game_form_values()
        try:
            game_id = queries.create_game(values, category_ids)
        except psycopg2.Error as e:
            flash(f"Could not save the game: {e.diag.message_primary}", "danger")
            return render_template("catalog/form.html", game=values, categories=categories,
                                   selected=category_ids)
        flash("Game added to the catalog.", "success")
        return redirect(url_for("catalog.game_detail", game_id=game_id))
    return render_template("catalog/form.html", game=None, categories=categories, selected=[])


@bp.route("/<int:game_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_game(game_id):
    game = queries.get_game(game_id)
    if game is None:
        abort(404)
    categories = queries.all_categories()
    if request.method == "POST":
        values, category_ids = _game_form_values()
        values["game_id"] = game_id
        try:
            queries.update_game(values, category_ids)
        except psycopg2.Error as e:
            flash(f"Could not save the game: {e.diag.message_primary}", "danger")
            return render_template("catalog/form.html", game=values, categories=categories,
                                   selected=category_ids)
        flash("Game updated.", "success")
        return redirect(url_for("catalog.game_detail", game_id=game_id))
    return render_template("catalog/form.html", game=game, categories=categories,
                           selected=queries.game_category_ids(game_id))


@bp.route("/<int:game_id>/delete", methods=["POST"])
@admin_required
def delete_game(game_id):
    try:
        queries.delete_game(game_id)
    except psycopg2.errors.ForeignKeyViolation:
        # ON DELETE RESTRICT: owned or played games cannot be deleted.
        flash("This game is in a collection or has recorded plays, so it cannot be deleted.", "danger")
        return redirect(url_for("catalog.game_detail", game_id=game_id))
    flash("Game deleted.", "success")
    return redirect(url_for("catalog.list_games"))
