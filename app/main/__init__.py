"""Home page and database status page (shared)."""

from flask import Blueprint, render_template

from ..db import query_all, query_one

bp = Blueprint("main", __name__)

TABLES = ["users", "user_profiles", "games", "categories", "game_categories", "collection_items",
          "venues", "events", "event_registrations", "event_games", "play_sessions",
          "play_results", "game_reviews"]


@bp.route("/")
def index():
    # Raw SQL executed through Flask: row count of every table in one query.
    counts_sql = " UNION ALL ".join(
        f"SELECT '{t}' AS table_name, COUNT(*) AS row_count FROM {t}" for t in TABLES)
    counts = query_all(counts_sql)
    info = query_one("SELECT version() AS version, current_database() AS db, now() AS now")
    upcoming = query_all(
        """SELECT e.event_id, e.title, e.start_time, v.district, e.max_players,
                  e.max_players - COUNT(r.user_id) FILTER (WHERE r.status = 'confirmed') AS free_seats
           FROM events e
           JOIN venues v ON v.venue_id = e.venue_id
           LEFT JOIN event_registrations r ON r.event_id = e.event_id
           WHERE e.status = 'scheduled' AND e.start_time > now()
           GROUP BY e.event_id, v.district
           ORDER BY e.start_time
           LIMIT 5""")
    return render_template("index.html", counts=counts, info=info, upcoming=upcoming)
