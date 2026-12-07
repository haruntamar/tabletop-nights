"""Authentication and profile blueprint - Harun Yahya Tamar (FR-01, FR-02, FR-03; issues #9-#12).

Tables: users, user_profiles.
"""

import psycopg2
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from ..auth_helpers import current_user, login_required
from . import queries

bp = Blueprint("auth", __name__, url_prefix="/auth")

EXPERIENCE_LEVELS = ("beginner", "intermediate", "experienced")


def _safe_next(target):
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("main.index")


def _register_constraint_errors(err):
    constraint = getattr(err.diag, "constraint_name", None) or ""
    if constraint == "users_username_key":
        return {"username": "This username is taken."}
    if constraint == "users_email_key":
        return {"email": "This e-mail is already registered."}
    if constraint == "users_username_check":
        return {"username": "Username must be at least 3 characters."}
    if constraint == "user_profiles_experience_level_check":
        return {"experience_level": "Choose beginner, intermediate or experienced."}
    if isinstance(err, psycopg2.errors.StringDataRightTruncation):
        return {"display_name": "Display name must be at most 50 characters."}
    return {"form": f"Could not create the account: {err.diag.message_primary}"}


# ---------------------------------------------------------------------------
# FR-01: Register
# ---------------------------------------------------------------------------
@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user() is not None:
        return redirect(url_for("main.index"))

    values = {
        "username": "",
        "email": "",
        "display_name": "",
        "city": "İstanbul",
        "district": "",
        "experience_level": "beginner",
    }
    if request.method == "POST":
        values = {
            "username": request.form.get("username", "").strip(),
            "email": request.form.get("email", "").strip(),
            "display_name": request.form.get("display_name", "").strip(),
            "city": request.form.get("city", "").strip() or "İstanbul",
            "district": request.form.get("district", "").strip(),
            "experience_level": request.form.get("experience_level", "beginner").strip(),
        }
        password = request.form.get("password", "")
        errors = {}

        if len(values["username"]) < 3 or len(values["username"]) > 30:
            errors["username"] = "Username must be between 3 and 30 characters."
        if not values["email"] or "@" not in values["email"] or "." not in values["email"].split("@")[-1]:
            errors["email"] = "Enter a valid e-mail address."
        if len(password) < 6:
            errors["password"] = "Password must be at least 6 characters."
        if not values["display_name"]:
            errors["display_name"] = "Display name is required."

        if not errors:
            try:
                user_id = queries.register_user(
                    values["username"],
                    values["email"],
                    generate_password_hash(password),
                    values["display_name"],
                    values["city"],
                    values["district"] or None,
                    values["experience_level"],
                )
            except psycopg2.Error as err:
                errors = _register_constraint_errors(err)
            else:
                session.clear()
                session["user_id"] = user_id
                flash("Account created. Welcome!", "success")
                return redirect(url_for("main.index"))

        return render_template(
            "auth/register.html",
            values=values,
            errors=errors,
            levels=EXPERIENCE_LEVELS,
        ), 400

    return render_template("auth/register.html", values=values, errors={}, levels=EXPERIENCE_LEVELS)


# ---------------------------------------------------------------------------
# FR-02: Log in and log out
# ---------------------------------------------------------------------------
@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user() is not None:
        return redirect(url_for("main.index"))

    next_url = request.args.get("next") or request.form.get("next") or ""
    identifier = ""
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")
        user = queries.find_user_for_login(identifier) if identifier else None

        if user is None or not check_password_hash(user["password_hash"], password):
            return render_template(
                "auth/login.html",
                identifier=identifier,
                next_url=next_url,
                errors={"form": "Wrong username or password."},
            ), 400

        if not user["is_active"]:
            return render_template(
                "auth/login.html",
                identifier=identifier,
                next_url=next_url,
                errors={"form": "This account is suspended."},
            ), 400

        queries.record_login(user["user_id"])
        session.clear()
        session["user_id"] = user["user_id"]
        flash("Logged in.", "success")
        return redirect(_safe_next(next_url))

    return render_template("auth/login.html", identifier=identifier, next_url=next_url, errors={})


@bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("main.index"))


# ---------------------------------------------------------------------------
# FR-03: Profile view / edit, password change, account deletion
# ---------------------------------------------------------------------------
@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = current_user()
    data = queries.get_profile(user["user_id"])
    errors = {}

    if request.method == "POST":
        display_name = request.form.get("display_name", "").strip()
        city = request.form.get("city", "").strip() or "İstanbul"
        district = request.form.get("district", "").strip()
        bio = request.form.get("bio", "").strip()
        experience_level = request.form.get("experience_level", "").strip()

        if not display_name or len(display_name) > 50:
            errors["display_name"] = "Display name is required (max 50 characters)."
        if len(city) > 50:
            errors["city"] = "City must be at most 50 characters."
        if len(district) > 50:
            errors["district"] = "District must be at most 50 characters."
        if len(bio) > 500:
            errors["bio"] = "Bio must be at most 500 characters."

        if not errors:
            try:
                queries.update_profile(
                    user["user_id"],
                    display_name,
                    city,
                    district or None,
                    bio or None,
                    experience_level,
                )
            except psycopg2.Error as err:
                constraint = getattr(err.diag, "constraint_name", None) or ""
                if constraint == "user_profiles_experience_level_check":
                    errors["experience_level"] = "Choose beginner, intermediate or experienced."
                else:
                    errors["form"] = f"Could not update profile: {err.diag.message_primary}"
            else:
                flash("Profile updated.", "success")
                return redirect(url_for("auth.profile"))

        data = dict(data)
        data.update(
            display_name=display_name,
            city=city,
            district=district,
            bio=bio,
            experience_level=experience_level,
        )
        return render_template(
            "auth/profile.html",
            profile=data,
            errors=errors,
            pw_errors={},
            delete_error=None,
            levels=EXPERIENCE_LEVELS,
        ), 400

    return render_template(
        "auth/profile.html",
        profile=data,
        errors={},
        pw_errors={},
        delete_error=None,
        levels=EXPERIENCE_LEVELS,
    )


@bp.route("/profile/password", methods=["POST"])
@login_required
def change_password():
    user = current_user()
    data = queries.get_profile(user["user_id"])
    old_password = request.form.get("old_password", "")
    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")
    pw_errors = {}

    stored_hash = queries.get_password_hash(user["user_id"])
    if not stored_hash or not check_password_hash(stored_hash, old_password):
        pw_errors["old_password"] = "Current password is wrong."
    if len(new_password) < 6:
        pw_errors["new_password"] = "New password must be at least 6 characters."
    if new_password != confirm_password:
        pw_errors["confirm_password"] = "Passwords do not match."

    if pw_errors:
        return render_template(
            "auth/profile.html",
            profile=data,
            errors={},
            pw_errors=pw_errors,
            delete_error=None,
            levels=EXPERIENCE_LEVELS,
        ), 400

    queries.update_password(user["user_id"], generate_password_hash(new_password))
    flash("Password changed.", "success")
    return redirect(url_for("auth.profile"))


@bp.route("/profile/delete", methods=["POST"])
@login_required
def delete_account():
    user = current_user()
    if request.form.get("confirm_delete") != "yes":
        data = queries.get_profile(user["user_id"])
        return render_template(
            "auth/profile.html",
            profile=data,
            errors={},
            pw_errors={},
            delete_error="Tick the confirmation box before deleting your account.",
            levels=EXPERIENCE_LEVELS,
        ), 400

    queries.delete_account(user["user_id"])
    session.clear()
    flash("Your account has been deleted.", "info")
    return redirect(url_for("main.index"))
