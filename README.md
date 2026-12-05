<div align="center">

<a href="#-see-it">
  <img src="docs/assets/hero.svg" width="100%"
       alt="TableTop Nights. Fill the table. Remember who won. A board game community on PostgreSQL 16 with 13 tables and 9 complex queries in hand-written SQL. Four steps: own games, host a night, fill the table, record who won.">
</a>

[![CI](https://github.com/haruntamar/tabletop-nights/actions/workflows/ci.yml/badge.svg)](https://github.com/haruntamar/tabletop-nights/actions/workflows/ci.yml)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Flask 3.1](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![Raw SQL, no ORM](https://img.shields.io/badge/SQL-hand--written%2C%20no%20ORM-2F9E44)
[![Last commit](https://img.shields.io/github/last-commit/haruntamar/tabletop-nights?color=7c9bff)](https://github.com/haruntamar/tabletop-nights/commits/main)
[![Pull requests](https://img.shields.io/github/issues-pr-closed/haruntamar/tabletop-nights?label=pull%20requests&color=c77dff)](https://github.com/haruntamar/tabletop-nights/pulls?q=is%3Apr+is%3Aclosed)

**[See it](#-see-it)** ·
**[Run it](#-run-it-in-a-minute)** ·
[What is worth a look](#-what-is-worth-a-look) ·
[Features](#-features) ·
[Architecture](#-architecture) ·
[Data model](#-data-model) ·
[Team](#-team) ·
[Documentation](#-documentation)

</div>

TableTop Nights is where a board game community keeps its games, its game nights and its scores. Users
list the games they own, hosts open a game night with a player limit, participants register and wait in a
queue when the table is full, and afterwards the group records what was played and who won.

It is the term project of team ASLANLAR for BBF 302E Database Systems, so the database does the work:
13 normalized tables, constraints and a trigger that enforce the rules, transactions with row locking, and
nine complex queries.

> [!IMPORTANT]
> Every statement in this repository is **hand-written, parameterized SQL** run through psycopg2. There is
> no ORM and no query builder. CI loads the schema and the sample data into a fresh PostgreSQL 16 and runs
> every SQL file and every test on each pull request.

## 👀 See it

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/app-home-dark.png">
  <img src="docs/assets/app-home-light.png" width="100%"
       alt="The home page of the application: the headline Fill the table, remember who won, a die that draws a game for the number of players, and the community in numbers.">
</picture>

<table>
  <tr>
    <td width="50%"><img src="docs/assets/app-nights.png" width="100%"
        alt="The next game nights as round tables with one dot per seat: filled dots are confirmed registrations, with the free seats and the waitlist beside each table."></td>
    <td width="50%"><img src="docs/assets/app-board.png" width="100%"
        alt="The nineteen most played games laid out as a board of hexagons, coloured from cool to warm by how often they were played."></td>
  </tr>
  <tr>
    <td align="center"><b>Who has a seat, who is waiting.</b> One dot is one seat; free seats are computed, never stored.</td>
    <td align="center"><b>The board.</b> The most played games, from Q-08 with four CTEs and <code>RANK()</code>.</td>
  </tr>
  <tr>
    <td><img src="docs/assets/app-season.png" width="100%"
        alt="A calendar of the plays of the last 26 weeks, one square per day, brighter for more plays."></td>
    <td><img src="docs/assets/app-results.png" width="100%"
        alt="The latest results with their winners, and the five players with the most wins."></td>
  </tr>
  <tr>
    <td align="center"><b>A season of play.</b> One square is one day of the last 26 weeks.</td>
    <td align="center"><b>Fresh from the table.</b> The latest results and the players with the most wins.</td>
  </tr>
</table>

<sub>Screenshots of the running application with the sample data (<code>python scripts/screenshots.py</code>).
Every dot, tile and square is a row from the database, and each section has a <b>See the SQL</b> button
that shows the statement that drew it.</sub>

## ⚡ Run it in a minute

With Python 3.11+ and Docker running:

```bash
git clone https://github.com/haruntamar/tabletop-nights.git && cd tabletop-nights
pip install -r app/requirements.txt
./scripts/dev.sh start        # Windows: scripts\dev start
```

That starts PostgreSQL 16, creates the 13 tables, loads about 7,800 rows of consistent sample data and
opens the application on <http://127.0.0.1:5000>. Log in as `demo` (a player) or `admin`.
The step-by-step version is under [Quick start](#-quick-start).

## 🔍 What is worth a look

| | What | Where |
|---|---|---|
| 🎲 | **A home page drawn from live data.** Seat maps, a board of the most played games, a calendar of plays, and a die that asks the catalog for a game. Every section shows its own SQL, and the page says how many statements it ran and how long they took | `app/main/` |
| 🔒 | **An event can never be overbooked.** Two people asking for the last seat at the same moment: one row lock decides, and the other joins the waitlist | [Registrations and waitlist](docs/Registrations-and-Waitlist.md) |
| 🧱 | **The rules live in the database.** CHECK and UNIQUE constraints, delete rules that keep shared history, and a trigger for the one rule that spans two tables | [Database schema](docs/Database-Schema.md) |
| 🧮 | **Nine complex queries, explained.** CTEs, window functions, a self-join, each with what it answers and why it is written that way | [SQL queries](docs/SQL-Queries.md) |
| 🧪 | **Everything is tested on a real PostgreSQL.** The seed, every SQL file, the pages, and even the SQL inside the test scenarios run in CI | [`tests/`](tests) |
| 🤝 | **Built like a team project.** One owner per area, issues for every task, reviewed pull requests, and AI usage reported instead of hidden | [Team and workflow](docs/Team-and-Workflow.md) |

## 🎲 How a game night works

One evening, from an account to a score sheet. The colours are the five feature areas, and each area has
one owner. Every diagram in this repository uses the same colours.

```mermaid
flowchart LR
    A(["👤 Create an account"]):::accounts --> B["🎲 List the games<br/>you own"]:::catalog
    B --> C["📍 Host an event<br/>at a venue"]:::events
    C --> D{"🎫 Is a seat<br/>free?"}:::regs
    D -- yes --> E["Confirmed"]:::regs
    D -- no --> F["Waitlisted"]:::regs
    F -. "someone cancels" .-> E
    E --> G["Offer games<br/>for the night"]:::regs
    G --> H["🏆 Record plays<br/>and scores"]:::plays
    H --> I["📊 Statistics, dashboard,<br/>reviews"]:::plays
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

![Accounts](https://img.shields.io/badge/Accounts-Harun-4263EB?style=flat-square)
![Catalog and collections](https://img.shields.io/badge/Catalog_and_collections-Osman-0CA678?style=flat-square)
![Venues and events](https://img.shields.io/badge/Venues_and_events-Muhammet-F08C00?style=flat-square)
![Registrations](https://img.shields.io/badge/Registrations-Ahmet-9C36B5?style=flat-square)
![Plays and reviews](https://img.shields.io/badge/Plays_and_reviews-Efe-E03131?style=flat-square)

## ✨ Features

| Area | What a user can do | Requirements | SQL | Pages |
|---|---|---|:---:|:---:|
| 🏠 **Home** | See the next game nights seat by seat, the most played games, the plays of the season and the latest results; roll a die for a game that fits the number of players | Q-08 and five more statements | ![done][done] | ![live][live] |
| 🎲 **Game catalog** | Browse and search 519 real games by name, player count, play time, age and category; admins manage games and categories | FR-05, FR-06, FR-08 · Q-03 | ![done][done] | ![live][live] |
| 📚 **Collections** | Keep a personal list of owned games with condition and notes; see who owns a game | FR-07, FR-08 | ![done][done] | ![live][live] |
| 🏆 **Plays and reviews** | Record a played game with players and scores, see game statistics and a personal dashboard, review games you have played | FR-17 – FR-20 · Q-08, Q-09 | ![done][done] | ![live][live] |
| 👤 **Accounts and admin** | Register, log in, edit profile, change password, delete account; admins suspend users and read activity reports | FR-01 – FR-04 · Q-01, Q-02 | ![done][done] | ![in progress][building] |
| 📍 **Venues and events** | Create venues and game nights, edit or cancel them, find upcoming events with free seats | FR-09 – FR-12 · Q-04, Q-05 | ![done][done] | ![in progress][building] |
| 🎫 **Registrations** | Join an event, land on the waitlist when it is full, get promoted automatically when a seat frees up; hosts track attendance and approve offered games | FR-13 – FR-16 · Q-06, Q-07 | ![done][done] | ![in progress][building] |

| Progress on `main` | | |
|---|---|---|
| Functional requirements with SQL | `████████████████████` | 20 / 20 |
| Functional requirements with pages | `████████░░░░░░░░░░░░` | 8 / 20 |
| Complex queries in SQL | `█████████` | 9 / 9 |
| Complex queries behind a page | `███░░░░░░` | 3 / 9 |

Open tasks, each with an owner and a target date: [PLAN.md](docs/PLAN.md) and the
[project board](https://github.com/users/haruntamar/projects/1).

[done]: https://img.shields.io/badge/done-2F9E44?style=flat-square
[live]: https://img.shields.io/badge/live-2F9E44?style=flat-square
[building]: https://img.shields.io/badge/in_progress-F08C00?style=flat-square

## 🚀 Quick start

Requirements: Python 3.11+, Docker Desktop (or a local PostgreSQL 16).

**Windows (PowerShell)**

```powershell
pip install -r app/requirements.txt
copy app\.env.example .env
docker compose -f db/docker-compose.yml up -d          # PostgreSQL 16 on localhost:5432 (user/password/db: tabletop)
python db/seed.py             # creates all 13 tables (db/schema.sql) and fills them with sample data
python -m app                 # http://127.0.0.1:5000
python -m pytest              # tests (need the seeded database)
```

**macOS / Linux**

```bash
pip install -r app/requirements.txt
cp app/.env.example .env
docker compose -f db/docker-compose.yml up -d
python db/seed.py
python -m app
python -m pytest
```

> [!TIP]
> After the first `pip install`, one command does the rest: `scripts\dev start` on Windows or
> `./scripts/dev.sh start` on macOS / Linux starts the database, loads the sample data if the tables are
> missing, and runs Flask.

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | admin |
| `demo` | `demo123` | user |
| any generated user | `password123` | user |

> [!WARNING]
> Until the login page is merged, **Log in** in the navigation bar opens a temporary development login
> (`/dev/login-as`) that lets you pick any user without a password. It is for local development only.

<details>
<summary><b>All shortcut commands</b></summary>

```powershell
scripts\dev start                     # database up (+ tables and data if empty), SQL shell in a new tab, Flask here
scripts\dev db                        # SQL shell (psql)
scripts\dev sql db\sql\osman_catalog.sql # run a member's SQL file
scripts\dev seed                      # recreate the tables and the sample data
scripts\dev test                      # tests
scripts\dev stop                      # stop the database (data is kept)
```

On macOS / Linux the same commands are `./scripts/dev.sh start`, `./scripts/dev.sh db` and so on.

</details>

<details>
<summary><b>Without the shortcut</b>: SQL shell, running a member's SQL file, resetting the data</summary>

Open a SQL shell on the database:

```powershell
docker exec -it tabletop_db psql -U tabletop -d tabletop
```

Run a member's SQL file. Write operations are wrapped in `BEGIN ... ROLLBACK`, so the data does not change:

```powershell
cmd /c "docker exec -i tabletop_db psql -U tabletop -d tabletop < db\sql\osman_catalog.sql"
```

```bash
docker exec -i tabletop_db psql -U tabletop -d tabletop < db/sql/osman_catalog.sql
```

`python db/seed.py` can be run again at any time. It drops and recreates every table and produces the same
data set (fixed random seed). It runs in one transaction, so it either inserts everything or nothing.

</details>

Setup problems and their fixes: [docs/Getting-Started.md](docs/Getting-Started.md).

## 🧱 Architecture

```mermaid
flowchart LR
    U(["🌐 Browser"]):::shared -- HTTP --> R

    subgraph APP["Flask application · app/"]
        direction TB
        R["Routes<br/>one blueprint per area"]:::shared
        R --> T["Jinja2 templates<br/>Bootstrap 5"]:::shared
        R --> Q["queries.py<br/>all SQL of the area"]:::shared
        Q --> H["db.py<br/>one connection per request"]:::shared
    end

    H -- "psycopg2 · parameterized SQL" --> DB[("🐘 PostgreSQL 16<br/>13 tables · constraints · trigger")]:::db
    S["db/seed.py<br/>schema + sample data"]:::shared --> DB
    F["db/sql/*.sql<br/>CRUD and Q-01 – Q-09"]:::shared -. "same statements,<br/>runnable in psql" .-> DB

    style APP fill:none,stroke:#868E96,stroke-dasharray:5 4
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

Each request opens one database connection, runs its SQL and closes the connection. Writes that belong
together run in one transaction. The request sequence, the transaction pattern and the blueprint map are in
[docs/Architecture.md](docs/Architecture.md).

## 💾 Data model

13 tables in five areas. An arrow points from a foreign key to the table it references. A dotted arrow is
a nullable reference that is set to `NULL` when the user is deleted, so shared history survives.

```mermaid
flowchart LR
    user_profiles:::accounts --> users:::accounts
    collection_items:::catalog --> users
    collection_items --> games:::catalog
    game_categories:::catalog --> games
    game_categories --> categories:::catalog
    venues:::events -.-> users
    events:::events -.-> users
    events --> venues
    event_registrations:::regs --> events
    event_registrations --> users
    event_games:::regs --> events
    event_games --> collection_items
    play_sessions:::plays --> events
    play_sessions --> games
    play_sessions -.-> users
    play_results:::plays --> play_sessions
    play_results --> users
    game_reviews:::plays --> users
    game_reviews --> games
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

The full ER diagram with every column, the constraints, the delete rules and the capacity trigger are in
[docs/Database-Schema.md](docs/Database-Schema.md). The nine complex queries are in
[docs/SQL-Queries.md](docs/SQL-Queries.md), and the registration and waitlist rules in
[docs/Registrations-and-Waitlist.md](docs/Registrations-and-Waitlist.md).

**Sample data** (`python db/seed.py`): 100 users · 519 real games in 20 categories · ~1,150 collection
items · 50 venues · 200 events · ~1,650 registrations · ~650 event games · ~550 play sessions · ~1,900
results · ~380 reviews.

## 📁 Repository layout

Six folders: `app/` (the Flask application), `db/` (schema, seed, SQL files), `tests/`, `docs/`,
`scripts/` and `.github/`.

<details>
<summary><b>The whole tree</b></summary>

```
tabletop-nights/
├── app/                      the Flask application
│   ├── __init__.py           application factory, blueprint registration
│   ├── __main__.py           starts the development server: python -m app
│   ├── db.py                 one connection per request + query helpers (raw SQL)
│   ├── auth_helpers.py       current user, login_required, admin_required
│   ├── main/                 home page drawn from live data, the die (/roll)
│   ├── catalog/              game catalog, search (Q-03), admin game CRUD
│   ├── collection/           personal collections CRUD
│   ├── plays/                plays, dashboard (Q-09), statistics (Q-08), reviews
│   │   └── queries.py        all SQL of the area (the convention for every blueprint)
│   ├── dev/                  temporary development login
│   ├── static/               the theme (css/app.css) and the scripts of the home page
│   ├── templates/            Jinja2 templates (base.html + one folder per blueprint)
│   ├── requirements.txt      Python dependencies
│   └── .env.example          settings template, copied to .env in the root
├── db/                       everything about the database
│   ├── schema.sql            13 tables, keys, CHECK / UNIQUE constraints, capacity trigger, indexes
│   ├── seed.py               sample data (Faker tr_TR + real game list), fixed seed
│   ├── data/                 categories.csv and games.csv (the real board game catalog)
│   ├── sql/                  each member's CRUD operations and complex queries (runnable with psql)
│   └── docker-compose.yml    PostgreSQL 16
├── tests/                    pytest: smoke, plays and scenario SQL tests (need the seeded database)
├── docs/                     everything to read
│   ├── *.md                  documentation pages (also the source of the GitHub wiki)
│   ├── PLAN.md               progress and work plan
│   ├── test-scenarios.md     one manual scenario per functional requirement
│   ├── assets/               banner and figures (SVG, light and dark)
│   ├── milestones/           Milestone 1 proposal and Milestone 2 report
│   ├── milestone3/           report sections of the members
│   └── ai-usage/             AI usage rules (README.md) and one log per member
├── scripts/                  dev shortcut (dev.cmd, dev.ps1, dev.sh), wiki publishing, report screenshots
├── .github/                  CI workflow, CODEOWNERS, CONTRIBUTING.md, issue and pull request templates
├── README.md
├── CITATION.cff              how to cite the project
└── AGENTS.md · CLAUDE.md     rules for AI coding agents
```

</details>

## 👥 Team

| Member | Area | Tables | FRs | Queries | SQL file |
|---|---|---|---|---|---|
| **Harun Yahya Tamar** (leader) · [@haruntamar](https://github.com/haruntamar) | ![Accounts and admin](https://img.shields.io/badge/Accounts_and_admin-4263EB?style=flat-square) | users, user_profiles | FR-01 – FR-04 | Q-01, Q-02 | [`harun_accounts.sql`](db/sql/harun_accounts.sql) |
| **Osman Nurullah Okutan** · [@OsmanNurullahOkutan](https://github.com/OsmanNurullahOkutan) | ![Catalog and collections](https://img.shields.io/badge/Catalog_and_collections-0CA678?style=flat-square) | games, categories, game_categories, collection_items | FR-05 – FR-08 | Q-03 | [`osman_catalog.sql`](db/sql/osman_catalog.sql) |
| **Muhammet Böler** · [@muhammetboler7](https://github.com/muhammetboler7) | ![Venues and events](https://img.shields.io/badge/Venues_and_events-F08C00?style=flat-square) | venues, events | FR-09 – FR-12 | Q-04, Q-05 | [`muhammet_events.sql`](db/sql/muhammet_events.sql) |
| **Ahmet Arif Akçay** · [@chillingXD](https://github.com/chillingXD) | ![Registrations and event games](https://img.shields.io/badge/Registrations_and_event_games-9C36B5?style=flat-square) | event_registrations, event_games | FR-13 – FR-16 | Q-06, Q-07 | [`ahmet_registrations.sql`](db/sql/ahmet_registrations.sql) |
| **Efe Bekteş** · [@itu-itis25-bektes23](https://github.com/itu-itis25-bektes23) | ![Plays and reviews](https://img.shields.io/badge/Plays_and_reviews-E03131?style=flat-square) | play_sessions, play_results, game_reviews | FR-17 – FR-20 | Q-08, Q-09 | [`efe_plays.sql`](db/sql/efe_plays.sql) |

Contact: tamar24@itu.edu.tr · okutano24@itu.edu.tr · boler24@itu.edu.tr · akcaya24@itu.edu.tr · bektes23@itu.edu.tr

What each member has delivered, by merged pull request:
[Contributions](docs/Team-and-Workflow.md#contributions).

## 🎓 How to cite

Use **Cite this repository** in the sidebar of the GitHub page, or the metadata in
[`CITATION.cff`](CITATION.cff).

<details>
<summary><b>BibTeX</b></summary>

```bibtex
@software{tabletop_nights_2026,
  author       = {Tamar, Harun Yahya and Okutan, Osman Nurullah and B{\"o}ler, Muhammet and
                  Ak{\c{c}}ay, Ahmet Arif and Bekte{\c{s}}, Efe},
  title        = {{TableTop Nights}: Board Game Community and Game Night Organizer},
  year         = {2026},
  organization = {Istanbul Technical University},
  note         = {Term project, BBF 302E Database Systems, Fall 2026},
  url          = {https://github.com/haruntamar/tabletop-nights}
}
```

</details>

## 📅 Roadmap

```mermaid
flowchart LR
    M1(["✅ Milestone 1<br/>proposal"]):::shared --> M2(["✅ Milestone 2<br/>database design"]):::shared
    M2 --> P["✅ 4 Dec<br/>plays, statistics, reviews"]:::plays
    P --> D6["6 – 7 Dec<br/>login, profile, admin"]:::accounts
    D6 --> D8a["8 Dec<br/>venues and events"]:::events
    D8a --> D8b["8 Dec<br/>categories, 500 games"]:::catalog
    D8b --> D9["9 Dec<br/>registrations, waitlist"]:::regs
    D9 --> M3(["11 Dec, 23:59<br/>Milestone 3: working app"]):::shared
    M3 --> M4(["22 Dec<br/>Milestone 4: demo"]):::shared
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

| Milestone | Deliverable | Date | Status |
|---|---|---|---|
| 1 | [Project proposal](docs/milestones/milestone1.pdf) | Oct 2026 | ![submitted][submitted] |
| 2 | [Database design report](docs/milestones/BBF302E_Milestone2_ASLANLAR.pdf): ER diagram, relational schema, CRUD and query plan | Nov 2026 | ![submitted][submitted] |
| 3 | Working application: every feature area connected to Flask pages | 11 Dec 2026 | ![in progress][building] |
| 4 | Demo and documentation | 22 Dec 2026 | ![planned][planned] |

[submitted]: https://img.shields.io/badge/submitted-2F9E44?style=flat-square
[planned]: https://img.shields.io/badge/planned-868E96?style=flat-square

## 📚 Documentation

| Page | The question it answers |
|---|---|
| 🚀 [Getting started](docs/Getting-Started.md) | How do I install and run it, and what do I do when setup fails? |
| 🧱 [Architecture](docs/Architecture.md) | How does a request travel from the browser to PostgreSQL and back? |
| 💾 [Database schema](docs/Database-Schema.md) | Which tables, constraints and delete rules exist, and why? |
| 🎫 [Registrations and waitlist](docs/Registrations-and-Waitlist.md) | How can an event never be overbooked, and who gets a freed seat? |
| 🔎 [SQL queries](docs/SQL-Queries.md) | What do Q-01 – Q-09 compute, and with which SQL techniques? |
| 🧭 [Routes](docs/Routes.md) | Which URLs exist, and who may open them? |
| 👥 [Team and workflow](docs/Team-and-Workflow.md) | Who owns what, and how does a change reach `main`? |
| ✅ [Test scenarios](docs/test-scenarios.md) | How is each functional requirement checked by hand? |
| 📝 [Work plan](docs/PLAN.md) | What is done, what is open, and who does it by when? |

Rules for contributors and AI tools: [CONTRIBUTING.md](.github/CONTRIBUTING.md) · [AGENTS.md](AGENTS.md) ·
[AI usage reporting](docs/ai-usage/README.md).

---

<div align="center">
<sub>
Made by team ASLANLAR at Istanbul Technical University · BBF 302E Database Systems · Fall 2026<br>
<a href="#-see-it">Back to top</a>
</sub>
</div>
