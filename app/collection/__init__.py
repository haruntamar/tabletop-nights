"""Personal collections - Osman Nurullah Okutan (FR-07, FR-08).

Table: collection_items. The SQL is in queries.py; ownership is part of every WHERE clause there.
"""

import psycopg2
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from ..auth_helpers import login_required
from . import queries
from .queries import CONDITIONS

bp = Blueprint("collection", __name__, url_prefix="/collection")


@bp.route("/")
@login_required
def my_collection():
    user_id = session["user_id"]
    return render_template("collection/mine.html", items=queries.collection_of(user_id),
                           games=queries.games_not_owned(user_id), conditions=CONDITIONS)


@bp.route("/user/<int:user_id>")
def user_collection(user_id):
    owner = queries.get_owner(user_id)
    if owner is None:
        abort(404)
    return render_template("collection/user.html", owner=owner, items=queries.collection_of(user_id))


@bp.route("/add", methods=["POST"])
@login_required
def add_item():
    try:
        queries.add_item(session["user_id"], int(request.form["game_id"]),
                         request.form.get("condition", "good"),
                         request.form.get("note", "").strip() or None)
        flash("Game added to your collection.", "success")
    except psycopg2.errors.UniqueViolation:
        flash("This game is already in your collection.", "warning")
    except psycopg2.Error as e:
        flash(f"Could not add the game: {e.diag.message_primary}", "danger")
    return redirect(url_for("collection.my_collection"))


@bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit_item(item_id):
    item = queries.get_my_item(item_id, session["user_id"])
    if item is None:
        abort(404)
    if request.method == "POST":
        try:
            queries.update_item(item_id, session["user_id"], request.form["condition"],
                                request.form.get("note", "").strip() or None)
        except psycopg2.Error as e:
            flash(f"Could not update: {e.diag.message_primary}", "danger")
            return redirect(url_for("collection.edit_item", item_id=item_id))
        flash("Collection item updated.", "success")
        return redirect(url_for("collection.my_collection"))
    return render_template("collection/edit.html", item=item, conditions=CONDITIONS)


@bp.route("/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_item(item_id):
    deleted = queries.delete_item(item_id, session["user_id"])
    flash("Removed from your collection." if deleted else "Item not found.", "success" if deleted else "warning")
    return redirect(url_for("collection.my_collection"))
