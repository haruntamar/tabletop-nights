"""TableTop Nights - Flask application factory."""

import os

from flask import Flask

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

    from . import db
    db.init_app(app)

    from .auth_helpers import inject_current_user
    app.context_processor(inject_current_user)

    # One blueprint per feature area (see README for the owner of each).
    from .main import bp as main_bp
    from .dev import bp as dev_bp
    from .catalog import bp as catalog_bp
    from .collection import bp as collection_bp
    from .plays import bp as plays_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(dev_bp)
    app.register_blueprint(catalog_bp)
    app.register_blueprint(collection_bp)
    app.register_blueprint(plays_bp)

    @app.template_filter("dt")
    def format_dt(value):
        return value.strftime("%d.%m.%Y %H:%M") if value else "-"

    return app
