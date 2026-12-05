"""Form checks for the catalog and collection pages - Osman Nurullah Okutan (NFR-04).

Each function returns the cleaned values and a dict {field name: message}. An empty dict means the
form is valid. The rules repeat the CHECK / UNIQUE constraints of db/schema.sql, so the user sees the
message next to the field before the database is asked. If the database still refuses a row (for
example a duplicate name), constraint_error() turns the constraint name into a field message.
"""

CONDITIONS = ["new", "good", "worn"]          # same list as app/collection/queries.py and the CHECK


def _int(form, name, errors, label, required=True, low=None, high=None):
    raw = (form.get(name) or "").strip()
    if not raw:
        if required:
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


def game_form(form):
    """FR-06 add / edit game. Returns (values, category_ids, errors)."""
    errors = {}
    name = (form.get("name") or "").strip()
    if not name:
        errors["name"] = "Name is required."
    elif len(name) > 150:
        errors["name"] = "Name can have at most 150 characters."
    values = {
        "name": name,
        "publication_year": _int(form, "publication_year", errors, "Year", required=False, low=1800, high=2100),
        "min_players": _int(form, "min_players", errors, "Min players", low=1, high=100),
        "max_players": _int(form, "max_players", errors, "Max players", low=1, high=100),
        "min_playtime": _int(form, "min_playtime", errors, "Min minutes", low=1, high=10000),
        "max_playtime": _int(form, "max_playtime", errors, "Max minutes", low=1, high=10000),
        "min_age": _int(form, "min_age", errors, "Minimum age", required=False, low=0, high=21) or 0,
        "description": (form.get("description") or "").strip() or None,
    }
    # games_players_range / games_playtime_range
    if "min_players" not in errors and "max_players" not in errors and values["max_players"] < values["min_players"]:
        errors["max_players"] = "Max players cannot be less than min players."
    if "min_playtime" not in errors and "max_playtime" not in errors and values["max_playtime"] < values["min_playtime"]:
        errors["max_playtime"] = "Max minutes cannot be less than min minutes."
    category_ids = []
    for raw in form.getlist("categories"):
        if raw.isdigit():
            category_ids.append(int(raw))
        else:
            errors["categories"] = "Unknown category."
    return values, category_ids, errors


def category_form(form):
    """FR-06 add / rename category. Returns (name, description, errors)."""
    errors = {}
    name = (form.get("name") or "").strip()
    description = (form.get("description") or "").strip() or None
    if not name:
        errors["name"] = "Name is required."
    elif len(name) > 50:
        errors["name"] = "Name can have at most 50 characters."
    if description and len(description) > 255:
        errors["description"] = "Description can have at most 255 characters."
    return name, description, errors


def item_form(form, need_game=False):
    """FR-07 add / edit collection item. Returns (values, errors)."""
    errors = {}
    values = {"condition": form.get("condition") or "good",
              "note": (form.get("note") or "").strip() or None}
    if values["condition"] not in CONDITIONS:
        errors["condition"] = "Choose new, good or worn."
    if values["note"] and len(values["note"]) > 255:
        errors["note"] = "Note can have at most 255 characters."
    if need_game:
        values["game_id"] = _int(form, "game_id", errors, "Game", low=1)
    return values, errors


# Constraint name in db/schema.sql -> (form field, message)
CONSTRAINT_MESSAGES = {
    "games_name_year_uq": ("name", "A game with this name and year is already in the catalog."),
    "games_players_range": ("max_players", "Max players cannot be less than min players."),
    "games_playtime_range": ("max_playtime", "Max minutes cannot be less than min minutes."),
    "categories_name_key": ("name", "A category with this name already exists."),
    "collection_items_user_game_uq": ("game_id", "This game is already in your collection."),
}


def constraint_error(error):
    """psycopg2 error -> {field: message}; {} if the constraint has no field message."""
    name = getattr(error.diag, "constraint_name", None)
    if name in CONSTRAINT_MESSAGES:
        field, message = CONSTRAINT_MESSAGES[name]
        return {field: message}
    return {}
