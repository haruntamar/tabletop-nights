# 🏗️ Architecture

TableTop Nights is a server-rendered Flask application. Every page is a Jinja2 template filled with rows
that come straight from hand-written SQL.

## Overview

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

## Life of a request

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser
    participant V as Blueprint view
    participant A as auth_helpers
    participant D as db.py
    participant P as PostgreSQL

    B->>V: GET /games/?players=4
    V->>A: current_user()
    A->>D: query_one(SELECT ... WHERE user_id = %s)
    D->>P: open connection, SET TIME ZONE, run SQL
    P-->>D: row
    V->>D: query_all(Q-03 with parameters)
    D->>P: run SQL on the same connection
    P-->>D: rows as dicts
    V-->>B: rendered Jinja2 template
    Note over D,P: at the end of the request the connection is closed,<br/>after a rollback if the request failed
```

## Application layers

### Application factory: `app/__init__.py`

`create_app()` reads `DATABASE_URL` and `SECRET_KEY` from the environment (`.env` through python-dotenv),
registers the database teardown, makes `current_user` available in every template, registers the
blueprints, and adds the `dt` template filter that prints timestamps as `DD.MM.YYYY HH:MM`.

### Database access: `app/db.py`

One psycopg2 connection per request, stored on Flask's `g` and opened on first use with the session time
zone set to `Europe/Istanbul`.

| Helper | Use |
|---|---|
| `query_all(sql, params)` | SELECT, returns all rows as dicts |
| `query_one(sql, params)` | SELECT, returns the first row as a dict or `None` |
| `execute(sql, params, returning=False)` | One INSERT / UPDATE / DELETE, then commit. Returns the row count, or the `RETURNING` row |
| `get_db()` | The raw connection, for operations that need several statements in **one transaction** |

Rules that hold everywhere:

- Values always go in as parameters (`%s` or `%(name)s`). SQL is never built by formatting user input into
  a string.
- A user action that changes more than one table runs in one transaction: open a cursor on `get_db()`, run
  the statements, commit once, roll back on error. Creating a game with its categories
  (`app/catalog/__init__.py`) is the reference example.
- Constraint violations from PostgreSQL (UNIQUE, CHECK, RESTRICT, the capacity trigger) are caught as
  `psycopg2.Error` and shown to the user as a flash message. The database is the last line of defence, not
  the form.

### Authentication helpers: `app/auth_helpers.py`

| Helper | Behaviour |
|---|---|
| `current_user()` | Reads `session["user_id"]` and returns the user with role and display name, or `None` |
| `@login_required` | Redirects to the login page unless an active user is logged in |
| `@admin_required` | Redirects anonymous visitors to the login page and answers 403 for non-admins |

The temporary `dev` blueprint stores a chosen `user_id` in the session. The real `auth` blueprint only
needs to set the same session key, so no other blueprint has to change when it arrives.

### Blueprints

One blueprint per feature area, each a package under `app/` with its templates in
`app/templates/<blueprint>/`.

| Blueprint | URL prefix | Owner | Status |
|---|---|---|---|
| `main` | `/` | shared | ✅ |
| `catalog` | `/games` | Osman Nurullah Okutan | ✅ |
| `collection` | `/collection` | Osman Nurullah Okutan | ✅ |
| `dev` | `/dev` | shared, temporary | ✅ to be removed |
| `auth`, `admin` | | Harun Yahya Tamar | 🚧 |
| `events` | | Muhammet Böler | 🚧 |
| `registrations` | | Ahmet Arif Akçay | 🚧 |
| `plays` | | Efe Bekteş | 🚧 |

The full URL list is on the [Routes](Routes.md) page.

### Templates

`app/templates/base.html` holds the navigation bar, the flash messages and the Bootstrap 5 stylesheet.
Every page extends it and fills the `title` and `content` blocks.

## Project structure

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
└── PLAN.md                   progress and Milestone 3 work plan
```

### Where the SQL lives

Each statement exists in two places on purpose:

- `sql/<member>_<area>.sql` is the demonstration copy. It runs in `psql` from top to bottom, wraps writes
  in `BEGIN ... ROLLBACK`, and shows constraints rejecting bad data. CI runs every one of these files.
- The blueprint holds the same statement with `%s` parameters, ending in a commit.

## Adding a feature area

1. Create the package `app/<area>/__init__.py` with `bp = Blueprint("<area>", __name__, url_prefix="/<area>")`.
2. Write the views. Import `query_all`, `query_one`, `execute` and `get_db` from `..db`, and
   `login_required` / `admin_required` from `..auth_helpers`.
3. Put the templates in `app/templates/<area>/` and extend `base.html`.
4. Register the blueprint in `create_app()` and add its link to the navigation bar in `base.html`. Both are
   shared files, so this step goes through a `chore/` branch or the owner's review
   (see [Team and workflow](Team-and-Workflow.md)).
5. Add a smoke test in `tests/` and run `python -m pytest`.

## Quality checks

`.github/workflows/ci.yml` runs on every pull request and on pushes to `main`. It starts a fresh
PostgreSQL 16, checks that the application imports, loads the schema and the sample data, runs every file
in `sql/` with `ON_ERROR_STOP`, and runs the smoke tests.
