"""Current-user helpers shared by all blueprints.

The real login / registration (FR-01, FR-02) is Harun's part. Until it is merged, the
temporary page /dev/login-as stores a user_id in the session so that the other features
can already be developed and tested. Harun's auth only needs to set session["user_id"].
"""

from functools import wraps

from flask import abort, flash, redirect, session, url_for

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
            return redirect(url_for("dev.login_as"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()
        if user is None:
            flash("Please log in first.", "warning")
            return redirect(url_for("dev.login_as"))
        if user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped
