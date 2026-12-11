"""Data access for registrations, the waitlist and event games - Ahmet Arif Akçay (FR-13 - FR-16, Q-06, Q-07).

Tables written: event_registrations, event_games.
Tables read:    events, venues, collection_items, games, user_profiles.

All SQL of the registrations blueprint is in this file (NFR-09). The route functions in __init__.py call
these functions and never contain SQL. Every value is passed as a parameter. The statements are the ones
of db/sql/ahmet_registrations.sql, with the psql variables (:ev, :newcomer) replaced by parameters.
"""

import psycopg2.errors

from ..db import execute, get_db, query_all, query_one


class RegistrationError(Exception):
    """An action was refused because a rule was broken. The message is shown to the user."""


# ---------------------------------------------------------------------------
# Reading: the event page
# ---------------------------------------------------------------------------

EVENT_SQL = """
SELECT e.event_id, e.title, e.description, e.start_time, e.end_time, e.status, e.max_players, e.host_id,
       v.name AS venue, v.district, hp.display_name AS host_name,
       e.start_time <= now() AS has_started,
       COUNT(r.user_id) FILTER (WHERE r.status = 'confirmed')  AS confirmed,
       COUNT(r.user_id) FILTER (WHERE r.status = 'waitlisted') AS waitlisted
FROM events e
JOIN venues v ON v.venue_id = e.venue_id
LEFT JOIN user_profiles hp ON hp.user_id = e.host_id
LEFT JOIN event_registrations r ON r.event_id = e.event_id
WHERE e.event_id = %s
GROUP BY e.event_id, v.venue_id, hp.user_id
"""

MY_REGISTRATION_SQL = "SELECT status, attendance FROM event_registrations WHERE event_id = %s AND user_id = %s"

# Everybody sees who is confirmed.
CONFIRMED_SQL = """
SELECT r.user_id, p.display_name, r.attendance
FROM event_registrations r
JOIN user_profiles p ON p.user_id = r.user_id
WHERE r.event_id = %s AND r.status = 'confirmed'
ORDER BY r.registered_at, p.display_name
"""

# Q-06: waitlist with positions (computed from registered_at, never stored).
WAITLIST_SQL = """
SELECT r.user_id, p.display_name, r.status, r.registered_at,
       ROW_NUMBER() OVER (PARTITION BY r.event_id ORDER BY r.registered_at) AS waitlist_position
FROM event_registrations r
JOIN user_profiles p ON p.user_id = r.user_id
WHERE r.event_id = %s AND r.status = 'waitlisted'
ORDER BY waitlist_position
"""

# Q-07: participant reliability list for the host (self-join on event_registrations).
# r = the confirmed participants of this event, h = the same users' registrations at other events.
RELIABILITY_SQL = """
SELECT r.user_id, p.display_name, r.attendance,
       COUNT(h.event_id) FILTER (WHERE h.attendance = 'attended') AS attended_before,
       COUNT(h.event_id) FILTER (WHERE h.attendance = 'no_show')  AS no_shows_before,
       ROUND(100.0 * COUNT(h.event_id) FILTER (WHERE h.attendance = 'no_show')
             / NULLIF(COUNT(h.attendance), 0), 1)                  AS no_show_rate_pct
FROM event_registrations r
JOIN user_profiles p ON p.user_id = r.user_id
LEFT JOIN event_registrations h ON h.user_id = r.user_id AND h.event_id <> r.event_id
WHERE r.event_id = %s AND r.status = 'confirmed'
GROUP BY r.user_id, p.display_name, r.attendance
ORDER BY no_shows_before DESC, attended_before DESC, p.display_name
"""

EVENT_GAMES_SQL = """
SELECT eg.item_id, eg.status, g.name AS game, ci.user_id AS owner_id, p.display_name AS owner_name
FROM event_games eg
JOIN collection_items ci ON ci.item_id = eg.item_id
JOIN games g             ON g.game_id = ci.game_id
JOIN user_profiles p     ON p.user_id = ci.user_id
WHERE eg.event_id = %s
ORDER BY CASE eg.status WHEN 'approved' THEN 1 WHEN 'pending' THEN 2 ELSE 3 END, g.name
"""

# The copies of this user that are not offered for the event yet.
MY_COPIES_SQL = """
SELECT ci.item_id, g.name
FROM collection_items ci
JOIN games g ON g.game_id = ci.game_id
WHERE ci.user_id = %s
  AND NOT EXISTS (SELECT 1 FROM event_games eg WHERE eg.event_id = %s AND eg.item_id = ci.item_id)
ORDER BY g.name
"""


def get_event(event_id):
    return query_one(EVENT_SQL, (event_id,))


def my_registration(event_id, user_id):
    return query_one(MY_REGISTRATION_SQL, (event_id, user_id))


def confirmed_participants(event_id):
    return query_all(CONFIRMED_SQL, (event_id,))


def waitlist(event_id):
    """Q-06."""
    return query_all(WAITLIST_SQL, (event_id,))


def reliability(event_id):
    """Q-07."""
    return query_all(RELIABILITY_SQL, (event_id,))


def event_games(event_id):
    return query_all(EVENT_GAMES_SQL, (event_id,))


def my_copies(event_id, user_id):
    return query_all(MY_COPIES_SQL, (user_id, event_id))


# ---------------------------------------------------------------------------
# FR-14 register, FR-15 cancel and promote, FR-16 remove a participant
# ---------------------------------------------------------------------------

# Locking the event row makes "count the confirmed seats, then insert" one step per event (NFR-07).
LOCK_EVENT_SQL = """
SELECT event_id, host_id, start_time <= now() AS has_started, status
FROM events WHERE event_id = %s FOR UPDATE
"""

CURRENT_STATUS_SQL = "SELECT status FROM event_registrations WHERE event_id = %s AND user_id = %s"

# confirmed while a seat is free, otherwise waitlisted. The WHERE refuses cancelled and past events.
# ON CONFLICT re-activates an earlier cancelled registration (the user joins the end of the queue).
REGISTER_SQL = """
INSERT INTO event_registrations (event_id, user_id, status)
SELECT e.event_id, %(user_id)s::int,
       CASE WHEN (SELECT COUNT(*) FROM event_registrations r
                  WHERE r.event_id = e.event_id AND r.status = 'confirmed') < e.max_players
            THEN 'confirmed' ELSE 'waitlisted' END
FROM events e
WHERE e.event_id = %(event_id)s AND e.status = 'scheduled' AND e.start_time > now()
ON CONFLICT (event_id, user_id) DO UPDATE
    SET status = EXCLUDED.status, registered_at = now(), updated_at = now(), attendance = NULL
    WHERE event_registrations.status = 'cancelled'
RETURNING event_id, user_id, status
"""

POSITION_SQL = """
SELECT waitlist_position FROM (
    SELECT r.user_id,
           ROW_NUMBER() OVER (PARTITION BY r.event_id ORDER BY r.registered_at) AS waitlist_position
    FROM event_registrations r
    WHERE r.event_id = %s AND r.status = 'waitlisted') w
WHERE w.user_id = %s
"""

# Cancelling keeps the row (history); only a host removing a participant deletes it.
CANCEL_SQL = """
UPDATE event_registrations SET status = 'cancelled', attendance = NULL, updated_at = now()
WHERE event_id = %s AND user_id = %s
"""

# Promote the earliest waitlisted user. Runs in the same transaction as the cancel / removal (NFR-08).
PROMOTE_SQL = """
UPDATE event_registrations SET status = 'confirmed', updated_at = now()
WHERE (event_id, user_id) = (
    SELECT event_id, user_id FROM event_registrations
    WHERE event_id = %s AND status = 'waitlisted'
    ORDER BY registered_at
    LIMIT 1
    FOR UPDATE)
RETURNING user_id
"""

REMOVE_SQL = "DELETE FROM event_registrations WHERE event_id = %s AND user_id = %s"


def _promote(cur, event_id):
    """Confirm the first waitlisted user. Returns his user_id, or None if nobody was waiting."""
    cur.execute(PROMOTE_SQL, (event_id,))
    row = cur.fetchone()
    return row[0] if row else None


# Used when an account is deleted (#88). Takes the user out of every upcoming game night in one transaction.
RELEASE_LOCK_SQL = """
SELECT e.event_id FROM events e
WHERE e.status = 'scheduled' AND e.start_time > now()
  AND EXISTS (SELECT 1 FROM event_registrations r
              WHERE r.event_id = e.event_id AND r.user_id = %s AND r.status IN ('confirmed', 'waitlisted'))
ORDER BY e.event_id
FOR UPDATE OF e
"""

RELEASE_STATUS_SQL = """
SELECT event_id, status FROM event_registrations
WHERE user_id = %s AND status IN ('confirmed', 'waitlisted') AND event_id = ANY(%s)
"""

RELEASE_SQL = """
UPDATE event_registrations SET status = 'cancelled', attendance = NULL, updated_at = now()
WHERE user_id = %s AND status IN ('confirmed', 'waitlisted') AND event_id = ANY(%s)
"""

RELEASE_GAMES_SQL = """
DELETE FROM event_games eg
USING collection_items ci
WHERE ci.item_id = eg.item_id AND ci.user_id = %s AND eg.event_id = ANY(%s)
"""


def release_seats(user_id):
    """Cancel the user's confirmed and waitlisted registrations at upcoming game nights, withdraw his
    game offers there, and promote the first waitlisted member for every seat he held.

    Does not commit: the caller (delete_account) commits or rolls back. Call it after the user's own
    hosted events are cancelled, so they are skipped. Returns the user ids that were promoted.
    """
    with get_db().cursor() as cur:
        cur.execute(RELEASE_LOCK_SQL, (user_id,))
        event_ids = [row[0] for row in cur.fetchall()]
        if not event_ids:
            return []
        cur.execute(RELEASE_STATUS_SQL, (user_id, event_ids))
        had_seat = [event_id for event_id, status in cur.fetchall() if status == "confirmed"]
        cur.execute(RELEASE_SQL, (user_id, event_ids))
        cur.execute(RELEASE_GAMES_SQL, (user_id, event_ids))
        promoted = [_promote(cur, event_id) for event_id in had_seat]
    return [u for u in promoted if u is not None]


def register(event_id, user_id):
    """FR-14. One transaction: lock the event, count the confirmed seats, insert.

    Returns (status, position): 'confirmed' with position None, or 'waitlisted' with the queue position.
    Raises RegistrationError if the user is registered already or the event is cancelled or started.
    """
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(LOCK_EVENT_SQL, (event_id,))
            if cur.fetchone() is None:
                raise RegistrationError("This game night does not exist.")
            cur.execute(CURRENT_STATUS_SQL, (event_id, user_id))
            current = cur.fetchone()
            if current is not None and current[0] != "cancelled":
                raise RegistrationError("You are already registered for this game night.")
            cur.execute(REGISTER_SQL, {"event_id": event_id, "user_id": user_id})
            row = cur.fetchone()
            if row is None:
                raise RegistrationError("This game night is cancelled or has already started.")
            status, position = row[2], None
            if status == "waitlisted":
                cur.execute(POSITION_SQL, (event_id, user_id))
                position = cur.fetchone()[0]
        db.commit()
        return status, position
    except Exception:
        db.rollback()
        raise


def cancel(event_id, user_id):
    """FR-15. One transaction: set the registration to cancelled, then promote the first waitlisted user.

    Returns the user_id of the promoted user, or None (nobody was promoted).
    """
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(LOCK_EVENT_SQL, (event_id,))
            event = cur.fetchone()
            if event is None:
                raise RegistrationError("This game night does not exist.")
            _, host_id, has_started, event_status = event
            if host_id == user_id:
                raise RegistrationError("The host cannot cancel the registration. Cancel the game night instead.")
            if has_started:
                raise RegistrationError("The game night has already started, so the registration cannot be cancelled.")
            cur.execute(CURRENT_STATUS_SQL, (event_id, user_id))
            current = cur.fetchone()
            if current is None or current[0] == "cancelled":
                raise RegistrationError("You have no active registration for this game night.")
            cur.execute(CANCEL_SQL, (event_id, user_id))
            promoted = _promote(cur, event_id) if current[0] == "confirmed" and event_status == "scheduled" else None
        db.commit()
        return promoted
    except Exception:
        db.rollback()
        raise


def remove_participant(event_id, host_user_id, target_user_id):
    """FR-16. The host deletes a registration before the event; a freed seat is given to the first in the queue.

    Returns the user_id of the promoted user, or None.
    """
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(LOCK_EVENT_SQL, (event_id,))
            event = cur.fetchone()
            if event is None:
                raise RegistrationError("This game night does not exist.")
            _, host_id, has_started, event_status = event
            if host_id != host_user_id:
                raise RegistrationError("Only the host can remove participants.")
            if has_started:
                raise RegistrationError("The game night has already started, so participants cannot be removed.")
            if target_user_id == host_id:
                raise RegistrationError("The host cannot be removed from his own game night.")
            cur.execute(CURRENT_STATUS_SQL, (event_id, target_user_id))
            current = cur.fetchone()
            if current is None:
                raise RegistrationError("This member is not registered for the game night.")
            cur.execute(REMOVE_SQL, (event_id, target_user_id))
            promoted = _promote(cur, event_id) if current[0] == "confirmed" and event_status == "scheduled" else None
        db.commit()
        return promoted
    except Exception:
        db.rollback()
        raise


# Attendance only for a confirmed registration (CHECK event_registrations_attendance_confirmed),
# only by the host, and only once the game night has started.
ATTENDANCE_SQL = """
UPDATE event_registrations r
SET attendance = %(attendance)s, updated_at = now()
FROM events e
WHERE e.event_id = r.event_id AND r.event_id = %(event_id)s AND r.user_id = %(target)s
  AND r.status = 'confirmed' AND e.host_id = %(user_id)s AND e.start_time <= now()
RETURNING r.user_id
"""


def mark_attendance(event_id, host_user_id, target_user_id, attendance):
    """FR-16. attendance is 'attended' or 'no_show'."""
    row = execute(ATTENDANCE_SQL, {"event_id": event_id, "user_id": host_user_id,
                                   "target": target_user_id, "attendance": attendance}, returning=True)
    if row is None:
        raise RegistrationError("The host can mark attendance only for confirmed participants, "
                                "and only after the game night has started.")


# ---------------------------------------------------------------------------
# FR-13: games for an event
# ---------------------------------------------------------------------------

# Only the owner of the copy, and only if he is the host or a confirmed participant, before the start.
# The host's own copies are approved at once; an attendee's copy waits for the host (pending).
OFFER_SQL = """
INSERT INTO event_games (event_id, item_id, status)
SELECT e.event_id, ci.item_id,
       CASE WHEN e.host_id = ci.user_id THEN 'approved' ELSE 'pending' END
FROM events e
JOIN collection_items ci ON ci.item_id = %(item_id)s AND ci.user_id = %(user_id)s
WHERE e.event_id = %(event_id)s AND e.status = 'scheduled' AND e.start_time > now()
  AND (e.host_id = ci.user_id
       OR EXISTS (SELECT 1 FROM event_registrations r
                  WHERE r.event_id = e.event_id AND r.user_id = ci.user_id AND r.status = 'confirmed'))
RETURNING status
"""

# Only the host decides, and only before the game night starts.
DECIDE_SQL = """
UPDATE event_games eg SET status = %(status)s
FROM events e
WHERE e.event_id = eg.event_id AND eg.event_id = %(event_id)s AND eg.item_id = %(item_id)s
  AND e.host_id = %(user_id)s AND e.start_time > now()
RETURNING eg.item_id
"""

# The host or the owner of the copy can take an offer back, before the game night starts.
REMOVE_GAME_SQL = """
DELETE FROM event_games AS eg
USING events e, collection_items ci
WHERE e.event_id = eg.event_id AND ci.item_id = eg.item_id
  AND eg.event_id = %(event_id)s AND eg.item_id = %(item_id)s
  AND e.start_time > now() AND (e.host_id = %(user_id)s OR ci.user_id = %(user_id)s)
RETURNING eg.item_id
"""


def offer_game(event_id, user_id, item_id):
    """FR-13 create. Returns the new status: 'approved' for the host's copy, otherwise 'pending'."""
    try:
        row = execute(OFFER_SQL, {"event_id": event_id, "user_id": user_id, "item_id": item_id},
                      returning=True)
    except psycopg2.errors.UniqueViolation:  # PRIMARY KEY (event_id, item_id)
        raise RegistrationError("This copy is already offered for the game night.")
    if row is None:
        raise RegistrationError("You can offer only your own copies, as the host or a confirmed participant, "
                                "before the game night starts.")
    return row["status"]


def decide_game(event_id, user_id, item_id, status):
    """FR-13 update. status is 'approved' or 'rejected'."""
    row = execute(DECIDE_SQL, {"event_id": event_id, "user_id": user_id, "item_id": item_id,
                               "status": status}, returning=True)
    if row is None:
        raise RegistrationError("Only the host can approve or reject games, before the game night starts.")


def remove_game(event_id, user_id, item_id):
    """FR-13 delete."""
    row = execute(REMOVE_GAME_SQL, {"event_id": event_id, "user_id": user_id, "item_id": item_id},
                  returning=True)
    if row is None:
        raise RegistrationError("Only the host or the owner of the copy can take it off the list, "
                                "before the game night starts.")
