# TableTop Nights

BBF 302E Database Systems Course Project (Fall 2026) - Team ASLANLAR

## About the Project
TableTop Nights is a web application for board game communities. It helps users organize game nights, manage attendees and waitlists, track owned games, and record play sessions and scores.

Design documents: [Milestone 1 proposal](milestone1.pdf), [Milestone 2 report](BBF302E_Milestone2_ASLANLAR.pdf) (ER diagram, relational schema, CRUD and query plan).

## Team Members
- Harun Yahya Tamar (Leader) - tamar24@itu.edu.tr
- Osman Nurullah Okutan - okutano24@itu.edu.tr
- Muhammet Böler - boler24@itu.edu.tr
- Ahmet Arif Akçay - akcaya24@itu.edu.tr
- Efe Bekteş - bektes23@itu.edu.tr

## Tech Stack
- PostgreSQL 16
- Python / Flask
- psycopg2 (raw, parameterized SQL, no ORM)
- Jinja2, HTML, Bootstrap 5

## Setup

Requirements: Python 3.11+, Docker Desktop (or a local PostgreSQL 16).

```powershell
pip install -r requirements.txt
copy .env.example .env
docker compose up -d          # PostgreSQL 16 on localhost:5432 (user/password/db: tabletop)
python db/seed.py             # creates all 13 tables (db/schema.sql) and fills them with sample data
python run.py                 # http://127.0.0.1:5000
python -m pytest              # smoke tests (needs the seeded database)
```

Shortcut after the first `pip install` (Windows: `dev.cmd`, macOS / Linux: `./scripts/dev.sh`):

```powershell
.\dev start                     # database up (+ tables and data if empty), SQL shell in a new tab, Flask here
.\dev db                        # SQL shell (psql)
.\dev sql sql\osman_catalog.sql # run a member's SQL file
.\dev seed                      # recreate the tables and the sample data
.\dev test                      # smoke tests
.\dev stop                      # stop the database (data is kept)
```

`python db/seed.py` can be run again at any time. It drops and recreates every table and produces the same
data set (fixed random seed). It runs in one transaction, so it either inserts everything or nothing.

Local test accounts created by the seed: `admin` / `admin123` (admin), `demo` / `demo123` (user).
Generated users have the password `password123`. Until the login page is merged, use **Log in** in the
navigation bar (temporary development login at `/dev/login-as`).

Open a SQL shell on the database:

```powershell
docker exec -it tabletop_db psql -U tabletop -d tabletop
```

## Repository layout

```
db/schema.sql            13 tables, keys, CHECK / UNIQUE constraints, capacity trigger, indexes
db/seed.py               sample data (Faker tr_TR + real game list), fixed seed
db/data/*.csv            categories and the real board game catalog
sql/<member>_*.sql       each member's CRUD operations and complex queries (runnable with psql)
app/                     Flask application (one blueprint per feature area)
  db.py                  connection per request + query helpers (raw SQL)
  main/                  home page: database status, next events
  catalog/               game catalog, search (Q-03), admin game CRUD
  collection/            personal collections CRUD
  dev/                   temporary development login
  templates/             Jinja2 templates
run.py                   starts the development server
```

Run a member's SQL file (write operations are wrapped in `BEGIN ... ROLLBACK`, so the data does not change):

```powershell
cmd /c "docker exec -i tabletop_db psql -U tabletop -d tabletop < sql\osman_catalog.sql"
```

## Responsibilities (Milestone 2)

Rules for branches, pull requests and AI tools: [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md), [AI_USAGE.md](AI_USAGE.md).

| Member | Tables | FRs | Complex queries | SQL file |
|---|---|---|---|---|
| Harun Yahya Tamar (leader) | users, user_profiles | FR-01 – FR-04 | Q-01, Q-02 | `sql/harun_accounts.sql` |
| Osman Nurullah Okutan | games, categories, game_categories, collection_items | FR-05 – FR-08 | Q-03 | `sql/osman_catalog.sql` |
| Muhammet Böler | venues, events | FR-09 – FR-12 | Q-04, Q-05 | `sql/muhammet_events.sql` |
| Ahmet Arif Akçay | event_registrations, event_games | FR-13 – FR-16 | Q-06, Q-07 | `sql/ahmet_registrations.sql` |
| Efe Bekteş | play_sessions, play_results, game_reviews | FR-17 – FR-20 | Q-08, Q-09 | `sql/efe_plays.sql` |

## Current status

See [PLAN.md](PLAN.md) for what is done and the work plan for Milestone 3.
