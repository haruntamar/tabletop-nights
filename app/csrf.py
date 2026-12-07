"""App-wide CSRF protection (Harun Yahya Tamar — NFR-02, issue #15).

Generates a per-session token stored in `session["_csrf_token"]`, exposes `csrf_token()`
to all Jinja templates, and rejects any state-changing request (POST, PUT, PATCH, DELETE)
whose `csrf_token` form field or `X-CSRFToken` header does not match.
"""

import hmac
import secrets

from flask import abort, current_app, request, session

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})


def generate_csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_hex(32)
        session["_csrf_token"] = token
    return token


def _check_csrf():
    if not current_app.config.get("WTF_CSRF_ENABLED", True):
        return
    if request.method in SAFE_METHODS:
        return
    expected = session.get("_csrf_token")
    provided = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
    if not expected or not provided or not hmac.compare_digest(str(expected), str(provided)):
        abort(400, description="Missing or invalid CSRF token.")


def init_app(app):
    app.config.setdefault("WTF_CSRF_ENABLED", True)
    app.before_request(_check_csrf)
    app.jinja_env.globals["csrf_token"] = generate_csrf_token
