# Milestone 3 — Accounts, Admin & Schema (Harun Yahya Tamar)

**Area:** Accounts, authentication, admin management and database schema (`users`, `user_profiles`, `db/schema.sql`)  
**Requirements:** FR-01, FR-02, FR-03, FR-04, NFR-01, NFR-02, NFR-04, NFR-10  
**Complex queries:** Q-01 (admin user overview with hosted/attended/no-show counts and no-show rate), Q-02 (monthly platform activity report)

## Implemented pages and routes

| Route | Method | Feature |
|---|---|---|
| `/auth/register` | GET, POST | Register a new account (`users` + `user_profiles` in one transaction), Werkzeug password hash, field-level validation (FR-01, NFR-01, NFR-04) |
| `/auth/login` | GET, POST | Log in by username or lower-case e-mail, reject suspended accounts, update `last_login_at`, safe `next` redirect; replaces removed `/dev/login-as` (FR-02, NFR-01) |
| `/auth/logout` | GET, POST | Clear session and log out (FR-02) |
| `/auth/profile` | GET, POST | View `users JOIN user_profiles` and edit display name, city, district, experience level and bio (FR-03) |
| `/auth/profile/password` | POST | Change password after verifying the current Werkzeug password hash (FR-03) |
| `/auth/profile/delete` | POST | Confirmed account deletion in one transaction: cancel upcoming hosted events, release upcoming confirmed seats with waitlist promotion, and delete user (FR-03, #88) |
| `/admin/users` | GET | Searchable, paginated (15/page) admin user overview using Q-01; admin-only (`403` otherwise) (FR-04, Q-01) |
| `/admin/users/<user_id>/toggle-active` | POST | Suspend or reactivate a user account; prevents self-suspension (FR-04) |
| `/admin/users/<user_id>/role` | POST | Change user role (`user` / `admin`); prevents self-demotion and validates against DB `CHECK` (FR-04) |
| `/admin/report` | GET | Monthly activity report (new users, events created, plays recorded, average confirmed participants) using Q-02 (FR-04, Q-02) |

## SQL, transactions and security

1. **Database schema (`db/schema.sql`):**
   - Implements all 13 tables with `GENERATED ALWAYS AS IDENTITY` primary keys, `CHECK` / `UNIQUE` constraints (`email = lower(email)`, `char_length(username) >= 3`, role & experience-level enums), secondary indexes, and triggers (`events_capacity_check`, `venues_capacity_check`, `users_preserve_deleted_history`).
   - Anonymous sentinel user (`user_id = 0`, `Deleted User`) with `ON DELETE SET DEFAULT` preserves historical events, venues, past registrations, play sessions and play results (including winners) when an account is deleted (#85).
2. **Atomic registration (`app/auth/queries.py:register_user`):**
   - Inserts into `users` with `RETURNING user_id` and into `user_profiles` in one transaction (`db.commit()` / `db.rollback()`). If the profile insert fails (e.g., `VARCHAR(50)` overflow), the `users` row is rolled back so no orphan account is left behind.
3. **Atomic account deletion with waitlist promotion (`app/auth/queries.py:delete_account`, #88):**
   - Single transaction: (1) sets upcoming hosted events (`start_time > now()`) to `status = 'cancelled'`, (2) locks upcoming scheduled events where the user holds a `confirmed` or `waitlisted` registration (`FOR UPDATE OF e`), deletes those upcoming registrations, and calls `_promote()` from `app/registrations/queries.py` for every freed confirmed seat, (3) runs `DELETE FROM users` so personal rows cascade (`user_profiles`, `collection_items`, `game_reviews`) while historical rows point to `user_id = 0`.
4. **Complex queries (`app/admin/queries.py`, `db/sql/harun_accounts.sql`):**
   - **Q-01:** Pre-aggregates `events` (`host_id`) and `event_registrations` (`COUNT(*) FILTER (WHERE attendance = ...)`) in subqueries before `LEFT JOIN` to prevent row fan-out, excludes the sentinel row (`u.user_id > 0`), uses `NULLIF(..., 0)` to guard against division by zero, and orders `DESC NULLS LAST`.
   - **Q-02:** Four CTEs (`m_users`, `m_events`, `m_plays`, `m_participants`) grouped by `date_trunc('month', ...)` and combined via `FULL OUTER JOIN ... USING (month)` so months with activity in any table are never dropped.
5. **CSRF protection & test coverage (NFR-02, NFR-10):**
   - App-wide session-bound CSRF protection enforced on all state-changing requests (`tests/test_csrf.py`).
   - Automated tests in `tests/test_accounts.py` (registration, rollback, login/logout, suspended rejection, profile/password/delete, waitlist promotion on delete, admin RBAC and self-protection) and manual scenarios FR-01–FR-04 in `docs/test-scenarios.md` (#71).

## AI usage summary

Logged in [`docs/ai-usage/harun.md`](../ai-usage/harun.md):
- **Claude (team draft):** Initial draft of `db/schema.sql` and `db/sql/harun_accounts.sql` (reviewed by Harun).
- **Antigravity (Gemini):** Repo workflow setup, `app/auth/` and `app/admin/` blueprints/templates, `tests/test_accounts.py`, `docs/test-scenarios.md` (FR-01–FR-04), account-deletion waitlist promotion (#88), and this Milestone 3 section (#38).
