"""Game catalog - Osman Nurullah Okutan (FR-05, FR-06, FR-08; complex query Q-03).

Tables: games, categories, game_categories (+ reads collection_items, game_reviews).
The SQL is in queries.py; the functions here read the request, call queries.py and render a template.
"""

import psycopg2
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..auth_helpers import admin_required
from ..plays import queries as play_queries
from . import forms, queries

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
def _game_form_page(game, categories, selected, errors):
    return render_template("catalog/form.html", game=game, categories=categories,
                           selected=selected, errors=errors)


@bp.route("/new", methods=["GET", "POST"])
@admin_required
def create_game():
    categories = queries.all_categories()
    if request.method == "POST":
        values, category_ids, errors = forms.game_form(request.form)      # NFR-04: errors per field
        if not errors:
            try:
                game_id = queries.create_game(values, category_ids)
            except psycopg2.Error as e:
                errors = forms.constraint_error(e) or {"form": f"Could not save the game: {e.diag.message_primary}"}
            else:
                flash("Game added to the catalog.", "success")
                return redirect(url_for("catalog.game_detail", game_id=game_id))
        return _game_form_page(values, categories, category_ids, errors), 400
    return _game_form_page(None, categories, [], {})


@bp.route("/<int:game_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_game(game_id):
    game = queries.get_game(game_id)
    if game is None:
        abort(404)
    categories = queries.all_categories()
    if request.method == "POST":
        values, category_ids, errors = forms.game_form(request.form)
        values["game_id"] = game_id
        if not errors:
            try:
                queries.update_game(values, category_ids)
            except psycopg2.Error as e:
                errors = forms.constraint_error(e) or {"form": f"Could not save the game: {e.diag.message_primary}"}
            else:
                flash("Game updated.", "success")
                return redirect(url_for("catalog.game_detail", game_id=game_id))
        return _game_form_page(values, categories, category_ids, errors), 400
    return _game_form_page(game, categories, queries.game_category_ids(game_id), {})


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


# ---------------------------------------------------------------------------
# FR-06: category management (admin)
# ---------------------------------------------------------------------------
def _categories_page(errors=None, typed=None, status=200):
    return render_template("catalog/categories.html", categories=queries.category_list(),
                           errors=errors or {}, typed=typed or {}), status


@bp.route("/categories", methods=["GET", "POST"])
@admin_required
def manage_categories():
    if request.method == "POST":                       # add a category
        name, description, errors = forms.category_form(request.form)
        if not errors:
            try:
                queries.create_category(name, description)
            except psycopg2.Error as e:              # UNIQUE (name)
                errors = forms.constraint_error(e) or {"name": e.diag.message_primary}
            else:
                flash(f"Category {name} added.", "success")
                return redirect(url_for("catalog.manage_categories"))
        return _categories_page(errors, {"name": name, "description": description}, 400)
    return _categories_page()


@bp.route("/categories/<int:category_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_category(category_id):
    category = queries.get_category(category_id)
    if category is None:
        abort(404)
    errors = {}
    if request.method == "POST":
        name, description, errors = forms.category_form(request.form)
        if not errors:
            try:
                queries.update_category(category_id, name, description)
            except psycopg2.Error as e:
                errors = forms.constraint_error(e) or {"name": e.diag.message_primary}
            else:
                flash("Category saved.", "success")
                return redirect(url_for("catalog.manage_categories"))
        category = {"category_id": category_id, "name": name, "description": description}
    return render_template("catalog/category_edit.html", category=category, errors=errors), 400 if errors else 200


@bp.route("/categories/<int:category_id>/delete", methods=["POST"])
@admin_required
def delete_category(category_id):
    # ON DELETE CASCADE on game_categories: the links go, the games stay.
    if queries.delete_category(category_id):
        flash("Category deleted. Its games stay in the catalog.", "success")
    else:
        flash("Category not found.", "warning")
    return redirect(url_for("catalog.manage_categories"))
