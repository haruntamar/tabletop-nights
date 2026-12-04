"""Home page and database status page (shared). The SQL is in queries.py."""

from flask import Blueprint, render_template

from . import queries

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return render_template("index.html", counts=queries.table_counts(), info=queries.database_info(),
                           upcoming=queries.next_events())
