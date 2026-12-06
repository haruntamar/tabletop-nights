"""Registrations, waitlist and event games - Ahmet Arif Akçay (FR-13 - FR-16, Q-06, Q-07).

Routes only. All SQL is in queries.py. Everything that changes data is a POST, a GET never writes.
"""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..auth_helpers import current_user, login_required
from . import queries
from .queries import RegistrationError

bp = Blueprint("registrations", __name__, url_prefix="/events")


def _back(event_id):
    return redirect(url_for("registrations.participants", event_id=event_id))


# ---------------------------------------------------------------------------
# The page: seats, participants, waitlist (Q-06), reliability for the host (Q-07), games
# ---------------------------------------------------------------------------

@bp.route("/<int:event_id>/participants")
def participants(event_id):
    user = current_user()
    user_id = user["user_id"] if user else None

    event = queries.get_event(event_id)
    if event is None:
        abort(404)

    is_host = user_id is not None and user_id == event["host_id"]
    my_reg = queries.my_registration(event_id, user_id) if user_id else None
    open_for_changes = event["status"] == "scheduled" and not event["has_started"]
    copies = queries.my_copies(event_id, user_id) if user_id else []
    can_offer = bool(user and open_for_changes and copies
                     and (is_host or (my_reg and my_reg["status"] == "confirmed")))

    return render_template(
        "registrations/participants.html",
        event=event,
        is_host=is_host,
        my_reg=my_reg,
        open_for_changes=open_for_changes,
        # Only the host sees the past attendance of the participants (Q-07).
        confirmed=queries.reliability(event_id) if is_host else queries.confirmed_participants(event_id),
        waitlist=queries.waitlist(event_id),
        games=queries.event_games(event_id),
        copies=copies,
        can_offer=can_offer,
    )


# ---------------------------------------------------------------------------
# FR-14 register, FR-15 cancel
# ---------------------------------------------------------------------------

@bp.post("/<int:event_id>/register")
@login_required
def register(event_id):
    user = current_user()
    try:
        status, position = queries.register(event_id, user["user_id"])
    except RegistrationError as error:
        flash(str(error), "warning")
    else:
        if status == "confirmed":
            flash("You are registered.", "success")
        else:
            flash(f"The event is full. You are number {position} on the waitlist.", "info")
    return _back(event_id)


@bp.post("/<int:event_id>/cancel")
@login_required
def cancel(event_id):
    user = current_user()
    try:
        queries.cancel(event_id, user["user_id"])
    except RegistrationError as error:
        flash(str(error), "warning")
    else:
        flash("Your registration is cancelled.", "success")
    return _back(event_id)


# ---------------------------------------------------------------------------
# FR-16 host: remove a participant, mark attendance
# ---------------------------------------------------------------------------

@bp.post("/<int:event_id>/participants/<int:user_id>/remove")
@login_required
def remove_participant(event_id, user_id):
    host = current_user()
    try:
        promoted = queries.remove_participant(event_id, host["user_id"], user_id)
    except RegistrationError as error:
        flash(str(error), "warning")
    else:
        flash("Participant removed." + (" The first member on the waitlist now has the seat." if promoted else ""),
              "success")
    return _back(event_id)


@bp.post("/<int:event_id>/participants/<int:user_id>/attendance")
@login_required
def attendance(event_id, user_id):
    host = current_user()
    value = request.form.get("attendance")
    if value not in ("attended", "no_show"):
        flash("Choose attended or no-show.", "warning")
        return _back(event_id)
    try:
        queries.mark_attendance(event_id, host["user_id"], user_id, value)
    except RegistrationError as error:
        flash(str(error), "warning")
    else:
        flash("Attendance saved.", "success")
    return _back(event_id)


# ---------------------------------------------------------------------------
# FR-13 games for the event
# ---------------------------------------------------------------------------

@bp.post("/<int:event_id>/games/offer")
@login_required
def offer_game(event_id):
    user = current_user()
    item_id = request.form.get("item_id", type=int)
    if item_id is None:
        flash("Choose a game to offer.", "warning")
        return _back(event_id)
    try:
        status = queries.offer_game(event_id, user["user_id"], item_id)
    except RegistrationError as error:
        flash(str(error), "warning")
    else:
        flash("Game added to the list." if status == "approved"
              else "Game offered. The host has to approve it.", "success")
    return _back(event_id)


def _decide(event_id, item_id, status, message):
    user = current_user()
    try:
        queries.decide_game(event_id, user["user_id"], item_id, status)
    except RegistrationError as error:
        flash(str(error), "warning")
    else:
        flash(message, "success")
    return _back(event_id)


@bp.post("/<int:event_id>/games/<int:item_id>/approve")
@login_required
def approve_game(event_id, item_id):
    return _decide(event_id, item_id, "approved", "Game approved.")


@bp.post("/<int:event_id>/games/<int:item_id>/reject")
@login_required
def reject_game(event_id, item_id):
    return _decide(event_id, item_id, "rejected", "Game rejected.")


@bp.post("/<int:event_id>/games/<int:item_id>/delete")
@login_required
def remove_game(event_id, item_id):
    user = current_user()
    try:
        queries.remove_game(event_id, user["user_id"], item_id)
    except RegistrationError as error:
        flash(str(error), "warning")
    else:
        flash("Game removed from the list.", "success")
    return _back(event_id)
