# Progress and work plan

Milestone 3 deadline: **11 December 2026, 23:59** · Milestone 4 (demo, documentation): 22 December 2026.

## How the work is tracked

- Every task below is a GitHub issue, assigned to its owner, with an `area:` and a `type:` label and a
  milestone (`Milestone 3`, `Milestone 4`). The issue lists where the task comes from (Milestone 1 or 2
  report) and what "done" means.
- The issues are on the [project board](https://github.com/users/haruntamar/projects/1) (Todo → In Progress → Done). New issues
  and pull requests are added to it automatically.
- A pull request that finishes a task has `Closes #<issue>` in its description. When it is merged into
  `main`, GitHub closes the issue and the board moves it to Done.
- New work or a bug found later: open an issue first (template: *Task*), then the branch and the PR.

## Done (TA meeting, week of 30 Nov – 4 Dec)

Implementation started on 3 December 2026; until then the repository held the Milestone 1 and 2 documents.

| Item | Where |
|---|---|
| All 13 tables of the Milestone 2 schema with PKs, FKs (ON DELETE rules), CHECK / UNIQUE constraints, the 8 planned indexes | `db/schema.sql` |
| Event rules enforced in the database (NFR-05): player limit 2–30, max_players ≤ venue capacity (trigger), end after start, one registration per user and event | `db/schema.sql` |
| Consistent sample data, fixed random seed, one command (NFR-09): 100 users (3 admins, 4 suspended), 519 real games, 20 categories, 1,142 collection items, 50 venues, 200 events, 1,965 registrations, 626 event games, 539 play sessions, 1,945 results, 416 reviews | `db/seed.py` |
| Running Flask application connected to PostgreSQL, raw parameterized SQL through psycopg2; times shown in Europe/Istanbul | `app/` (start with `python -m app`) |
| CRUD operations in raw SQL for every member's tables | `db/sql/*.sql` |
| Complex queries Q-01 – Q-09 in SQL | `db/sql/*.sql` |
| Flask pages: home (database status, next events), game catalog with search and pagination (Q-03, FR-05), game detail with owners and play statistics (FR-08, FR-19), admin game CRUD (FR-06), personal collection CRUD (FR-07) | `app/catalog`, `app/collection` |
| Flask pages of the plays area: record, edit and delete a play in one transaction (FR-17), personal dashboard (FR-18, Q-09), most played games and game statistics (FR-19, Q-08), reviews with admin removal (FR-20) | `app/plays` |
| SQL of every blueprint in a `queries.py` module, routes without SQL (NFR-09) | `app/*/queries.py` |
| Tests on the seeded database: smoke tests, the plays area, and the SQL of the test scenarios | `tests/` |
| Documentation: README, pages on architecture, schema, queries, routes and workflow, test scenarios for FR-01 – FR-20 (twelve as drafts for pages that are not built yet), citation file | `README.md`, `docs/`, `CITATION.cff` |
| Team workflow: branches and pull requests, CODEOWNERS, PR template, AI usage log, CI that loads the schema and seed and runs every member's SQL file and the tests | `.github/`, `docs/ai-usage/` |

Data consistency was checked with SQL: no event over its player limit, game copies only from the host or
confirmed participants, results only for attendees, reviews only for played games, exactly one winner per
play session, player counts within each game's range.

## Done (5 – 7 December)

| Item | Where |
|---|---|
| Category management, a catalog of 519 real games, guest visibility, errors next to the field, the 360 px layout and the trigram index for the name search (#68) | `app/catalog`, `app/collection`, `db/` |
| The wording, glossary and squircle pass of the interface (#74), every screenshot in the README (#76) | `app/templates`, `app/static`, `README.md` |
| Registrations pages: seats and waitlist (Q-06), registering and cancelling with promotion in one transaction with a row lock, the host's participant list with past attendance (Q-07), removal, attendance and brought games (6 December) | `app/registrations` |
| Accounts and admin pages: registering in one transaction, logging in and out, profile and password, deleting the account, member management with Q-01 and the monthly report Q-02. The temporary development login is gone (#79) | `app/auth`, `app/admin` |
| Venue and game night pages: venues, a game night with the host's registration in one transaction, editing, cancelling and deleting it, upcoming game nights with filters and free seats (Q-04), venue popularity (Q-05) (#81) | `app/events` |
| Test scenarios for all twenty requirements, written by their owners, and CI runs the SQL of every one (#36, #71 – #73, #80, #82) | `docs/test-scenarios.md`, `tests/test_scenarios.py` |
| The Milestone 3 report, filled from the repository with psql and Flask output made by the Screenshots workflow (#80) | `docs/milestones/`, `docs/milestone3/evidence/` |

Every requirement FR-01 – FR-20 has its pages, and all nine complex queries run through Flask.

## Remaining work

Every area has its Flask pages since 7 December. The tables keep each member's tasks with their state, so
what is still open stands out.

### Harun Yahya Tamar (`area: accounts`)

| Issue | Task | Target | State |
|---|---|---|---|
| #9 | Register an account (FR-01) | 6 Dec | done, 7 Dec (#79) |
| #10 | Log in / log out and protected pages (FR-02, NFR-01) | 6 Dec | done, 7 Dec (#79) |
| #11 | Profile view / edit and change password (FR-03) | 6 Dec | done, 7 Dec (#79) |
| #12 | Delete own account (FR-03) | 6 Dec | done, 7 Dec (#79) |
| #13 | Admin user management with Q-01 (FR-04) | 7 Dec | done, 7 Dec (#79) |
| #14 | Monthly activity report page (Q-02) | 7 Dec | done, 7 Dec (#79) |
| #71 | Complete test scenarios FR-01 – FR-04 | 10 Dec | done, 7 Dec (#79) |
| #15 | CSRF protection on every form (NFR-02) | 7 Dec | done, 11 Dec (`app/__init__.py`, all POST forms, `tests/test_csrf.py`) |
| #38 | Milestone 3 report: own section (Harun Yahya Tamar) | 10 Dec | open |
| #43 | Submit Milestone 3 | 11 Dec | open |
| #44 | Milestone 4: demo and documentation | 22 Dec | open |

### Osman Nurullah Okutan (`area: catalog`)

| Issue | Task | Target | State |
|---|---|---|---|
| #16 | Category management for admins (FR-06) | 8 Dec | done, 5 Dec |
| #17 | Extend the game catalog to about 500 real games (NFR-03) | 8 Dec | done, 5 Dec: 519 games, Q-03 in about 2 ms |
| #18 | Hide collections and owner lists from guests (M1 user roles, FR-08) | 8 Dec | done, 5 Dec |
| #19 | Q-03 owner count includes suspended users | 8 Dec | done, 5 Dec |
| #20 | Two games with the same name and no year can be added | 8 Dec | done, 5 Dec (schema change, Harun reviews) |
| #21 | Form errors next to the field and 360 px layout (NFR-04) | 8 Dec | done, 5 Dec: macro `app/templates/_form_macros.html` |
| #39 | Milestone 3 report: own section (Osman Nurullah Okutan) | 10 Dec | done, 5 Dec |

### Muhammet Böler (`area: events`)

| Issue | Task | Target | State |
|---|---|---|---|
| #22 | Venue pages: list, create, edit, delete (FR-09) | 8 Dec | done, 7 Dec (#81) |
| #23 | Create an event with the host's registration (FR-10) | 8 Dec | done, 7 Dec (#81) |
| #24 | Edit, cancel and delete events (FR-11) | 8 Dec | done, 7 Dec (#81) |
| #25 | Upcoming events list with filters and free seats (FR-12, Q-04, NFR-06) | 8 Dec | done, 7 Dec (#81) |
| #26 | Venue popularity page (Q-05) | 9 Dec | done, 7 Dec (#81) |
| #72 | Complete test scenarios FR-09 – FR-12 | 10 Dec | done, 7 Dec (#81) |
| #40 | Milestone 3 report: own section (Muhammet Böler) | 10 Dec | done, 11 Dec (`docs/milestone3/muhammet.md`) |

#81 says "Closes 22 23 24 25 26 72" without the `#` signs, so GitHub left #22 – #26 and #72 open. They can be
closed by hand.

### Ahmet Arif Akçay (`area: registrations`)

| Issue | Task | Target | State |
|---|---|---|---|
| #27 | Register for an event with waitlist (FR-14, NFR-07) | 9 Dec | done, 6 Dec |
| #28 | Cancel a registration and promote the waitlist (FR-15, NFR-08, Q-06) | 9 Dec | done, 6 Dec |
| #29 | Host participant list, removal and attendance (FR-16, Q-07) | 9 Dec | done, 6 Dec |
| #30 | Games for an event: attach, offer, approve, remove (FR-13) | 9 Dec | done, 6 Dec |
| #73 | Complete test scenarios FR-13 – FR-16 | 10 Dec | done, 7 Dec (#80) |
| #41 | Milestone 3 report: own section (Ahmet Arif Akçay) | 10 Dec | open |

The registrations pages reached `main` without a pull request, so #27 – #30 are still open on GitHub. They
can be closed by hand.

### Efe Bekteş (`area: plays`)

| Issue | Task | Target | State |
|---|---|---|---|
| #31 | Record, edit and delete a played game (FR-17) | 9 Dec | done, 4 Dec |
| #32 | Personal dashboard (FR-18, Q-09) | 9 Dec | done, 4 Dec |
| #33 | Game statistics and most played games (FR-19, Q-08) | 9 Dec | done, 4 Dec |
| #34 | Write, edit and delete reviews; admin removes reviews (FR-20) | 9 Dec | done, 4 Dec |
| #35 | Seed size as promised: at least 500 play records (NFR-10) | 9 Dec | done, 4 Dec |
| #37 | SQL in data-access modules per feature (NFR-09) | 10 Dec | done, 4 Dec |
| #42 | Milestone 3 report: own section (Efe Bekteş) | 10 Dec | done, 4 Dec |
| #36 | Test scenario for every functional requirement (NFR-10) | 10 Dec | done, 7 Dec: all twenty scenarios written by their owners, and CI runs the SQL of every one (#80) |

## Order of work

1. Login (Harun) first: the other pages use the logged-in user. Until #79 the temporary development login
   was used. CSRF protection comes with it; after that every new form must send the token.
2. Events (Muhammet) before registrations and plays, since those pages link from the event page.
3. Shared conventions early so nobody has to redo work: the form error macro (Osman, NFR-04) and SQL in
   `queries.py` per feature (Efe, NFR-09).
4. 10 Dec: report sections and final check; 11 Dec: submission.
