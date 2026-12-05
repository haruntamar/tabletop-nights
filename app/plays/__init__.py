"""Plays, statistics and reviews - Efe Bekteş (FR-17 - FR-20; complex queries Q-08, Q-09).

Tables: play_sessions, play_results, game_reviews. The SQL is in queries.py; the functions here
read the request, call queries.py and render a template.
"""

from datetime import datetime

import psycopg2
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from ..auth_helpers import admin_required, login_required
from . import queries
from .queries import PlayError

bp = Blueprint("plays", __name__, url_prefix="/plays")

RATINGS = [5, 4, 3, 2, 1]


# ---------------------------------------------------------------------------
# FR-18: personal dashboard
# ---------------------------------------------------------------------------
@bp.route("/")
@login_required
def dashboard():
    user_id = session["user_id"]
    totals = queries.play_totals(user_id)
    win_rate = round(100 * totals["wins"] / totals["plays"], 1) if totals["plays"] else None
    return render_template(
        "plays/dashboard.html",
        totals=totals, win_rate=win_rate,
        upcoming=queries.my_upcoming_events(user_id),
        past=queries.my_past_events(user_id),
        summary=queries.play_summary(user_id),          # Q-09
        recent=queries.my_recent_plays(user_id),
        reviews=queries.my_reviews(user_id),
    )


# ---------------------------------------------------------------------------
# FR-17: record, edit and delete a played game
# ---------------------------------------------------------------------------
def _int_or_none(value):
    try:
        return int((value or "").strip())
    except ValueError:
        return None


def _read_play_form():
    """Read the play form. Returns (values, error message or None)."""
    f = request.form
    player_ids = list(dict.fromkeys(int(v) for v in f.getlist("players") if v.isdigit()))
    values = {
        "game_id": _int_or_none(f.get("game_id")),
        "started_at": f.get("started_at", "").strip() or None,
        "duration": _int_or_none(f.get("duration")),
        "notes": f.get("notes", "").strip()[:255] or None,
        "players": [(uid, _int_or_none(f.get(f"score_{uid}"))) for uid in player_ids],
        "winner_id": _int_or_none(f.get("winner")),
    }
    if values["game_id"] is None:
        return values, "Choose the game that was played."
    if not values["players"]:
        return values, "Choose at least one player."
    if values["started_at"]:
        try:
            datetime.strptime(values["started_at"], "%Y-%m-%dT%H:%M")
        except ValueError:
            return values, "The start time is not a valid date and time."
    if values["duration"] is not None and not 1 <= values["duration"] <= 1440:
        return values, "The duration must be between 1 and 1440 minutes."
    if values["winner_id"] is None:
        # No winner chosen: the highest score wins if every player has a score and there is no tie.
        scores = [score for _, score in values["players"]]
        if None not in scores and scores.count(max(scores)) == 1:
            values["winner_id"] = max(values["players"], key=lambda p: p[1])[0]
        else:
            return values, "Choose the winner."
    if values["winner_id"] not in player_ids:
        return values, "The winner must be one of the players."
    return values, None


def _player_rows(participants, players, winner_id):
    """One row per participant of the game night for the form, with what was entered so far."""
    entered = dict(players)
    return [{"user_id": p["user_id"], "display_name": p["display_name"],
             "checked": p["user_id"] in entered, "score": entered.get(p["user_id"]),
             "is_winner": p["user_id"] == winner_id} for p in participants]


def _render_play_form(event, play, values):
    return render_template(
        "plays/form.html", event=event, play=play, values=values,
        games=queries.event_game_choices(event["event_id"]),
        rows=_player_rows(queries.event_participants(event["event_id"]),
                          values["players"], values["winner_id"]),
    )


@bp.route("/events/<int:event_id>")
def event_plays(event_id):
    event = queries.get_event(event_id, session.get("user_id"))
    if event is None:
        abort(404)
    can_record = bool(event["user_took_part"] and event["has_started"] and event["status"] == "scheduled")
    return render_template("plays/event.html", event=event, can_record=can_record,
                           sessions=queries.event_sessions(event_id))


@bp.route("/events/<int:event_id>/new", methods=["GET", "POST"])
@login_required
def record_play(event_id):
    user_id = session["user_id"]
    event = queries.get_event(event_id, user_id)
    if event is None:
        abort(404)
    if not (event["user_took_part"] and event["has_started"] and event["status"] == "scheduled"):
        flash("Only the host and the participants can record plays, "
              "and only once the game night has started.", "warning")
        return redirect(url_for("plays.event_plays", event_id=event_id))

    values = {"game_id": None, "started_at": None, "duration": None, "notes": None,
              "players": [], "winner_id": None}
    if request.method == "POST":
        values, error = _read_play_form()
        if error is None:
            try:
                session_id = queries.record_play(event_id, user_id, **values)
            except PlayError as e:
                error = str(e)
            except psycopg2.Error as e:
                error = f"The play was not saved because the database refused it ({e.diag.message_primary})."
            else:
                flash("Play recorded.", "success")
                return redirect(url_for("plays.play_detail", session_id=session_id))
        flash(error, "danger")
    return _render_play_form(event, None, values)


@bp.route("/<int:session_id>")
def play_detail(session_id):
    play = queries.get_session(session_id, session.get("user_id"))
    if play is None:
        abort(404)
    return render_template("plays/detail.html", play=play, results=queries.session_results(session_id))


@bp.route("/<int:session_id>/edit", methods=["GET", "POST"])
@login_required
def edit_play(session_id):
    user_id = session["user_id"]
    play = queries.get_session(session_id, user_id)
    if play is None:
        abort(404)
    if not play["user_can_edit"]:
        abort(403)
    event = queries.get_event(play["event_id"], user_id)

    if request.method == "POST":
        values, error = _read_play_form()
        if error is None:
            try:
                queries.update_play(session_id, user_id, **values)
            except PlayError as e:
                error = str(e)
            except psycopg2.Error as e:
                error = f"The play was not saved because the database refused it ({e.diag.message_primary})."
            else:
                flash("Play updated.", "success")
                return redirect(url_for("plays.play_detail", session_id=session_id))
        flash(error, "danger")
    else:
        results = queries.session_results(session_id)
        values = {
            "game_id": play["game_id"],
            "started_at": play["started_at"].strftime("%Y-%m-%dT%H:%M") if play["started_at"] else None,
            "duration": play["duration_minutes"], "notes": play["notes"],
            "players": [(r["user_id"], r["score"]) for r in results],
            "winner_id": next((r["user_id"] for r in results if r["is_winner"]), None),
        }
    return _render_play_form(event, play, values)


@bp.route("/<int:session_id>/delete", methods=["POST"])
@login_required
def delete_play(session_id):
    event_id = queries.delete_play(session_id, session["user_id"])
    if event_id is None:
        # Nothing was deleted: the play does not exist or belongs to someone else.
        abort(403 if queries.get_session(session_id, session["user_id"]) else 404)
    flash("Play deleted.", "success")
    return redirect(url_for("plays.event_plays", event_id=event_id))


# ---------------------------------------------------------------------------
# FR-19: game statistics and most played games (Q-08)
# ---------------------------------------------------------------------------
@bp.route("/games")
def most_played():
    page = max(1, request.args.get("page", 1, type=int) or 1)
    games = queries.most_played_games(page)
    total = games[0]["total_count"] if games else 0
    pages = max(1, -(-total // queries.PAGE_SIZE))
    return render_template("plays/most_played.html", games=games, total=total, page=page, pages=pages,
                           first_rank=(page - 1) * queries.PAGE_SIZE + 1)


@bp.route("/games/<int:game_id>")
def game_statistics(game_id):
    game = queries.get_game(game_id)
    if game is None:
        abort(404)
    user_id = session.get("user_id")
    return render_template(
        "plays/game.html", game=game, ratings=RATINGS,
        stats=queries.game_stats(game_id),               # Q-08 for this game
        sessions=queries.game_recent_sessions(game_id),
        rating=queries.game_rating(game_id),
        reviews=queries.game_reviews(game_id),
        my_review=queries.my_review(user_id, game_id) if user_id else None,
        has_played=queries.has_played(user_id, game_id) if user_id else False,
    )


# ---------------------------------------------------------------------------
# FR-20: reviews
# ---------------------------------------------------------------------------
@bp.route("/games/<int:game_id>/review", methods=["POST"])
@login_required
def save_review(game_id):
    rating = _int_or_none(request.form.get("rating"))
    comment = request.form.get("comment", "").strip()[:1000] or None
    if rating is None or not 1 <= rating <= 5:
        flash("Choose a rating from 1 to 5.", "danger")
    else:
        try:
            saved = queries.save_review(session["user_id"], game_id, rating, comment)
        except psycopg2.Error as e:
            flash(f"The review was not saved because the database refused it ({e.diag.message_primary}).", "danger")
        else:
            if saved:
                flash("Review saved.", "success")
            else:
                flash("You can review a game only after you have played it.", "warning")
    return redirect(url_for("plays.game_statistics", game_id=game_id))


@bp.route("/games/<int:game_id>/review/delete", methods=["POST"])
@login_required
def delete_review(game_id):
    deleted = queries.delete_review(session["user_id"], game_id)
    flash("Review deleted." if deleted else "You have no review for this game.",
          "success" if deleted else "warning")
    return redirect(url_for("plays.game_statistics", game_id=game_id))


@bp.route("/games/<int:game_id>/reviews/<int:user_id>/delete", methods=["POST"])
@admin_required
def admin_delete_review(game_id, user_id):
    deleted = queries.delete_review(user_id, game_id)
    flash("Review removed." if deleted else "Review not found.", "success" if deleted else "warning")
    return redirect(url_for("plays.game_statistics", game_id=game_id))
