"""Form validation for venues and events - Muhammet Böler (FR-09 - FR-11, NFR-04, NFR-05).

Each function returns (values, errors). An empty errors dict means the form is valid.
Database-level CHECK and trigger errors are also mapped back to field messages via constraint_error().
"""

from datetime import datetime
from zoneinfo import ZoneInfo

ISTANBUL = ZoneInfo("Europe/Istanbul")

VENUE_TYPES = [
    ("home", "Home"),
    ("cafe", "Board game café"),
    ("club", "Club room"),
    ("other", "Other"),
]
VENUE_TYPE_KEYS = {k for k, _ in VENUE_TYPES}

EXPERIENCE_LEVELS = [
    ("any", "Any level"),
    ("beginner", "Beginner"),
    ("intermediate", "Intermediate"),
    ("experienced", "Experienced"),
]
EXPERIENCE_LEVEL_KEYS = {k for k, _ in EXPERIENCE_LEVELS}


def _int(form, name, errors, label, low=None, high=None):
    raw = (form.get(name) or "").strip()
    if not raw:
        errors[name] = f"{label} is required."
        return None
    try:
        value = int(raw)
    except ValueError:
        errors[name] = f"{label} must be a whole number."
        return None
    if low is not None and value < low:
        errors[name] = f"{label} must be at least {low}."
    elif high is not None and value > high:
        errors[name] = f"{label} must be at most {high}."
    return value


def _dt(form, name, errors, label):
    raw = (form.get(name) or "").strip()
    if not raw:
        errors[name] = f"{label} is required."
        return None, ""
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        errors[name] = f"{label} must be a valid date and time."
        return None, raw
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ISTANBUL)
    return parsed, raw


def venue_form(form):
    """FR-09 add / edit venue. Returns (values, errors)."""
    errors = {}
    name = (form.get("name") or "").strip()
    venue_type = (form.get("venue_type") or "").strip()
    city = (form.get("city") or "").strip()
    district = (form.get("district") or "").strip()
    address = (form.get("address") or "").strip()
    capacity = _int(form, "capacity", errors, "Capacity", low=2, high=100)

    if not name:
        errors["name"] = "Name is required."
    elif len(name) > 100:
        errors["name"] = "Name can have at most 100 characters."
    if venue_type not in VENUE_TYPE_KEYS:
        errors["venue_type"] = "Choose home, cafe, club or other."
    if not city:
        errors["city"] = "City is required."
    elif len(city) > 50:
        errors["city"] = "City can have at most 50 characters."
    if not district:
        errors["district"] = "District is required."
    elif len(district) > 50:
        errors["district"] = "District can have at most 50 characters."
    if not address:
        errors["address"] = "Address is required."
    elif len(address) > 255:
        errors["address"] = "Address can have at most 255 characters."

    values = {
        "name": name,
        "venue_type": venue_type,
        "city": city,
        "district": district,
        "address": address,
        "capacity": capacity,
    }
    return values, errors


def event_form(form, require_future=True):
    """FR-10 / FR-11 add / edit event. Returns (values, errors)."""
    errors = {}
    title = (form.get("title") or "").strip()
    description = (form.get("description") or "").strip() or None
    venue_id = _int(form, "venue_id", errors, "Venue", low=1)
    start_dt, start_raw = _dt(form, "start_time", errors, "Start time")
    end_dt, end_raw = _dt(form, "end_time", errors, "End time")
    max_players = _int(form, "max_players", errors, "Player limit", low=2, high=30)
    experience_level = (form.get("experience_level") or "any").strip()

    if not title:
        errors["title"] = "Title is required."
    elif len(title) > 100:
        errors["title"] = "Title can have at most 100 characters."
    if experience_level not in EXPERIENCE_LEVEL_KEYS:
        errors["experience_level"] = "Choose any, beginner, intermediate or experienced."
    if start_dt and require_future and start_dt <= datetime.now(ISTANBUL):
        errors["start_time"] = "Start time must be in the future."
    if start_dt and end_dt and end_dt <= start_dt:
        errors["end_time"] = "End time must be after start time."

    values = {
        "title": title,
        "description": description,
        "venue_id": venue_id,
        "start_time": start_dt,
        "end_time": end_dt,
        "start_time_input": start_raw,
        "end_time_input": end_raw,
        "max_players": max_players,
        "experience_level": experience_level,
    }
    return values, errors


def to_datetime_local(value):
    """Format a timezone-aware datetime as YYYY-MM-DDTHH:MM in Europe/Istanbul."""
    if not value:
        return ""
    if value.tzinfo is not None:
        value = value.astimezone(ISTANBUL)
    return value.strftime("%Y-%m-%dT%H:%M")


CONSTRAINT_MESSAGES = {
    "venues_capacity_check": ("capacity", "Capacity must be between 2 and 100."),
    "venues_venue_type_check": ("venue_type", "Choose home, cafe, club or other."),
    "events_max_players_check": ("max_players", "Player limit must be between 2 and 30."),
    "events_experience_level_check": ("experience_level", "Choose any, beginner, intermediate or experienced."),
    "events_time_order": ("end_time", "End time must be after start time."),
}


def constraint_error(error):
    """Map a psycopg2 error (CHECK or capacity trigger) to {field: message}."""
    name = getattr(error.diag, "constraint_name", None)
    if name in CONSTRAINT_MESSAGES:
        field, message = CONSTRAINT_MESSAGES[name]
        return {field: message}
    primary = getattr(error.diag, "message_primary", "") or ""
    if "exceeds the capacity of venue" in primary:
        return {"max_players": f"Player limit exceeds the selected venue's capacity ({primary})."}
    if "cannot be less than the largest scheduled event max_players" in primary:
        return {"capacity": f"Venue capacity is too small for existing scheduled events ({primary})."}
    return {}
