"""TableTop Nights - Flask application factory."""

import hmac
import os
import secrets

from flask import Flask, abort, request, session

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def create_app():
    app = Flask(__name__)
    app.config["DATABASE_URL"] = os.environ.get(
        "DATABASE_URL", "postgresql://tabletop:tabletop@localhost:5432/tabletop")
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-secret")
    app.config.setdefault("CSRF_ENABLED", True)

    def _csrf_token():
        token = session.get("csrf_token")
        if not token:
            token = secrets.token_hex(32)
            session["csrf_token"] = token
        return token

    @app.context_processor
    def inject_csrf():
        return {"csrf_token": _csrf_token}

    @app.before_request
    def verify_csrf():
        if not app.config.get("CSRF_ENABLED", True):
            return
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            expected = session.get("csrf_token")
            submitted = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
            if not expected or not submitted or not hmac.compare_digest(expected, submitted):
                abort(400, description="Invalid or missing CSRF token.")

    from . import db
    db.init_app(app)

    from .auth_helpers import inject_current_user
    app.context_processor(inject_current_user)

    # One blueprint per feature area (see README for the owner of each).
    from .main import bp as main_bp
    from .auth import bp as auth_bp
    from .admin import bp as admin_bp
    from .catalog import bp as catalog_bp
    from .collection import bp as collection_bp
    from .events import bp as events_bp
    from .plays import bp as plays_bp
    from .registrations import bp as registrations_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(catalog_bp)
    app.register_blueprint(collection_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(plays_bp)
    app.register_blueprint(registrations_bp)
    
    # One way to write dates everywhere (docs/Glossary.md). Day without a leading zero, month as a word,
    # 24-hour time. Written without %-d, which Windows does not know.
    @app.template_filter("dt")
    def format_dt(value):
        """12 Dec 2026, 18:00"""
        return f"{value.day} {value:%b %Y, %H:%M}" if value else "–"

    @app.template_filter("dt_short")
    def format_dt_short(value):
        """12 Dec, 18:00, for recent moments where the year is obvious."""
        return f"{value.day} {value:%b, %H:%M}" if value else "–"

    @app.template_filter("day")
    def format_day(value):
        """Saturday 12 December 2026"""
        return f"{value:%A} {value.day} {value:%B %Y}" if value else "–"

    @app.template_filter("day_short")
    def format_day_short(value):
        """12 December"""
        return f"{value.day} {value:%B}" if value else "–"

    @app.template_filter("place")
    def format_place(venue, district):
        """Kutu Kafe, Kadıköy. The district is left out when the venue's name already says it."""
        return venue if not district or district in (venue or "") else f"{venue}, {district}"

    @app.template_filter("span")
    def format_span(low, high):
        """2–4, or just 2 when both ends are the same, for player counts and playing times."""
        return str(low) if low == high else f"{low}–{high}"

    @app.template_filter("schedule")
    def format_schedule(start, end=None):
        """Sat 12 Dec, 18:00–22:00, for an upcoming game night, as event listings write it."""
        if not start:
            return "–"
        text = f"{start:%a} {start.day} {start:%b}, {start:%H:%M}"
        # Word joiners around the dash keep "18:00–22:00" on one line.
        return f"{text}⁠–⁠{end:%H:%M}" if end else text

    return app
