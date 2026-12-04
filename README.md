<div align="center">

# 🎲 TableTop Nights

**Organize board game nights, fill the table, remember who won.**

A web application for board game communities: a shared game catalog, personal collections,
game nights with seat limits and waitlists, and a record of every game played.

[![CI](https://github.com/haruntamar/tabletop-nights/actions/workflows/ci.yml/badge.svg)](https://github.com/haruntamar/tabletop-nights/actions/workflows/ci.yml)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Flask 3.1](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![Bootstrap 5](https://img.shields.io/badge/Bootstrap-5-7952B3?logo=bootstrap&logoColor=white)
![Raw SQL, no ORM](https://img.shields.io/badge/SQL-raw%2C%20no%20ORM-2E7D32)

[Quick start](#-quick-start) ·
[Features](#-features) ·
[Architecture](#-architecture) ·
[Data model](#-data-model) ·
[Repository layout](#-repository-layout) ·
[Team](#-team) ·
[Documentation](#-documentation)

<sub>BBF 302E Database Systems · Fall 2026 · Istanbul Technical University · Team ASLANLAR</sub>

</div>

---

## 📖 About

TableTop Nights is the term project of team ASLANLAR for BBF 302E Database Systems. Users list the board
games they own, hosts organize game nights at a venue with a player limit, participants register (and wait
in a queue when the table is full), and after the night the group records which games were played and who
won.

The course is about the database, so the database does the work: 13 normalized tables, constraints and a
trigger that enforce the rules, transactions with row locking for registrations, and nine complex queries.
Every statement is **hand-written, parameterized SQL** run through psycopg2. There is no ORM.

## ✨ Features

| Area | What a user can do | Requirements | Status |
|---|---|---|---|
| 🎲 **Game catalog** | Browse and search 118 real games by name, player count, play time, age and category; admins add, edit and delete games | FR-05, FR-06, FR-08 · Q-03 | ✅ Live |
| 📚 **Collections** | Keep a personal list of owned games with condition and notes; see who owns a game | FR-07, FR-08 | ✅ Live |
| 👤 **Accounts and admin** | Register, log in, edit profile, change password, delete account; admins suspend users and read activity reports | FR-01 – FR-04 · Q-01, Q-02 | 🚧 SQL ready, pages in progress |
| 📍 **Venues and events** | Create venues and game nights, edit or cancel them, find upcoming events with free seats | FR-09 – FR-12 · Q-04, Q-05 | 🚧 SQL ready, pages in progress |
| 🎟️ **Registrations** | Join an event, land on the waitlist when it is full, get promoted automatically when a seat frees up; hosts track attendance and approve offered games | FR-13 – FR-16 · Q-06, Q-07 | 🚧 SQL ready, pages in progress |
| 🏆 **Plays and reviews** | Record a played game with players and scores, see game statistics and a personal dashboard, review games you have played | FR-17 – FR-20 · Q-08, Q-09 | 🚧 SQL ready, pages in progress |

The schema, the sample data and the SQL for all six areas are in `main` today. The pages for the last four
are the Milestone 3 work; [PLAN.md](PLAN.md) has the owner and target date of each.

## 🧰 Tech stack

| Layer | Choice |
|---|---|
| Database | PostgreSQL 16 (Docker Compose) |
| Backend | Python 3.11+, Flask 3.1, one blueprint per feature area |
| Data access | psycopg2, raw parameterized SQL, one connection per request |
| Frontend | Jinja2 templates, HTML, Bootstrap 5 |
| Sample data | Faker (`tr_TR`) with a fixed random seed, plus a hand-prepared CSV of real games |
| Quality | pytest smoke tests and GitHub Actions CI on every pull request |

## 🚀 Quick start

Requirements: Python 3.11+, Docker Desktop (or a local PostgreSQL 16).

**Windows (PowerShell)**

```powershell
pip install -r requirements.txt
copy .env.example .env
docker compose up -d          # PostgreSQL 16 on localhost:5432 (user/password/db: tabletop)
python db/seed.py             # creates all 13 tables (db/schema.sql) and fills them with sample data
python run.py                 # http://127.0.0.1:5000
python -m pytest              # smoke tests (needs the seeded database)
```

**macOS / Linux**

```bash
pip install -r requirements.txt
cp .env.example .env
docker compose up -d
python db/seed.py
python run.py
python -m pytest
```

**Shortcut** after the first `pip install` (Windows: `dev.cmd`, macOS / Linux: `./scripts/dev.sh`):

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

**Test accounts**

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | admin |
| `demo` | `demo123` | user |
| any generated user | `password123` | user |

Until the login page is merged, use **Log in** in the navigation bar (temporary development login at
`/dev/login-as`).

<details>
<summary><b>More commands</b>: SQL shell, running a member's SQL file</summary>

Open a SQL shell on the database:

```powershell
docker exec -it tabletop_db psql -U tabletop -d tabletop
```

Run a member's SQL file. Write operations are wrapped in `BEGIN ... ROLLBACK`, so the data does not change:

```powershell
cmd /c "docker exec -i tabletop_db psql -U tabletop -d tabletop < sql\osman_catalog.sql"
```

```bash
docker exec -i tabletop_db psql -U tabletop -d tabletop < sql/osman_catalog.sql
```

</details>

Setup problems and their fixes: [docs/Getting-Started.md](docs/Getting-Started.md).

## 🏗️ Architecture

```mermaid
flowchart LR
    B["🌐 Browser"] -->|HTTP| F

    subgraph F["Flask application (app/)"]
        direction TB
        BP["Blueprints<br/>main · catalog · collection · dev<br/><i>planned: auth · admin · events · registrations · plays</i>"]
        H["Shared helpers<br/>db.py · auth_helpers.py"]
        T["Jinja2 templates<br/>Bootstrap 5"]
        BP --> H
        BP --> T
    end

    H -->|"psycopg2 · raw parameterized SQL"| DB[("🐘 PostgreSQL 16<br/>13 tables · constraints · trigger")]
    S["db/seed.py<br/>schema + sample data"] --> DB
    Q["sql/*.sql<br/>CRUD and Q-01 – Q-09"] -.->|"same statements, runnable in psql"| DB
```

Each request opens one database connection, runs its SQL and closes the connection. Writes that belong
together run in one transaction. More detail: [docs/Architecture.md](docs/Architecture.md).

## 🗄️ Data model

13 tables in five areas, one area per team member.

```mermaid
erDiagram
    users ||--|| user_profiles : has
    users ||--o{ collection_items : owns
    games ||--o{ collection_items : "is copy of"
    games ||--o{ game_categories : "is tagged"
    categories ||--o{ game_categories : groups
    users |o--o{ venues : creates
    users |o--o{ events : hosts
    venues ||--o{ events : holds
    events ||--o{ event_registrations : receives
    users ||--o{ event_registrations : makes
    events ||--o{ event_games : plans
    collection_items ||--o{ event_games : "is brought to"
    events ||--o{ play_sessions : includes
    games ||--o{ play_sessions : "is played in"
    users |o--o{ play_sessions : records
    play_sessions ||--o{ play_results : "is scored by"
    users ||--o{ play_results : earns
    users ||--o{ game_reviews : writes
    games ||--o{ game_reviews : receives
```

Columns, constraints, delete rules, the capacity trigger and the indexes:
[docs/Database-Schema.md](docs/Database-Schema.md). The nine complex queries:
[docs/SQL-Queries.md](docs/SQL-Queries.md).

**Sample data** (`python db/seed.py`): 100 users · 118 real games in 20 categories · ~1,200 collection
items · 50 venues · 200 events · ~2,000 registrations · ~600 event games · ~400 play sessions · ~1,300
results · ~320 reviews.

## 📁 Repository layout

```
tabletop-nights/
├── app/                      Flask application
│   ├── __init__.py           application factory, blueprint registration
│   ├── db.py                 one connection per request + query helpers (raw SQL)
│   ├── auth_helpers.py       current user, login_required, admin_required
│   ├── main/                 home page: database status, next events
│   ├── catalog/              game catalog, search (Q-03), admin game CRUD
│   ├── collection/           personal collections CRUD
│   ├── dev/                  temporary development login
│   └── templates/            Jinja2 templates (base.html + one folder per blueprint)
├── db/
│   ├── schema.sql            13 tables, keys, CHECK / UNIQUE constraints, capacity trigger, indexes
│   ├── seed.py               sample data (Faker tr_TR + real game list), fixed seed
│   └── data/                 categories.csv and games.csv (the real board game catalog)
├── sql/                      each member's CRUD operations and complex queries (runnable with psql)
├── tests/                    smoke tests (pytest, need the seeded database)
├── docs/                     documentation pages (also the source of the GitHub wiki)
│   └── milestones/           Milestone 1 proposal and Milestone 2 report
├── scripts/                  helper scripts (dev shortcut, publish the wiki)
├── ai-usage/                 one AI usage log per member
├── .github/                  CI workflow, CODEOWNERS, pull request template
├── docker-compose.yml        PostgreSQL 16
├── run.py                    starts the development server
├── dev.cmd                   Windows shortcut for scripts/dev.ps1
├── PLAN.md                   progress and Milestone 3 work plan
└── AGENTS.md · CONTRIBUTING.md · AI_USAGE.md · CLAUDE.md
```

## 👥 Team

| Member | Area | Tables | FRs | Queries | SQL file |
|---|---|---|---|---|---|
| **Harun Yahya Tamar** (leader) · [@haruntamar](https://github.com/haruntamar) | Accounts and admin | users, user_profiles | FR-01 – FR-04 | Q-01, Q-02 | [`harun_accounts.sql`](sql/harun_accounts.sql) |
| **Osman Nurullah Okutan** · [@OsmanNurullahOkutan](https://github.com/OsmanNurullahOkutan) | Catalog and collections | games, categories, game_categories, collection_items | FR-05 – FR-08 | Q-03 | [`osman_catalog.sql`](sql/osman_catalog.sql) |
| **Muhammet Böler** | Venues and events | venues, events | FR-09 – FR-12 | Q-04, Q-05 | [`muhammet_events.sql`](sql/muhammet_events.sql) |
| **Ahmet Arif Akçay** | Registrations and event games | event_registrations, event_games | FR-13 – FR-16 | Q-06, Q-07 | [`ahmet_registrations.sql`](sql/ahmet_registrations.sql) |
| **Efe Bekteş** · [@itu-itis25-bektes23](https://github.com/itu-itis25-bektes23) | Plays and reviews | play_sessions, play_results, game_reviews | FR-17 – FR-20 | Q-08, Q-09 | [`efe_plays.sql`](sql/efe_plays.sql) |

Contact: tamar24@itu.edu.tr · okutano24@itu.edu.tr · boler24@itu.edu.tr · akcaya24@itu.edu.tr · bektes23@itu.edu.tr

## 🗺️ Roadmap

| Milestone | Deliverable | Date | Status |
|---|---|---|---|
| 1 | [Project proposal](docs/milestones/milestone1.pdf) | Oct 2026 | ✅ Submitted |
| 2 | [Database design report](docs/milestones/BBF302E_Milestone2_ASLANLAR.pdf): ER diagram, relational schema, CRUD and query plan | Nov 2026 | ✅ Submitted |
| 3 | Working application: every feature area connected to Flask pages | 11 Dec 2026 | 🚧 In progress |
| 4 | Demo and documentation | 22 Dec 2026 | ⏳ Planned |

What is done and who builds what next: [PLAN.md](PLAN.md).

## 📚 Documentation

| Page | Contents |
|---|---|
| [Getting started](docs/Getting-Started.md) | Setup on Windows, macOS and Linux, test accounts, troubleshooting |
| [Architecture](docs/Architecture.md) | Request lifecycle, blueprints, shared helpers, how to add a feature area |
| [Database schema](docs/Database-Schema.md) | Full ER diagram, every table, constraints, delete rules, trigger, indexes, sample data |
| [SQL queries](docs/SQL-Queries.md) | Q-01 – Q-09 and the functional requirements, with the file each one lives in |
| [Routes](docs/Routes.md) | Every URL of the application and who may open it |
| [Team and workflow](docs/Team-and-Workflow.md) | Ownership, branches, pull requests, AI usage rules |

Rules for contributors and AI tools: [CONTRIBUTING.md](CONTRIBUTING.md) · [AGENTS.md](AGENTS.md) ·
[AI_USAGE.md](AI_USAGE.md).
