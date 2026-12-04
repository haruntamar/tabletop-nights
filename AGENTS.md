# AGENTS.md

Instructions for every AI coding agent in this repository (Claude Code, GitHub Copilot, Codex and others).
People follow the same rules, see [CONTRIBUTING.md](.github/CONTRIBUTING.md).

## 1. Project in one paragraph

TableTop Nights is the BBF 302E Database Systems term project of team ASLANLAR: a Flask web application on
PostgreSQL 16 where users register the board games they own, organize game nights, register for them (with a
waitlist) and record the games they played. The data model is the Milestone 2 report
(`docs/milestones/BBF302E_Milestone2_ASLANLAR.pdf`): 13 tables, implemented in `db/schema.sql`.

## 2. Course rules that are never broken

1. Raw SQL only. No ORM (SQLAlchemy, Peewee, Django ORM, ...) and no query builders. Use psycopg2 with
   parameterized queries (`%s` / `%(name)s`). Never build SQL by string formatting with user input.
2. PostgreSQL only. SQLite is not allowed, not even for tests.
3. The schema follows the Milestone 2 report. A change to a table, column or constraint is a team decision:
   ask first, then update `db/schema.sql`, `db/seed.py` and the README in the same pull request.
4. Every member commits his own work from his own GitHub account. An agent never commits or pushes work in the
   name of another member.

## 3. Principles

1. Ask when something is unclear. Do not guess requirements; the functional requirements (FR-01 – FR-20) are in
   the Milestone 1 proposal, the queries (Q-01 – Q-09) and CRUD plan in the Milestone 2 report.
2. Small steps. One behaviour per commit, with a message that says what changed and why.
3. Check before you claim. Run the app or the SQL file and show the output; say what you could not check.
4. Do not add the name of the AI agent anywhere in a commit. No `Co-Authored-By` line for an AI tool, no
   "Generated with ...". The commit author is the team member. AI use is reported in the pull request and in
   `docs/ai-usage/` (see [AI usage reporting](docs/ai-usage/README.md)).

## 4. Working rules for agents

- Work only on a branch named as in section 6, inside the owner's area (section 5).
- Never run `git push`, `git merge` into `main`, or anything that changes `main`. The human pushes and opens
  the pull request.
- Never commit `.env`, passwords, keys or the course PDFs that `.gitignore` lists.
- Write operations that a user triggers run in one transaction (see the Milestone 2 CRUD plan).
- End with what you checked, what you could not check, and a reminder to log tokens.

## 5. Ownership

| Area | Owner | Tables | Code |
|---|---|---|---|
| Accounts and admin | Harun Yahya Tamar | users, user_profiles | `app/auth/`, `app/admin/`, `db/sql/harun_accounts.sql`, `db/schema.sql` |
| Catalog and collections | Osman Nurullah Okutan | games, categories, game_categories, collection_items | `app/catalog/`, `app/collection/`, `db/sql/osman_catalog.sql`, `db/data/` |
| Venues and events | Muhammet Böler | venues, events | `app/events/`, `db/sql/muhammet_events.sql` |
| Registrations and event games | Ahmet Arif Akçay | event_registrations, event_games | `app/registrations/`, `db/sql/ahmet_registrations.sql` |
| Plays and reviews | Efe Bekteş | play_sessions, play_results, game_reviews | `app/plays/`, `db/sql/efe_plays.sql`, `db/seed.py` |

Shared files (`app/__init__.py`, `app/db.py`, `app/auth_helpers.py`, `app/templates/base.html`, `README.md`,
`.github/`, this file) change only through a `chore/` branch that another member reviews.

## 6. Branches

| Branch | Use |
|---|---|
| `main` | Always runs. Changed only through pull requests. |
| `part/<area>-<name>` | One per member, for his own features, e.g. `part/catalog-osman`. Never deleted. |
| `chore/<topic>` | Shared files: setup, CI, guides. |
| `fix/<topic>` | A bug fix in someone's area, reviewed by the owner. |

## 7. Commands

```powershell
docker compose -f db/docker-compose.yml up -d        # PostgreSQL 16
python db/seed.py           # recreate all tables and load the sample data
python -m app               # http://127.0.0.1:5000
python -m pytest            # smoke tests (needs the seeded database)
```
