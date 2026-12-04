"""TEMPORARY development login. Will be replaced by the real auth blueprint (Harun, FR-01/FR-02)."""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from . import queries

bp = Blueprint("dev", __name__, url_prefix="/dev")


@bp.route("/login-as", methods=["GET", "POST"])
def login_as():
    if request.method == "POST":
        session["user_id"] = int(request.form["user_id"])
        flash("Logged in (development login).", "success")
        return redirect(url_for("main.index"))
    users = queries.login_candidates()
    return render_template("dev_login.html", users=users)


@bp.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("main.index"))
