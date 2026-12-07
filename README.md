<div align="center">

<a href="#see-it">
  <img src="docs/assets/hero.svg" width="100%"
       alt="TableTop Nights, board game nights in Istanbul. Members bring their games, hosts open a table, and every play is recorded with its winner.">
</a>

[![CI](https://github.com/haruntamar/tabletop-nights/actions/workflows/ci.yml/badge.svg)](https://github.com/haruntamar/tabletop-nights/actions/workflows/ci.yml)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Flask 3.1](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![Raw SQL, no ORM](https://img.shields.io/badge/SQL-hand--written%2C%20no%20ORM-2F9E44)
[![Last commit](https://img.shields.io/github/last-commit/haruntamar/tabletop-nights?color=7c9bff)](https://github.com/haruntamar/tabletop-nights/commits/main)
[![Pull requests](https://img.shields.io/github/issues-pr-closed/haruntamar/tabletop-nights?label=pull%20requests&color=c77dff)](https://github.com/haruntamar/tabletop-nights/pulls?q=is%3Apr+is%3Aclosed)

**[See it](#see-it)**&emsp;**[Run it](#run-it)**&emsp;[What is worth a look](#what-is-worth-a-look)&emsp;[Features](#features)&emsp;[Architecture](#architecture)&emsp;[Data model](#data-model)&emsp;[Team](#team)&emsp;[Documentation](#documentation)

</div>

TableTop Nights is where a board game community keeps its games, its game nights and its scores. Members
list the games they own, hosts open a game night with a number of seats, members register for a seat and
wait on the waitlist when the table is full, and afterwards the participants record what was played and
who won.

It is the term project of team ASLANLAR for BBF 302E Database Systems, so the database does the work.
Thirteen normalized tables, constraints and a trigger enforce the rules, transactions with row locks keep
simultaneous registrations correct, and nine complex queries answer the questions the pages ask.

> [!IMPORTANT]
> Every statement in this repository is **hand-written, parameterized SQL** run through psycopg2. There is
> no ORM and no query builder. CI loads the schema and the sample data into a fresh PostgreSQL 16 and runs
> every SQL file and every test on each pull request.

## See it

Twenty screenshots of the running application with the sample data. The home page comes first, then the pages
of two areas, plays and reviews, and the catalog with the collections.

### The home page

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/app-home-dark.png">
  <img src="docs/assets/app-home-light.png" width="100%"
       alt="The home page of the application, with the heading Board game nights in Istanbul, What to play tonight with a die that shows the chosen number of players and a suggested game, and one number for each area of the project.">
</picture>

<table>
  <tr>
    <td width="50%"><img src="docs/assets/app-nights.png" width="100%"
        alt="Upcoming game nights as round tables with one dot per seat. Filled dots are confirmed registrations, and each table shows its free seats and its waitlist."></td>
    <td width="50%"><img src="docs/assets/app-board.png" width="100%"
        alt="The nineteen most played games as a board of hexagons, coloured from cool to warm by the number of plays."></td>
  </tr>
  <tr>
    <td align="center"><b>Upcoming game nights.</b> Each dot is a seat. Free seats are computed, never stored.</td>
    <td align="center"><b>Most played games.</b> Q-08, with four CTEs and <code>RANK()</code>.</td>
  </tr>
  <tr>
    <td><img src="docs/assets/app-season.png" width="100%"
        alt="A calendar of the plays of the last 26 weeks, one square a day, brighter for more plays."></td>
    <td><img src="docs/assets/app-results.png" width="100%"
        alt="The latest plays with their winners, and the eight members with the most wins."></td>
  </tr>
  <tr>
    <td align="center"><b>Plays in the last 26 weeks.</b> One square is one day.</td>
    <td align="center"><b>Latest plays and most wins.</b> Each game links to the play and its scores.</td>
  </tr>
</table>

<sub>Screenshots of the running application with the sample data, taken by <code>python scripts/screenshots.py</code>.
Every dot, tile and square is a row from the database, and every section has a <b>Show the SQL</b> button
for the statement behind it.</sub>

### Plays and reviews

Seven pages of FR-17 – FR-20, as the most active member, the host of a game night, a member who has played a
game without reviewing it, and an admin see them. The Screenshots workflow took them from the seeded database
on 7 December.

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/milestone3/screenshots/01-dashboard.png" width="100%"
        alt="The dashboard of the most active member, with plays, wins, win rate and different games, the upcoming and past game nights, and the plays and wins per game."></td>
    <td width="50%" valign="top"><img src="docs/milestone3/screenshots/05-most-played.png" width="100%"
        alt="The most played games ranked by plays, with the average number of players, the members with most wins and the last play of each game."></td>
  </tr>
  <tr>
    <td align="center"><b>My dashboard.</b> Plays, wins and win rate, my game nights, and my plays per game (Q-09).</td>
    <td align="center"><b>Most played games, the full list.</b> Ranked by plays, with the members who win them most (Q-08).</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/milestone3/screenshots/02-event-plays.png" width="100%"
        alt="The eight plays of one game night, with start time, game, players, minutes and winner, and the Record a play button for its host."></td>
    <td width="50%" valign="top"><img src="docs/milestone3/screenshots/04-play-detail.png" width="100%"
        alt="One play of Sushi Go! with the score of each of its five players, the Winner badge, and Edit and Delete."></td>
  </tr>
  <tr>
    <td align="center"><b>The plays of a game night.</b> What was played, by how many, and who won. The host records a play here.</td>
    <td align="center"><b>One play.</b> Every player's score and the winner, with Edit and Delete for the host and the recorder.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/milestone3/screenshots/03-record-play-validation.png" width="100%"
        alt="The form to record a play after a tie without a chosen winner. The message Choose the winner stands above the form, and the scores that were typed are kept."></td>
    <td width="50%" valign="top"><img src="docs/milestone3/screenshots/06-game-statistics-review-form.png" width="100%"
        alt="The plays and reviews of Exploding Kittens for a member who has played it, with its statistics, its latest plays and the review form."></td>
  </tr>
  <tr>
    <td align="center"><b>Recording a play.</b> After a tie the form asks who won, keeps what was typed and saves nothing.</td>
    <td align="center"><b>A game's plays and reviews.</b> Statistics, the latest plays, and the review form for a member who has played it.</td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/milestone3/screenshots/07-game-statistics-admin.png" width="60%"
        alt="The same page for an admin, with Remove next to every review."></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><b>The same page for an admin.</b> Remove next to every review.</td>
  </tr>
</table>

### The catalog and the collections

Seven pages of FR-05 – FR-08, taken by Osman on 5 December. They show the pages before the wording pass of
6 December (#74), so some labels and the sample names differ from the application today.

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/milestone3/screenshots/osman-01-catalog-search.png" width="100%"
        alt="The game catalog searched for 4 players, at most 60 minutes and the Family category, with year, players, minutes, age, owners and rating of each game."></td>
    <td width="50%" valign="top" align="center"><img src="docs/milestone3/screenshots/osman-07-catalog-360px.png" width="240"
        alt="The game catalog on a phone, 360 pixels wide, with the search fields stacked above the list."></td>
  </tr>
  <tr>
    <td align="center"><b>Searching the catalog.</b> For 4 players, at most 60 minutes, in Family (Q-03).</td>
    <td align="center"><b>On a phone.</b> The catalog at 360 px width (NFR-04).</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/milestone3/screenshots/osman-02-game-guest.png" width="100%"
        alt="The catalog page of Catan for a guest, with its details, its play statistics and the number of owners but no list of them."></td>
    <td width="50%" valign="top"><img src="docs/milestone3/screenshots/osman-03-game-admin.png" width="100%"
        alt="The catalog page of Catan for an admin, with Edit and Delete, and its fifteen owners with their district and the condition of their copy."></td>
  </tr>
  <tr>
    <td align="center"><b>A game for a guest.</b> How many members own it, but not who.</td>
    <td align="center"><b>The same game for an admin.</b> Edit, Delete, and every owner with district and condition.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/milestone3/screenshots/osman-04-game-form-errors.png" width="100%"
        alt="The form to add a game, with the message Max players cannot be less than min players under the Max players field."></td>
    <td width="50%" valign="top"><img src="docs/milestone3/screenshots/osman-05-categories-duplicate.png" width="100%"
        alt="The categories page for an admin, refusing a new category named Strategy because it exists already."></td>
  </tr>
  <tr>
    <td align="center"><b>Adding a game.</b> The error stands under the field that caused it (NFR-04).</td>
    <td align="center"><b>Categories.</b> A name that exists already is refused (UNIQUE).</td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/milestone3/screenshots/osman-06-my-collection.png" width="60%"
        alt="The collection of the demo member, seventeen copies with their condition, a note and the date they were added."></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><b>My collection.</b> The copies a member owns, with condition and note.</td>
  </tr>
</table>

## Run it

You need Python 3.11 or newer and a running Docker.

```bash
git clone https://github.com/haruntamar/tabletop-nights.git && cd tabletop-nights
pip install -r app/requirements.txt
./scripts/dev.sh start        # on Windows scripts\dev start
```

That starts PostgreSQL 16, creates the 13 tables, loads over 8,000 rows of sample data and serves the
application at <http://127.0.0.1:5000>. Log in as `demo`, an ordinary member, or as `admin`.

### Step by step

You need Python 3.11 or newer and Docker Desktop, or a PostgreSQL 16 of your own.

**Windows, in PowerShell**

```powershell
pip install -r app/requirements.txt
copy app\.env.example .env
docker compose -f db/docker-compose.yml up -d   # PostgreSQL 16 on localhost:5432, user, password and database "tabletop"
python db/seed.py             # creates the 13 tables (db/schema.sql) and loads the sample data
python -m app                 # http://127.0.0.1:5000
python -m pytest              # the tests, which need the seeded database
```

**macOS and Linux**

```bash
pip install -r app/requirements.txt
cp app/.env.example .env
docker compose -f db/docker-compose.yml up -d
python db/seed.py
python -m app
python -m pytest
```

> [!TIP]
> After the first `pip install`, one command does the rest. `scripts\dev start` on Windows, or
> `./scripts/dev.sh start` on macOS and Linux, starts the database, loads the sample data when the tables
> are missing, and runs Flask.

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | `admin` |
| `demo` | `demo123` | `user` |
| any other sample member | `password123` | `user` |

> [!NOTE]
> **Log in** in the navigation bar opens the login page (`/auth/login`), for the username or e-mail and the
> password above. Four generated members are suspended on purpose (FR-04), and the login page says so.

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

On macOS and Linux the same commands are `./scripts/dev.sh start`, `./scripts/dev.sh db` and so on.

</details>

<details>
<summary><b>Without the shortcut</b>, the SQL shell, a member's SQL file and fresh data</summary>

Open a SQL shell on the database.

```powershell
docker exec -it tabletop_db psql -U tabletop -d tabletop
```

Run a member's SQL file. Its write operations are wrapped in `BEGIN ... ROLLBACK`, so the data does not
change.

```powershell
cmd /c "docker exec -i tabletop_db psql -U tabletop -d tabletop < db\sql\osman_catalog.sql"
```

```bash
docker exec -i tabletop_db psql -U tabletop -d tabletop < db/sql/osman_catalog.sql
```

`python db/seed.py` can be run again at any time. It drops and recreates every table and, with its fixed
random seed, produces the same data each time, with dates around the day it runs. It works in one
transaction, so it inserts everything or nothing.

</details>

Setup problems and their fixes are in [Getting started](docs/Getting-Started.md).

## What is worth a look

| What | Where |
|---|---|
| **A home page drawn from live data.** Seat maps of the upcoming game nights, the most played games as a board, a calendar of plays, and What to play tonight, which suggests a game that a member owns. Every section can show the SQL behind it, and the page says how many queries it ran and how long they took. | [`app/main/`](app/main) |
| **A game night is never overbooked.** When two members ask for the last seat at the same moment, one row lock decides, and the other member joins the waitlist. | [Registrations and waitlist](docs/Registrations-and-Waitlist.md) |
| **The rules live in the database.** CHECK and UNIQUE constraints, delete rules that keep shared history, and a trigger for the one rule that spans two tables. | [Database schema](docs/Database-Schema.md) |
| **Nine complex queries, explained.** CTEs, window functions and a self-join, each with the question it answers and the reason it is written that way. | [SQL queries](docs/SQL-Queries.md) |
| **Tested on a real PostgreSQL.** The seed, every SQL file, the pages, and even the SQL inside the test scenarios run in CI. | [`tests/`](tests) |
| **Built as a team.** One owner per area, an issue for every task, reviewed pull requests, and AI use reported instead of hidden. | [Team and workflow](docs/Team-and-Workflow.md) |

## How a game night works

One evening, from an account to a score sheet. The colours are the five areas of the project, and each
area has one owner. Every diagram in this repository uses the same colours.

```mermaid
flowchart LR
    A(["Create an account"]):::accounts --> B["Add the games<br/>you own"]:::catalog
    B --> C["Host a game night<br/>at a venue"]:::events
    C --> D{"Is a seat<br/>free?"}:::regs
    D -- yes --> E["Confirmed"]:::regs
    D -- no --> F["On the waitlist"]:::regs
    F -. "someone cancels" .-> E
    E --> G["Bring games<br/>to the night"]:::regs
    G --> H["Record the plays<br/>and their scores"]:::plays
    H --> I["Statistics, dashboard<br/>and reviews"]:::plays
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

![Accounts and admin](https://img.shields.io/badge/Accounts_and_admin-Harun-4263EB?style=flat-square)
![Catalog and collections](https://img.shields.io/badge/Catalog_and_collections-Osman-0CA678?style=flat-square)
![Venues and events](https://img.shields.io/badge/Venues_and_events-Muhammet-F08C00?style=flat-square)
![Registrations and event games](https://img.shields.io/badge/Registrations_and_event_games-Ahmet-9C36B5?style=flat-square)
![Plays and reviews](https://img.shields.io/badge/Plays_and_reviews-Efe-E03131?style=flat-square)

## Features

| Area | What a member can do | Requirements | Queries | SQL | Pages |
|---|---|---|---|:---:|:---:|
| **Home** | See the upcoming game nights seat by seat, the most played games, the plays of the last 26 weeks, the latest plays and the members with the most wins, and get a suggestion of what to play tonight. | | Q-08 and seven other queries | ![done][done] | ![live][live] |
| **Game catalog** | Browse and search 519 real games by name, player count, playing time, age and category. Admins manage the games and the categories. | FR-05, FR-06, FR-08 | Q-03 | ![done][done] | ![live][live] |
| **Collections** | Keep the copies you own with their condition and a note, and see who owns a game. | FR-07, FR-08 | | ![done][done] | ![live][live] |
| **Plays and reviews** | Record a play with its players, scores and winner, see the statistics of a game and a personal dashboard, and review the games you have played. | FR-17 – FR-20 | Q-08, Q-09 | ![done][done] | ![live][live] |
| **Accounts and admin** | Register, log in, edit the profile, change the password and delete the account. Admins suspend members and read activity reports. | FR-01 – FR-04 | Q-01, Q-02 | ![done][done] | ![in progress][building] |
| **Venues and events** | Create venues and game nights, edit or cancel them, and find upcoming game nights with free seats. | FR-09 – FR-12 | Q-04, Q-05 | ![done][done] | ![in progress][building] |
| **Registrations and event games** | Register for a game night, wait on the waitlist when it is full and move up when a seat frees up. Hosts mark attendance and approve the games members bring. | FR-13 – FR-16 | Q-06, Q-07 | ![done][done] | ![in progress][building] |

On `main`, all 20 functional requirements have their SQL and 8 have their pages. All nine complex queries
are written, and three of them are behind a page. The open tasks, each with an owner and a target date,
are in the [work plan](docs/PLAN.md) and on the [project board](https://github.com/users/haruntamar/projects/1).

[done]: https://img.shields.io/badge/done-2F9E44?style=flat-square
[live]: https://img.shields.io/badge/live-2F9E44?style=flat-square
[building]: https://img.shields.io/badge/in_progress-F08C00?style=flat-square

## Architecture

```mermaid
flowchart LR
    U(["Browser"]):::shared -- HTTP --> R

    subgraph APP["The Flask application in app/"]
        direction TB
        R["Routes<br/>one blueprint per area"]:::shared
        R --> T["Jinja2 templates<br/>Bootstrap 5"]:::shared
        R --> Q["queries.py<br/>all SQL of the area"]:::shared
        Q --> H["db.py<br/>one connection per request"]:::shared
    end

    H -- "psycopg2, parameterized SQL" --> DB[("PostgreSQL 16<br/>13 tables, constraints, a trigger")]:::db
    S["db/seed.py<br/>schema and sample data"]:::shared --> DB
    F["db/sql/*.sql<br/>CRUD and Q-01 – Q-09"]:::shared -. "the same statements,<br/>runnable in psql" .-> DB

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
[Architecture](docs/Architecture.md).

## Data model

The 13 tables belong to five areas. An arrow points from a foreign key to the table it references. A
dotted arrow is a nullable reference that is set to `NULL` when the member is deleted, so shared history
survives.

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
[Database schema](docs/Database-Schema.md). The nine complex queries are in [SQL queries](docs/SQL-Queries.md),
the rules of registrations and the waitlist in [Registrations and waitlist](docs/Registrations-and-Waitlist.md),
and the names the screens use for each table in the [Glossary](docs/Glossary.md).

The sample data of `python db/seed.py`, 8,580 rows in total.

| What | Rows | Table |
|---|---:|---|
| Members | 100 | `users`, `user_profiles` |
| Games, in 20 categories | 519 | `games`, `categories`, `game_categories` |
| Copies in the members' collections | 1,142 | `collection_items` |
| Venues | 50 | `venues` |
| Game nights | 200 | `events` |
| Registrations | 1,965 | `event_registrations` |
| Games brought to game nights | 626 | `event_games` |
| Plays | 539 | `play_sessions` |
| Players of those plays, with their scores | 1,945 | `play_results` |
| Reviews | 416 | `game_reviews` |

The seed draws from a fixed random seed, so these counts are the same on every day it runs. Only the
dates move with the day, so that there are always game nights to come and plays of the last months.

## Repository layout

Six folders. `app/` holds the Flask application, `db/` the schema, the sample data and the SQL files,
then `tests/`, `docs/`, `scripts/` and `.github/`.

<details>
<summary><b>The whole tree</b></summary>

```
tabletop-nights/
├── app/                      the Flask application
│   ├── __init__.py           application factory, blueprints, date filters
│   ├── __main__.py           starts the development server (python -m app)
│   ├── db.py                 one connection per request and the query helpers (raw SQL)
│   ├── auth_helpers.py       current member, login_required, admin_required
│   ├── main/                 home page drawn from live data, What to play tonight (/suggest)
│   ├── auth/                 register, log in and out, profile and password (FR-01 – FR-03)
│   ├── admin/                members (Q-01, FR-04) and the monthly report (Q-02)
│   ├── catalog/              game catalog, search (Q-03), admin game CRUD
│   ├── collection/           personal collections CRUD
│   ├── events/               venues, game nights, upcoming list (Q-04), venue popularity (Q-05)
│   ├── registrations/        seats, waitlist (Q-06), attendance (Q-07), brought games
│   ├── plays/                plays, dashboard (Q-09), statistics (Q-08), reviews
│   │   └── queries.py        all SQL of the area (the convention for every blueprint)
│   ├── static/               the theme (css/app.css) and the scripts of the pages
│   ├── templates/            Jinja2 templates (base.html and one folder per blueprint)
│   ├── requirements.txt      Python dependencies
│   └── .env.example          settings template, copied to .env in the root
├── db/                       everything about the database
│   ├── schema.sql            13 tables, keys, CHECK and UNIQUE constraints, capacity trigger, indexes
│   ├── seed.py               sample data (Faker tr_TR and a real game list), fixed seed
│   ├── data/                 categories.csv and games.csv (the real board game catalog)
│   ├── sql/                  each member's CRUD operations and complex queries (runnable with psql)
│   └── docker-compose.yml    PostgreSQL 16
├── tests/                    pytest tests of the pages, the home page, the plays, the catalog and the scenario SQL
├── docs/                     everything to read
│   ├── *.md                  documentation pages (also the source of the GitHub wiki)
│   ├── Glossary.md           the names, dates, numbers, shapes and colours of the interface
│   ├── PLAN.md               progress and work plan
│   ├── test-scenarios.md     one manual scenario per functional requirement
│   ├── assets/               banner, figures and screenshots
│   ├── milestones/           Milestone 1 proposal, Milestone 2 and 3 reports
│   ├── milestone3/           report sections of the members, screenshots and the evidence of the report
│   └── ai-usage/             AI usage rules (README.md) and one log per member
├── scripts/                  dev shortcut (dev.cmd, dev.ps1, dev.sh), wiki publishing, screenshots, report evidence
├── .github/                  CI and screenshot workflows, CODEOWNERS, CONTRIBUTING.md, issue and pull request templates
├── README.md
├── CITATION.cff              how to cite the project
├── AGENTS.md                 rules for AI coding agents
└── CLAUDE.md                 points Claude Code to AGENTS.md
```

</details>

## Team

| Member | Contact | Area | Tables | Requirements | Queries | SQL file |
|---|---|---|---|---|---|---|
| **Harun Yahya Tamar**, team leader | [@haruntamar](https://github.com/haruntamar)<br>tamar24@itu.edu.tr | ![Accounts and admin](https://img.shields.io/badge/Accounts_and_admin-4263EB?style=flat-square) | users, user_profiles | FR-01 – FR-04 | Q-01, Q-02 | [`harun_accounts.sql`](db/sql/harun_accounts.sql) |
| **Osman Nurullah Okutan** | [@OsmanNurullahOkutan](https://github.com/OsmanNurullahOkutan)<br>okutano24@itu.edu.tr | ![Catalog and collections](https://img.shields.io/badge/Catalog_and_collections-0CA678?style=flat-square) | games, categories, game_categories, collection_items | FR-05 – FR-08 | Q-03 | [`osman_catalog.sql`](db/sql/osman_catalog.sql) |
| **Muhammet Böler** | [@muhammetboler7](https://github.com/muhammetboler7)<br>boler24@itu.edu.tr | ![Venues and events](https://img.shields.io/badge/Venues_and_events-F08C00?style=flat-square) | venues, events | FR-09 – FR-12 | Q-04, Q-05 | [`muhammet_events.sql`](db/sql/muhammet_events.sql) |
| **Ahmet Arif Akçay** | [@chillingXD](https://github.com/chillingXD)<br>akcaya24@itu.edu.tr | ![Registrations and event games](https://img.shields.io/badge/Registrations_and_event_games-9C36B5?style=flat-square) | event_registrations, event_games | FR-13 – FR-16 | Q-06, Q-07 | [`ahmet_registrations.sql`](db/sql/ahmet_registrations.sql) |
| **Efe Bekteş** | [@itu-itis25-bektes23](https://github.com/itu-itis25-bektes23)<br>bektes23@itu.edu.tr | ![Plays and reviews](https://img.shields.io/badge/Plays_and_reviews-E03131?style=flat-square) | play_sessions, play_results, game_reviews | FR-17 – FR-20 | Q-08, Q-09 | [`efe_plays.sql`](db/sql/efe_plays.sql) |

What each member has delivered, pull request by pull request, is in
[Contributions](docs/Team-and-Workflow.md#contributions).

## Roadmap

```mermaid
flowchart LR
    M1(["Milestone 1, proposal<br/>done"]):::shared --> M2(["Milestone 2, database design<br/>done"]):::shared
    M2 --> P["Plays, statistics, reviews<br/>done 4 Dec"]:::plays
    P --> C["Catalog and collections<br/>done 5 Dec"]:::catalog
    C --> A["Login, profile, admin<br/>6–7 Dec"]:::accounts
    A --> E["Venues and game nights<br/>8–9 Dec"]:::events
    E --> R["Registrations and waitlist<br/>9 Dec"]:::regs
    R --> M3(["Milestone 3, working application<br/>11 Dec, 23:59"]):::shared
    M3 --> M4(["Milestone 4, demo<br/>22 Dec"]):::shared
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
| 2 | [Database design report](docs/milestones/BBF302E_Milestone2_ASLANLAR.pdf) with the ER diagram, the relational schema and the CRUD and query plan | Nov 2026 | ![submitted][submitted] |
| 3 | [Progress report](docs/milestones/BBF302E_Milestone3_ASLANLAR.docx) with the [database and Flask evidence](docs/milestone3/evidence), and the working application with every area connected to Flask pages | 11 Dec 2026 | ![in progress][building] |
| 4 | Demo and documentation | 22 Dec 2026 | ![planned][planned] |

[submitted]: https://img.shields.io/badge/submitted-2F9E44?style=flat-square
[planned]: https://img.shields.io/badge/planned-868E96?style=flat-square

## Documentation

| Page | The question it answers |
|---|---|
| [Getting started](docs/Getting-Started.md) | How do I install and run it, and what do I do when setup fails? |
| [Architecture](docs/Architecture.md) | How does a request travel from the browser to PostgreSQL and back? |
| [Database schema](docs/Database-Schema.md) | Which tables, constraints and delete rules exist, and why? |
| [Registrations and waitlist](docs/Registrations-and-Waitlist.md) | How is a game night never overbooked, and who gets a freed seat? |
| [SQL queries](docs/SQL-Queries.md) | What do Q-01 – Q-09 compute, and with which SQL techniques? |
| [Routes](docs/Routes.md) | Which URLs exist, and who may open them? |
| [Glossary](docs/Glossary.md) | Which word means what, and how are dates, numbers and corners drawn? |
| [Team and workflow](docs/Team-and-Workflow.md) | Who owns what, and how does a change reach `main`? |
| [Test scenarios](docs/test-scenarios.md) | How is each functional requirement checked by hand? |
| [Work plan](docs/PLAN.md) | What is done, what is open, and who does it by when? |

The rules for contributors and AI tools are in [CONTRIBUTING.md](.github/CONTRIBUTING.md),
[AGENTS.md](AGENTS.md) and [AI usage reporting](docs/ai-usage/README.md).

## How to cite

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

---

<div align="center">
<sub>
Made by team ASLANLAR for BBF 302E Database Systems at Istanbul Technical University, Fall 2026<br>
<a href="#see-it">Back to the screenshots</a>
</sub>
</div>
