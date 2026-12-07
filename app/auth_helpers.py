"""Current-user helpers shared by all blueprints."""

from functools import wraps

from flask import abort, flash, redirect, request, session, url_for

from .db import query_one


def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return query_one(
        """SELECT u.user_id, u.username, u.role, u.is_active, p.display_name
           FROM users u JOIN user_profiles p ON p.user_id = u.user_id
           WHERE u.user_id = %s""",
        (user_id,),
    )


def inject_current_user():
    return {"current_user": current_user()}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()
        if user is None or not user["is_active"]:
            flash("Please log in first.", "warning")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()
        if user is None or not user["is_active"]:
            flash("Please log in first.", "warning")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        if user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped
