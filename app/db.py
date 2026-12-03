"""Database access helpers: one psycopg2 connection per request, raw SQL only (no ORM)."""

import psycopg2
import psycopg2.extras
from flask import current_app, g


def get_db():
    """Return the connection of the current request, opening it on first use."""
    if "db" not in g:
        g.db = psycopg2.connect(current_app.config["DATABASE_URL"])
        g.db.set_client_encoding("UTF8")
        with g.db.cursor() as cur:
            cur.execute("SET TIME ZONE 'Europe/Istanbul'")
    return g.db


def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        if exc is not None:
            db.rollback()
        db.close()


def query_all(sql, params=None):
    """Run a SELECT and return all rows as dicts."""
    with get_db().cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def query_one(sql, params=None):
    """Run a SELECT and return the first row as a dict (or None)."""
    with get_db().cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def execute(sql, params=None, returning=False):
    """Run INSERT / UPDATE / DELETE and commit. Returns the RETURNING row or the row count."""
    db = get_db()
    try:
        with db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            result = cur.fetchone() if returning else cur.rowcount
        db.commit()
        return result
    except psycopg2.Error:
        db.rollback()
        raise


def init_app(app):
    app.teardown_appcontext(close_db)
