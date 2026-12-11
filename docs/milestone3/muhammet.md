# Milestone 3 — Venues and Events (Muhammet Böler)

**Area:** Venues and game nights (`venues`, `events`)  
**Requirements:** FR-09, FR-10, FR-11, FR-12, NFR-02, NFR-05, NFR-06  
**Complex queries:** Q-04 (upcoming events with filters and free seats), Q-05 (venue popularity in the last 90 days)

## Implemented pages and routes

| Route | Method | Feature |
|---|---|---|
| `/venues/` | GET | List all venues with type, district, address, capacity and scheduled event count (FR-09) |
| `/venues/popular` | GET | Top 15 venues by average fill rate over the last 90 days (Q-05) |
| `/venues/new` | GET, POST | Add a new venue with validation and DB `CHECK` constraints (FR-09) |
| `/venues/<venue_id>/edit` | GET, POST | Edit a venue (creator, or admin if creator was deleted / `created_by = 0`); capacity floor enforced in app and DB trigger (FR-09) |
| `/venues/<venue_id>/delete` | POST | Delete a venue (creator or admin); blocked by `ON DELETE RESTRICT` if events reference it (FR-09) |
| `/events/` | GET | Upcoming events with pagination (20/page) and optional filters: date range, district, experience level, planned game, status (`scheduled` / `cancelled` / `all`), and only free seats (FR-12, Q-04, NFR-06) |
| `/events/new` | GET, POST | Create an event and insert the host's confirmed registration in a single transaction (FR-10) |
| `/events/<event_id>` | GET | Event detail page with seats, waitlist count, planned games, and links to participants & plays |
| `/events/<event_id>/edit` | GET, POST | Edit an upcoming scheduled event (host before start, or admin) (FR-11) |
| `/events/<event_id>/cancel-event` | POST | Cancel an event (`status = 'cancelled'`, registrations preserved) (FR-11) |
| `/events/<event_id>/delete` | POST | Admin-only permanent delete (`ON DELETE CASCADE`) (FR-11) |

## Milestone 3 schema, security and query refinements

1. **Two-way capacity trigger (`db/schema.sql`):**
   - `events_capacity_check` (`BEFORE INSERT OR UPDATE OF max_players, venue_id ON events`) ensures `events.max_players <= venues.capacity`.
   - `venues_capacity_check` (`BEFORE UPDATE OF capacity ON venues`) enforces the reverse direction: a venue's capacity cannot be lowered below the largest `max_players` of any scheduled event at that venue.
2. **Anonymous sentinel user & `ON DELETE SET DEFAULT` (`db/schema.sql`):**
   - A disabled sentinel user (`user_id = 0`, `username = 'deleted_user'`, `display_name = 'Deleted User'`) is created in `db/schema.sql`.
   - `venues.created_by`, `events.host_id`, `event_registrations.user_id`, `play_sessions.recorded_by`, and `play_results.user_id` use `DEFAULT 0 ... ON DELETE SET DEFAULT` so deleting a user preserves event/venue ownership, registrations, and play results (including winners) without `NULL`s.
   - `users_preserve_deleted_history` (`BEFORE DELETE ON users`) protects `user_id = 0` from deletion and prevents composite primary key collisions if multiple deleted users shared an event or play session.
3. **CSRF protection on all forms (`app/__init__.py`, all templates, `tests/test_csrf.py`):**
   - Session-bound CSRF tokens (`secrets.token_hex(32)` verified with `hmac.compare_digest` in `@app.before_request`) are enforced on every state-changing request (`POST`, `PUT`, `PATCH`, `DELETE`), with hidden `csrf_token` inputs in all 34 POST forms (NFR-02).
4. **Event `status` conditions and status filter:**
   - Added `Status` filter (`scheduled` / `cancelled` / `all`) on `/events/` (Q-04) and `db/sql/muhammet_events.sql`.
   - Added `status = 'scheduled'` conditions across venue event counts (`LIST_VENUES_SQL`), event edit/cancel queries, admin overview/monthly report (Q-01/Q-02), and registration attendance/game moderation queries.
5. **Trigram index (`pg_trgm`):**
   - Confirmed `CREATE EXTENSION IF NOT EXISTS pg_trgm` and GIN index `idx_games_name_trgm` on `games(name gin_trgm_ops)` for substring `ILIKE '%text%'` searches.
