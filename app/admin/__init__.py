"""Admin blueprint - Harun Yahya Tamar (FR-04, Q-01, Q-02; issues #13, #14).

Tables: users, user_profiles (+ reads events, event_registrations, play_sessions).
"""

import psycopg2
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..auth_helpers import admin_required, current_user
from . import queries

bp = Blueprint("admin", __name__, url_prefix="/admin")


def _int_arg(name, default=1):
    value = request.args.get(name, "").strip()
    return int(value) if value.isdigit() else default


@bp.route("/users")
@admin_required
def users():
    page = max(_int_arg("page", 1), 1)
    q = request.args.get("q", "").strip() or None
    rows = queries.list_users(q=q, limit=queries.PAGE_SIZE, offset=(page - 1) * queries.PAGE_SIZE)
    total = rows[0]["total_count"] if rows else 0
    pages = max(1, -(-total // queries.PAGE_SIZE))
    return render_template(
        "admin/users.html",
        users=rows,
        q=q or "",
        total=total,
        page=page,
        pages=pages,
    )


@bp.route("/users/<int:user_id>/toggle-active", methods=["POST"])
@admin_required
def toggle_active(user_id):
    target = queries.get_user(user_id)
    if target is None:
        abort(404)
    if target["user_id"] == current_user()["user_id"]:
        flash("You cannot suspend your own account.", "warning")
        return redirect(request.referrer or url_for("admin.users"))

    new_state = not target["is_active"]
    queries.set_active(user_id, new_state)
    flash(
        f"User {target['username']} reactivated." if new_state else f"User {target['username']} suspended.",
        "success",
    )
    return redirect(request.referrer or url_for("admin.users"))


@bp.route("/users/<int:user_id>/role", methods=["POST"])
@admin_required
def change_role(user_id):
    target = queries.get_user(user_id)
    if target is None:
        abort(404)
    new_role = request.form.get("role", "").strip()
    if target["user_id"] == current_user()["user_id"] and new_role != "admin":
        flash("You cannot remove your own admin role.", "warning")
        return redirect(request.referrer or url_for("admin.users"))

    try:
        queries.set_role(user_id, new_role)
    except psycopg2.Error:
        flash("Invalid role. Choose 'user' or 'admin'.", "danger")
        return redirect(request.referrer or url_for("admin.users")), 400

    flash(f"Role of {target['username']} changed to {new_role}.", "success")
    return redirect(request.referrer or url_for("admin.users"))


@bp.route("/report")
@admin_required
def report():
    rows = queries.monthly_report()
    return render_template("admin/report.html", rows=rows)
