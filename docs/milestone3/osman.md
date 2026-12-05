# Milestone 3 report: Osman Nurullah Okutan

Area: game catalog and personal collections. Tables `games`, `categories`, `game_categories`,
`collection_items`. Requirements FR-05 – FR-08, complex query Q-03, and NFR-03 (500 games, search under
1 second) and NFR-04 (form errors next to the field, 360 px layout).

## Pages and routes

Blueprints `catalog` (URL prefix `/games`) and `collection` (`/collection`). Code: `app/catalog/__init__.py`
and `app/collection/__init__.py` (routes), `app/catalog/queries.py` and `app/collection/queries.py` (all
SQL), `app/catalog/forms.py` (form checks), templates in `app/templates/catalog/` and
`app/templates/collection/`, the shared field macro `app/templates/_form_macros.html`.

| Method | URL | Access | What it does | Requirement |
|---|---|---|---|---|
| GET | `/games/` | anyone | Catalog search with name, players, maximum minutes, age and category, 20 games per page | FR-05 · Q-03 |
| GET | `/games/<game_id>` | anyone | Game with categories, rating and play statistics; the owners list only for logged-in users | FR-05, FR-08 |
| GET, POST | `/games/new` | admin | Add a game and its categories in one transaction | FR-06 |
| GET, POST | `/games/<game_id>/edit` | admin | Edit a game and replace its categories in one transaction | FR-06 |
| POST | `/games/<game_id>/delete` | admin | Delete a game; refused while it is owned or was played | FR-06 |
| GET, POST | `/games/categories` | admin | List categories with their number of games; add a category | FR-06 |
| GET, POST | `/games/categories/<category_id>/edit` | admin | Rename a category | FR-06 |
| POST | `/games/categories/<category_id>/delete` | admin | Delete a category; its games stay | FR-06 |
| GET | `/collection/` | logged in | My collection and the form to add a game | FR-07 |
| POST | `/collection/add` | logged in | Add a game to my collection | FR-07 |
| GET, POST | `/collection/<item_id>/edit` | logged in, own item | Change condition and note | FR-07 |
| POST | `/collection/<item_id>/delete` | logged in, own item | Remove my copy | FR-07 |
| GET | `/collection/user/<user_id>` | logged in | Another user's collection | FR-08 |

## Screenshots

Taken from the seeded database.

| Page | Picture |
|---|---|
| Catalog search: 4 players, at most 60 minutes, category Family (Q-03) | ![catalog](screenshots/osman-01-catalog-search.png) |
| Game page as a guest: the owner count, no owner list | ![guest](screenshots/osman-02-game-guest.png) |
| Game page as admin: edit and delete, the owners with district | ![admin](screenshots/osman-03-game-admin.png) |
| Add game: the error is under the wrong field (NFR-04) | ![form](screenshots/osman-04-game-form-errors.png) |
| Categories: adding a name that exists (UNIQUE) | ![categories](screenshots/osman-05-categories-duplicate.png) |
| My collection | ![collection](screenshots/osman-06-my-collection.png) |
| Catalog at 360 px width (NFR-04) | ![phone](screenshots/osman-07-catalog-360px.png) |

## SQL and transactions

All statements are named constants in the two `queries.py` modules; the routes contain no SQL and every
value is a parameter. The same statements run in `psql` from `db/sql/osman_catalog.sql`, which also
shows each constraint refusing a bad row.

### Add or edit a game (FR-06): one transaction

`create_game()` inserts the game with `INSERT ... RETURNING game_id`, then inserts one `game_categories`
row per ticked category, and commits once. `update_game()` updates the game, deletes its category links
and inserts the new ones, also in one transaction. Any error rolls back, so a game is never saved with
half of its categories.

### Delete a game or a category

`collection_items.game_id` and `play_sessions.game_id` are `ON DELETE RESTRICT`: a game that someone owns
or played cannot be deleted, and the page says so (`ForeignKeyViolation`). `game_categories` has
`ON DELETE CASCADE` on both foreign keys: deleting a category removes only its links; the games stay.

### Collections (FR-07)

Every statement on an item has `WHERE item_id = %s AND user_id = <logged-in user>`, so a user can only
read, change or delete his own copies; a foreign id finds no row. `UNIQUE (user_id, game_id)` stops the
same game being listed twice.

### Q-03: catalog search (FR-05)

```sql
LEFT JOIN (SELECT ci.game_id, COUNT(*) AS owner_count      -- active owners only
           FROM collection_items ci JOIN users u ON u.user_id = ci.user_id
           WHERE u.is_active GROUP BY ci.game_id) o ON o.game_id = g.game_id
LEFT JOIN (SELECT game_id, ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS review_count
           FROM game_reviews GROUP BY game_id) r ON r.game_id = g.game_id
WHERE (%(q)s::text IS NULL OR g.name ILIKE '%%' || %(q)s::text || '%%')
  AND ...                                                  -- players, minutes, age, category (EXISTS)
ORDER BY owner_count DESC, g.name
LIMIT %(limit)s OFFSET %(offset)s
```

- Owner count and rating are grouped in subqueries before the join. Joining both child tables directly
  would multiply the rows (owners × reviews) and give wrong counts.
- A `NULL` parameter switches a filter off, so one statement serves every combination of filters.
- `COUNT(*) OVER ()` gives the number of matches for the page count in the same round trip.
- The owner count counts active users only, the same rule as the owners list (issue #19).

## Changes after the TA meeting (4 December)

| Note from the meeting | What changed |
|---|---|
| `ILIKE '%text%'` cannot use a B-tree index; use pg_trgm | `CREATE EXTENSION pg_trgm` and `idx_games_name_trgm ON games USING gin (name gin_trgm_ops)` instead of the B-tree `idx_games_name`. `EXPLAIN` shows a Bitmap Index Scan on it for `name ILIKE '%icket%'` (the demo is at the end of `db/sql/osman_catalog.sql`) |
| The TA will try extra cases | Every form field is checked on the server with a message under the field; constraint names are turned into messages; two games with the same name and no year are now duplicates (`UNIQUE NULLS NOT DISTINCT`) |
| CSRF protection on forms | Harun's part (issue #15). The catalog and collection forms are plain POST forms, so they only need the token field added when his protection is merged |

## Non-functional requirements I am responsible for

| Requirement | State |
|---|---|
| NFR-03: 500 games, search under 1 second, indexes | Done. `db/data/games.csv` has 519 real games with 1 – 3 categories each. `EXPLAIN ANALYZE` of Q-03 on the full data: 1.5 ms without filters, 1.9 ms with all five filters, 1.9 ms for the last page (planning about 1 ms) |
| NFR-04: errors next to the field, 360 px | Done. `_form_macros.html` has `input`, `textarea`, `error` and `invalid`; a route passes `errors = {field: message}` and renders the same page again with the typed values. All catalog and collection forms use it. At 360 px no page of my area is wider than the screen; the wide tables scroll inside their box |

How another member uses the macro:

```jinja
{% from "_form_macros.html" import input, error, invalid %}
{{ input("name", "Name", values.name, errors, col="col-md-6", attrs='required maxlength="50"') }}
<select name="venue_id" class="form-select{{ invalid(errors, 'venue_id') }}">...</select>
{{ error(errors, 'venue_id') }}
```

## Tests

`tests/test_catalog.py` (10 tests): Q-03 owner count equals the active owners, middle-of-name search,
guests cannot open a collection or see owners, category add / duplicate / rename / delete with the game
kept, admin-only category page, field errors on the game form, a duplicate game without a year, a
duplicate collection item and an unknown condition. The test scenarios FR-05 – FR-08 in
`docs/test-scenarios.md` are updated for these pages.

## AI usage

From [`docs/ai-usage/osman.md`](../ai-usage/osman.md).

| Week | Tool | Input tokens | Output tokens | Total |
|---|---|---:|---:|---:|
| 30 Nov – 6 Dec 2026 | Claude Code (Opus 5.5) | 57,709,966 | 337,803 | 58,047,769 |

Of the input tokens, 56,686,324 are cache reads: the conversation is read again at every step, so the
number measures the length of the sessions, not new text. Counted once per message from the local session
logs up to 5 December 2026, 13:58 UTC.

What the tool produced in my area: the catalog and collection blueprints, the form checks and the field
macro, the category pages, the 401 added games of the catalog, the tests, the SQL file and this section.
Before that, in the first week, the schema, the seed script, the Flask skeleton and the repository setup
that the team then reviewed and divided.

### My own part in this work

- I took the notes in the TA meeting and asked for the open issues of my area and the meeting's changes
  that touch it to be finished in one pass; the work was done on my branch `part/catalog-osman`.
- I decided that the schema changes (pg_trgm, `NULLS NOT DISTINCT`) go into my pull request with Harun as
  reviewer, because `db/schema.sql` is his file, and that I push and open the pull request myself.
- The tool checked the pages in a browser (also at 360 px), ran `db/sql/osman_catalog.sql` and all tests
  before the commit; I review the pull request before it is merged.
- The game data are real titles; the attributes (year, players, minutes, age) were written from the
  tool's knowledge and not checked one by one against BoardGameGeek, so a value can be slightly off.
