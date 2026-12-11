"""Venues and game nights (events) - Muhammet Böler (FR-09 - FR-12, NFR-05, NFR-06, Q-04, Q-05).

Tables: venues, events. All SQL is in queries.py; validation is in forms.py.
"""

import psycopg2
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..auth_helpers import admin_required, current_user, login_required
from . import forms, queries

bp = Blueprint("events", __name__)


def _int_arg(name):
    value = request.args.get(name, "").strip()
    return int(value) if value.isdigit() else None


# ---------------------------------------------------------------------------
# FR-09: Venues (list, create, edit, delete) + Q-05 (popular venues)
# ---------------------------------------------------------------------------

@bp.route("/venues/")
def list_venues():
    return render_template("events/venues_list.html", venues=queries.list_venues())


@bp.route("/venues/popular")
def popular_venues():
    return render_template("events/venues_popular.html", venues=queries.popular_venues())


@bp.route("/venues/new", methods=["GET", "POST"])
@login_required
def create_venue():
    if request.method == "POST":
        values, errors = forms.venue_form(request.form)
        if not errors:
            values["created_by"] = current_user()["user_id"]
            try:
                queries.create_venue(values)
            except psycopg2.Error as e:
                errors = forms.constraint_error(e) or {"form": f"Could not save the venue: {e.diag.message_primary}"}
            else:
                flash("Venue added.", "success")
                return redirect(url_for("events.list_venues"))
        return render_template("events/venue_form.html", venue=values, errors=errors,
                               venue_types=forms.VENUE_TYPES), 400
    return render_template("events/venue_form.html", venue={"city": "İstanbul"}, errors={},
                           venue_types=forms.VENUE_TYPES)


@bp.route("/venues/<int:venue_id>/edit", methods=["GET", "POST"])
@login_required
def edit_venue(venue_id):
    venue = queries.get_venue(venue_id)
    if venue is None:
        abort(404)
    user = current_user()
    is_orphan_admin = venue["created_by"] in (None, 0) and user["role"] == "admin"
    if venue["created_by"] != user["user_id"] and not is_orphan_admin:
        abort(403)
    if request.method == "POST":
        values, errors = forms.venue_form(request.form)
        values["venue_id"] = venue_id
        values["created_by"] = user["user_id"]
        if not errors:
            max_required = queries.max_event_players_for_venue(venue_id)
            if values["capacity"] < max_required:
                errors["capacity"] = (
                    f"Capacity cannot be less than {max_required}, the largest player limit of an event at this venue."
                )
        if not errors:
            try:
                queries.update_venue(values, allow_orphan_admin=is_orphan_admin)
            except psycopg2.Error as e:
                errors = forms.constraint_error(e) or {"form": f"Could not save the venue: {e.diag.message_primary}"}
            else:
                flash("Venue updated.", "success")
                return redirect(url_for("events.list_venues"))
        return render_template("events/venue_form.html", venue=values, errors=errors,
                               venue_types=forms.VENUE_TYPES), 400
    return render_template("events/venue_form.html", venue=venue, errors={},
                           venue_types=forms.VENUE_TYPES)


@bp.post("/venues/<int:venue_id>/delete")
@login_required
def delete_venue(venue_id):
    venue = queries.get_venue(venue_id)
    if venue is None:
        abort(404)
    user = current_user()
    is_admin = user["role"] == "admin"
    if not is_admin and venue["created_by"] != user["user_id"]:
        abort(403)
    try:
        queries.delete_venue(venue_id, user["user_id"], is_admin=is_admin)
    except psycopg2.errors.ForeignKeyViolation:
        flash("This venue has events, so it cannot be deleted.", "danger")
        return redirect(url_for("events.list_venues"))
    flash("Venue deleted.", "success")
    return redirect(url_for("events.list_venues"))


# ---------------------------------------------------------------------------
# FR-12: Upcoming events with filters and free seats (Q-04, NFR-06)
# ---------------------------------------------------------------------------

@bp.route("/events/")
def list_events():
    page = max(_int_arg("page") or 1, 1)
    date_from = request.args.get("date_from", "").strip() or None
    date_to = request.args.get("date_to", "").strip() or None
    district = request.args.get("district", "").strip() or None
    level = request.args.get("level", "").strip() or None
    if level not in ("beginner", "intermediate", "experienced"):
        level = None
    game_id = _int_arg("game_id")
    status = request.args.get("status", "scheduled").strip() or "scheduled"
    if status not in ("scheduled", "cancelled", "all"):
        status = "scheduled"
    only_free = request.args.get("only_free") == "1"

    params = {
        "status": None if status == "all" else status,
        "date_from": date_from,
        "date_to": date_to,
        "district": district,
        "level": level,
        "game_id": game_id,
        "only_free": only_free,
        "limit": queries.PAGE_SIZE,
        "offset": (page - 1) * queries.PAGE_SIZE,
    }
    try:
        events = queries.upcoming_events(params)
    except (psycopg2.errors.InvalidDatetimeFormat, psycopg2.errors.DatetimeFieldOverflow):
        flash("Invalid date filter.", "warning")
        params["date_from"] = None
        params["date_to"] = None
        events = queries.upcoming_events(params)

    total = events[0]["total_count"] if events else 0
    pages = max(1, -(-total // queries.PAGE_SIZE))
    return render_template(
        "events/list.html",
        events=events,
        districts=queries.all_districts(),
        games=queries.all_games(),
        levels=forms.EXPERIENCE_LEVELS[1:],
        status=status,
        total=total,
        page=page,
        pages=pages,
        args=request.args,
    )


@bp.route("/events/<int:event_id>")
def event_detail(event_id):
    event = queries.get_event(event_id)
    if event is None:
        abort(404)
    user = current_user()
    is_host = bool(user and user["user_id"] == event["host_id"])
    is_admin = bool(user and user["role"] == "admin")
    can_edit = is_admin or (is_host and event["status"] == "scheduled" and not event["has_started"])
    can_cancel = event["status"] == "scheduled" and (is_admin or (is_host and not event["has_started"]))
    return render_template(
        "events/detail.html",
        event=event,
        event_games=queries.event_games(event_id),
        is_host=is_host,
        is_admin=is_admin,
        can_edit=can_edit,
        can_cancel=can_cancel,
    )


# ---------------------------------------------------------------------------
# FR-10: Create an event (event + host registration in one transaction)
# ---------------------------------------------------------------------------

@bp.route("/events/new", methods=["GET", "POST"])
@login_required
def create_event():
    venues = queries.all_venues_choice()
    if request.method == "POST":
        values, errors = forms.event_form(request.form, require_future=True)
        if not errors:
            values["host_id"] = current_user()["user_id"]
            try:
                event_id = queries.create_event(values)
            except psycopg2.Error as e:
                errors = forms.constraint_error(e) or {"form": f"Could not create the event: {e.diag.message_primary}"}
            else:
                flash("Event created. You are registered as the host.", "success")
                return redirect(url_for("events.event_detail", event_id=event_id))
        return render_template("events/event_form.html", event=values, venues=venues,
                               levels=forms.EXPERIENCE_LEVELS, errors=errors, is_edit=False), 400
    return render_template("events/event_form.html", event={"experience_level": "any"}, venues=venues,
                           levels=forms.EXPERIENCE_LEVELS, errors={}, is_edit=False)


# ---------------------------------------------------------------------------
# FR-11: Edit, cancel and delete an event
# ---------------------------------------------------------------------------

@bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
@login_required
def edit_event(event_id):
    event = queries.get_event(event_id)
    if event is None:
        abort(404)
    user = current_user()
    is_admin = user["role"] == "admin"
    is_host = user["user_id"] == event["host_id"]
    if not is_admin and not is_host:
        abort(403)
    if not is_admin and (event["has_started"] or event["status"] != "scheduled"):
        flash("Only upcoming scheduled events can be edited.", "warning")
        return redirect(url_for("events.event_detail", event_id=event_id))

    venues = queries.all_venues_choice()
    if request.method == "POST":
        values, errors = forms.event_form(request.form, require_future=not is_admin)
        values["event_id"] = event_id
        values["host_id"] = user["user_id"]
        if not errors and values["max_players"] < event["confirmed_count"]:
            errors["max_players"] = (
                f"Player limit cannot be less than the number of confirmed participants ({event['confirmed_count']})."
            )
        if not errors:
            try:
                updated = queries.update_event(values, is_admin=is_admin)
            except psycopg2.Error as e:
                errors = forms.constraint_error(e) or {"form": f"Could not update the event: {e.diag.message_primary}"}
            else:
                if not updated:
                    flash("Only upcoming scheduled events can be edited.", "warning")
                    return redirect(url_for("events.event_detail", event_id=event_id))
                flash("Event updated.", "success")
                return redirect(url_for("events.event_detail", event_id=event_id))
        return render_template("events/event_form.html", event=values, venues=venues,
                               levels=forms.EXPERIENCE_LEVELS, errors=errors, is_edit=True), 400

    initial = dict(event)
    initial["start_time_input"] = forms.to_datetime_local(event["start_time"])
    initial["end_time_input"] = forms.to_datetime_local(event["end_time"])
    return render_template("events/event_form.html", event=initial, venues=venues,
                           levels=forms.EXPERIENCE_LEVELS, errors={}, is_edit=True)


@bp.post("/events/<int:event_id>/cancel-event")
@login_required
def cancel_event(event_id):
    event = queries.get_event(event_id)
    if event is None:
        abort(404)
    user = current_user()
    is_admin = user["role"] == "admin"
    is_host = user["user_id"] == event["host_id"]
    if not is_admin and not is_host:
        abort(403)
    if not is_admin and event["has_started"]:
        flash("An event that has already started cannot be cancelled.", "warning")
        return redirect(url_for("events.event_detail", event_id=event_id))
    if queries.cancel_event(event_id, user["user_id"], is_admin=is_admin):
        flash("Event cancelled.", "success")
    else:
        flash("This event is already cancelled.", "warning")
    return redirect(url_for("events.event_detail", event_id=event_id))


@bp.post("/events/<int:event_id>/delete")
@admin_required
def delete_event(event_id):
    if queries.delete_event(event_id):
        flash("Event deleted.", "success")
    else:
        flash("Event not found.", "warning")
    return redirect(url_for("events.list_events"))
