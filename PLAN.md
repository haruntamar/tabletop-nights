# Progress and Milestone 3 work plan

Milestone 3 deadline: **11 December 2026, 23:59** · Milestone 4 (demo, documentation): 22 December 2026.

## Done (TA meeting, week of 30 Nov – 4 Dec)

Implementation started on 3 December 2026; until then the repository held the Milestone 1 and 2 documents.

| Item | Where |
|---|---|
| All 13 tables of the Milestone 2 schema with PKs, FKs (ON DELETE rules), CHECK / UNIQUE constraints, indexes | `db/schema.sql` |
| Cross-table rule max_players ≤ venue capacity as a trigger | `db/schema.sql` |
| Consistent sample data: 100 users, 118 real games, 20 categories, ~1,200 collection items, 50 venues, 200 events, ~2,000 registrations, ~600 event games, ~400 play sessions, ~1,300 results, ~320 reviews | `db/seed.py` |
| Running Flask application connected to PostgreSQL, raw SQL through psycopg2 | `app/`, `run.py` |
| CRUD operations in raw SQL for every member's tables | `sql/*.sql` |
| Complex queries Q-01 – Q-09 in SQL | `sql/*.sql` |
| Flask pages: home (database status, next events), game catalog with search (Q-03), game detail with owners (FR-08), admin game CRUD (FR-06), personal collection CRUD (FR-07) | `app/catalog`, `app/collection` |

Data consistency was checked with SQL: no event over its player limit, game copies only from the host or
confirmed participants, results only for attendees, reviews only for played games, exactly one winner per
play session, player counts within each game's range.

## Remaining work for Milestone 3

Each member adds a Flask blueprint for his feature area and connects his SQL to routes and Jinja templates.
The shared parts (`app/db.py`, `app/templates/base.html`, `app/auth_helpers.py`) are reused.

| Member | Blueprint / pages | Target date |
|---|---|---|
| Harun Yahya Tamar | `auth`: register (users + profile in one transaction), login / logout with password hash, profile view / edit, change password, delete account; `admin`: user list (Q-01), suspend / role, monthly report (Q-02). Replaces the temporary `/dev/login-as`. | 6 Dec |
| Osman Nurullah Okutan | Category management page (admin), catalog pagination polish, extend the game CSV towards 500 titles, help with the report | 8 Dec |
| Muhammet Böler | `events`: venue list / create / edit / delete, create event (with host registration), edit / cancel, upcoming events with filters and free seats (Q-04), venue popularity (Q-05) | 8 Dec |
| Ahmet Arif Akçay | `registrations`: register / cancel with waitlist promotion (FOR UPDATE transaction), waitlist positions (Q-06), host participant list with reliability (Q-07), attendance, offering / approving games for an event | 9 Dec |
| Efe Bekteş | `plays`: record a play with players and scores, edit / delete, game statistics (Q-08), personal dashboard (Q-09), reviews (write / edit / delete) | 9 Dec |
| Everyone | Screenshots, route list and own contribution section for the Milestone 3 report; final check | 10 Dec |

Order of work: login (Harun) first, because the other pages use the logged-in user; until then the
temporary development login is used. Events (Muhammet) come before registrations and plays, since those
pages link from the event page.
