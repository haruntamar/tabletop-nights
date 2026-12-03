"""Personal collections - Osman Nurullah Okutan (FR-07, FR-08).

Table: collection_items. Ownership is always part of the WHERE clause
(... WHERE item_id = %s AND user_id = <current user>).
"""

import psycopg2
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from ..auth_helpers import login_required
from ..db import execute, query_all, query_one

bp = Blueprint("collection", __name__, url_prefix="/collection")

CONDITIONS = ["new", "good", "worn"]

COLLECTION_SQL = """
SELECT ci.item_id, ci.condition, ci.note, ci.added_at,
       g.game_id, g.name, g.min_players, g.max_players, g.max_playtime
FROM collection_items ci
JOIN games g ON g.game_id = ci.game_id
WHERE ci.user_id = %s
ORDER BY g.name
"""


@bp.route("/")
@login_required
def my_collection():
    items = query_all(COLLECTION_SQL, (session["user_id"],))
    games = query_all(
        """SELECT game_id, name FROM games
           WHERE game_id NOT IN (SELECT game_id FROM collection_items WHERE user_id = %s)
           ORDER BY name""", (session["user_id"],))
    return render_template("collection/mine.html", items=items, games=games, conditions=CONDITIONS)


@bp.route("/user/<int:user_id>")
def user_collection(user_id):
    owner = query_one(
        """SELECT u.user_id, u.username, p.display_name, p.district
           FROM users u JOIN user_profiles p ON p.user_id = u.user_id
           WHERE u.user_id = %s AND u.is_active""", (user_id,))
    if owner is None:
        abort(404)
    return render_template("collection/user.html", owner=owner, items=query_all(COLLECTION_SQL, (user_id,)))


@bp.route("/add", methods=["POST"])
@login_required
def add_item():
    try:
        execute(
            """INSERT INTO collection_items (user_id, game_id, condition, note)
               VALUES (%s, %s, %s, %s)""",
            (session["user_id"], int(request.form["game_id"]), request.form.get("condition", "good"),
             request.form.get("note", "").strip() or None))
        flash("Game added to your collection.", "success")
    except psycopg2.errors.UniqueViolation:
        flash("This game is already in your collection.", "warning")
    except psycopg2.Error as e:
        flash(f"Could not add the game: {e.diag.message_primary}", "danger")
    return redirect(url_for("collection.my_collection"))


@bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit_item(item_id):
    item = query_one(
        """SELECT ci.*, g.name FROM collection_items ci JOIN games g ON g.game_id = ci.game_id
           WHERE ci.item_id = %s AND ci.user_id = %s""", (item_id, session["user_id"]))
    if item is None:
        abort(404)
    if request.method == "POST":
        try:
            execute(
                """UPDATE collection_items SET condition = %s, note = %s
                   WHERE item_id = %s AND user_id = %s""",
                (request.form["condition"], request.form.get("note", "").strip() or None,
                 item_id, session["user_id"]))
        except psycopg2.Error as e:
            flash(f"Could not update: {e.diag.message_primary}", "danger")
            return redirect(url_for("collection.edit_item", item_id=item_id))
        flash("Collection item updated.", "success")
        return redirect(url_for("collection.my_collection"))
    return render_template("collection/edit.html", item=item, conditions=CONDITIONS)


@bp.route("/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_item(item_id):
    deleted = execute("DELETE FROM collection_items WHERE item_id = %s AND user_id = %s",
                      (item_id, session["user_id"]))
    flash("Removed from your collection." if deleted else "Item not found.", "success" if deleted else "warning")
    return redirect(url_for("collection.my_collection"))
