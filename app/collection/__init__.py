"""Personal collections - Osman Nurullah Okutan (FR-07, FR-08).

Table: collection_items. The SQL is in queries.py; ownership is part of every WHERE clause there.
"""

import psycopg2
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from ..auth_helpers import login_required
from . import queries
from ..catalog.forms import constraint_error, item_form
from .queries import CONDITIONS

bp = Blueprint("collection", __name__, url_prefix="/collection")


def _my_page(errors=None, typed=None, status=200):
    user_id = session["user_id"]
    return render_template("collection/mine.html", items=queries.collection_of(user_id),
                           games=queries.games_not_owned(user_id), conditions=CONDITIONS,
                           errors=errors or {}, typed=typed or {}), status


@bp.route("/")
@login_required
def my_collection():
    return _my_page()


@bp.route("/user/<int:user_id>")
@login_required          # M1 user roles: guests cannot see other users' collections
def user_collection(user_id):
    owner = queries.get_owner(user_id)
    if owner is None:
        abort(404)
    return render_template("collection/user.html", owner=owner, items=queries.collection_of(user_id))


@bp.route("/add", methods=["POST"])
@login_required
def add_item():
    values, errors = item_form(request.form, need_game=True)          # NFR-04: errors per field
    if not errors:
        try:
            queries.add_item(session["user_id"], values["game_id"], values["condition"], values["note"])
        except psycopg2.Error as e:                                    # UNIQUE (user_id, game_id), FK
            errors = constraint_error(e) or {"game_id": f"Could not add the game: {e.diag.message_primary}"}
        else:
            flash("Game added to your collection.", "success")
            return redirect(url_for("collection.my_collection"))
    return _my_page(errors, values, 400)


@bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit_item(item_id):
    item = queries.get_my_item(item_id, session["user_id"])
    if item is None:
        abort(404)
    errors = {}
    if request.method == "POST":
        values, errors = item_form(request.form)
        if not errors:
            try:
                queries.update_item(item_id, session["user_id"], values["condition"], values["note"])
            except psycopg2.Error as e:
                errors = {"condition": f"Could not update: {e.diag.message_primary}"}
            else:
                flash("Your copy was updated.", "success")
                return redirect(url_for("collection.my_collection"))
        item = dict(item, **values)
    return render_template("collection/edit.html", item=item, conditions=CONDITIONS,
                           errors=errors), 400 if errors else 200


@bp.route("/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_item(item_id):
    deleted = queries.delete_item(item_id, session["user_id"])
    flash("Removed from your collection." if deleted else "This copy is not in your collection.",
          "success" if deleted else "warning")
    return redirect(url_for("collection.my_collection"))
