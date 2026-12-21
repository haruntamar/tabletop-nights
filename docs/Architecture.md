# 🧱 Architecture

TableTop Nights is a server-rendered Flask application. Every page is a Jinja2 template filled with rows
that come straight from hand-written SQL.

## Overview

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

Three rules hold in every layer:

> [!IMPORTANT]
> 1. **Values are parameters.** SQL is never built by formatting user input into a string.
> 2. **Writes that belong together are one transaction.** They are all saved or none is.
> 3. **The database is the last line of defence.** A form check is a courtesy; the constraint is the rule.

## Life of a request

Recording a play (FR-17) touches every layer, including a transaction that can fail. The red band is the
transaction: whatever happens inside it is saved completely or not at all.

```mermaid
sequenceDiagram
    autonumber
    actor U as Host
    box rgba(134,142,150,0.15) Flask application
        participant R as plays route
        participant Q as plays/queries.py
        participant D as db.py
    end
    participant P as PostgreSQL

    U->>R: POST /plays/events/5/new
    R->>Q: get_event(5, user)
    Q->>D: query_one(EVENT_SQL, params)
    D->>P: open the connection, SET TIME ZONE, SELECT
    P-->>R: event with has_started and user_took_part
    R->>Q: record_play(event, user, game, players, winner)
    rect rgba(224,49,49,0.12)
        Note over Q,P: one transaction
        Q->>P: SELECT the player range of the game
        Q->>P: INSERT INTO play_sessions ... RETURNING session_id
        Q->>P: INSERT INTO play_results, one row per player
        alt every chosen player is a participant
            Q->>P: COMMIT
        else a rule is broken
            Q->>P: ROLLBACK
        end
    end
    Q-->>R: session_id, or PlayError with the reason
    R-->>U: redirect to the play, or the form with a message
    Note over D,P: the connection is closed when the request ends
```

## The transaction pattern

Every multi-statement write in the project has this shape. `record_play()` in `app/plays/queries.py` and
`create_game()` in `app/catalog/queries.py` are two examples.

```mermaid
flowchart LR
    A["get_db()<br/>the connection of the request"]:::shared --> B["Statement 1"]:::db
    B --> C["Statement 2 …"]:::db
    C --> D{"Did every statement run,<br/>and does every rule hold?"}:::shared
    D -- yes --> E(["db.commit()<br/>everything is saved"]):::db
    D -- "no" --> F(["db.rollback()<br/>nothing is saved"]):::shared
    F --> G["Flash the reason,<br/>show the form again"]:::shared
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

"No" has two sources. PostgreSQL raises a `psycopg2.Error` when a UNIQUE, CHECK or foreign-key constraint
or the capacity trigger rejects a row. The application raises its own exception when a rule that spans
rows does not hold, for example when the number of inserted result rows is smaller than the number of
chosen players, which means someone was not a participant of the event.

## Blueprints

One blueprint per feature area, each a package under `app/` with its templates in
`app/templates/<blueprint>/`. Colour shows the owner.

```mermaid
flowchart TB
    subgraph LIVE["Live on main"]
        direction LR
        main["main<br/>/"]:::shared
        auth["auth · admin<br/>/auth · /admin"]:::accounts
        catalog["catalog<br/>/games"]:::catalog
        collection["collection<br/>/collection"]:::catalog
        events["events<br/>/venues · /events"]:::events
        regs["registrations<br/>/events/‹id›/…"]:::regs
        plays["plays<br/>/plays"]:::plays
    end

    main --> MQ["main/queries.py"]:::shared
    auth --> AQ["auth/queries.py<br/>admin/queries.py"]:::accounts
    catalog --> CQ["catalog/queries.py"]:::catalog
    collection --> LQ["collection/queries.py"]:::catalog
    events --> EQ["events/queries.py"]:::events
    regs --> RQ["registrations/queries.py"]:::regs
    plays --> PQ["plays/queries.py"]:::plays
    MQ & AQ & CQ & LQ & EQ & RQ & PQ --> DBH["db.py<br/>query_all · query_one · execute · get_db"]:::shared
    AH["auth_helpers.py<br/>current_user · login_required · admin_required"]:::shared --> DBH
    DBH --> PG[("🐘 PostgreSQL 16")]:::db

    style LIVE fill:none,stroke:#2F9E44,stroke-dasharray:5 4
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

| Blueprint | URL prefix | Owner | SQL lives in | Status |
|---|---|---|---|:---:|
| `main` | `/` | shared | `main/queries.py` | ![live][live] |
| `catalog` | `/games` | Osman Nurullah Okutan | `catalog/queries.py` | ![live][live] |
| `collection` | `/collection` | Osman Nurullah Okutan | `collection/queries.py` | ![live][live] |
| `plays` | `/plays` | Efe Bekteş | `plays/queries.py` | ![live][live] |
| `auth`, `admin` | `/auth`, `/admin` | Harun Yahya Tamar | `auth/queries.py`, `admin/queries.py` | ![live][live] |
| `events` | `/venues`, `/events` | Muhammet Böler | `events/queries.py` | ![live][live] |
| `registrations` | `/events/<id>/…` | Ahmet Arif Akçay | `registrations/queries.py` | ![live][live] |

[live]: https://img.shields.io/badge/live-2F9E44?style=flat-square

The full URL list is on the [Routes](Routes.md) page.

## Application layers

### Application factory: `app/__init__.py`

`create_app()` reads `DATABASE_URL` and `SECRET_KEY` from the environment (`.env` through python-dotenv),
registers the database teardown, makes `current_user` available in every template, registers the
blueprints, and adds the template filters that write dates and ranges one way everywhere, such as
`dt` (12 Dec 2026, 18:00), `schedule` (Sat 12 Dec, 18:00–22:00) and `span` (2–4), as the
[Glossary](Glossary.md) describes.

### Data access per feature: `app/<feature>/queries.py`

Every statement of a feature is a named constant, and every operation is one small function. A route reads
the request, calls these functions and renders a template. It contains no SQL.

```python
# app/plays/queries.py
MY_REVIEW_SQL = "SELECT rating, comment, updated_at FROM game_reviews WHERE user_id = %s AND game_id = %s"

def my_review(user_id, game_id):
    return query_one(MY_REVIEW_SQL, (user_id, game_id))
```

> [!NOTE]
> Every blueprint follows this convention (NFR-09, written down in
> [CONTRIBUTING.md](../.github/CONTRIBUTING.md)). The one statement outside a `queries.py` is the
> current-user lookup in the shared `auth_helpers.py`.

### Database access: `app/db.py`

One psycopg2 connection per request, stored on Flask's `g` and opened on first use with the session time
zone set to `Europe/Istanbul`.

| Helper | Use |
|---|---|
| `query_all(sql, params)` | SELECT, returns all rows as dicts |
| `query_one(sql, params)` | SELECT, returns the first row as a dict or `None` |
| `execute(sql, params, returning=False)` | One INSERT / UPDATE / DELETE, then commit. Returns the row count, or the `RETURNING` row |
| `get_db()` | The raw connection, for operations that need several statements in **one transaction** |

### Authentication helpers: `app/auth_helpers.py`

| Helper | Behaviour |
|---|---|
| `current_user()` | Reads `session["user_id"]` and returns the user with role and display name, or `None` |
| `@login_required` | Redirects to the login page unless an active user is logged in |
| `@admin_required` | Redirects anonymous visitors to the login page and answers 403 for non-admins |

> [!TIP]
> The login page (`/auth/login`) stores the member's `user_id` in the session, and every blueprint reads
> it through `current_user()`. That is why #79 could replace the temporary development login without
> changing any other blueprint.

### Templates

`app/templates/base.html` holds the navigation bar, the flash messages, the Bootstrap 5 stylesheet and the
application's own theme (`app/static/css/app.css`: a dark and a light palette that re-dress Bootstrap, so
every page gets the look without changes to its template). Every page extends it and fills the `title`
and `content` blocks; the home page also fills `hero` and `scripts`.

The home page turns rows into shapes on the server: `app/main/__init__.py` computes the seats around each
table, the rows of the board and the weeks of the calendar, so the page is complete without JavaScript.
`app/static/js/home.js` only adds motion, What to play tonight and the colouring of the SQL panels.

## Where the SQL lives

Each statement exists in two places on purpose:

| Copy | Purpose | Ends with |
|---|---|---|
| `db/sql/<member>_<area>.sql` | Demonstration. Runs in `psql` from top to bottom and shows constraints rejecting bad data. CI runs every file | `ROLLBACK` |
| `app/<feature>/queries.py` (or the blueprint) | The application. Same statement with `%s` parameters | `COMMIT` |

## Quality checks

`.github/workflows/ci.yml` runs on every pull request and on pushes to `main`.

```mermaid
flowchart LR
    PR(["Pull request<br/>or push to main"]):::shared --> PG[("Fresh<br/>PostgreSQL 16")]:::db
    PG --> I["App imports<br/>create_app()"]:::shared
    I --> S["Schema + seed<br/>python db/seed.py"]:::db
    S --> F["Every db/sql/*.sql<br/>ON_ERROR_STOP"]:::db
    F --> T["pytest"]:::shared
    T --> OK(["✅ Green check"]):::shared
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

## Adding a feature area

1. Create the package `app/<area>/` with `__init__.py` (`bp = Blueprint("<area>", __name__, url_prefix="/<area>")`)
   and `queries.py`.
2. Write the SQL as constants and functions in `queries.py`, using `query_all`, `query_one`, `execute` and
   `get_db` from `..db`.
3. Write the routes in `__init__.py` with `login_required` / `admin_required` from `..auth_helpers`.
4. Put the templates in `app/templates/<area>/` and extend `base.html`.
5. Register the blueprint in `create_app()` and add its link to the navigation bar in `base.html`.
6. Add tests in `tests/` and the scenarios of your requirements in [test-scenarios.md](test-scenarios.md).

> [!WARNING]
> Step 5 changes shared files (`app/__init__.py`, `base.html`). They go through a `chore/` branch that
> another member reviews, not through your `part/` branch. See [Team and workflow](Team-and-Workflow.md).

<details>
<summary><b>Project structure</b></summary>

```
tabletop-nights/
├── app/                      the Flask application
│   ├── __init__.py           application factory, blueprint registration
│   ├── __main__.py           starts the development server: python -m app
│   ├── db.py                 one connection per request + query helpers (raw SQL)
│   ├── auth_helpers.py       current user, login_required, admin_required
│   ├── main/                 home page drawn from live data, What to play tonight (/suggest)
│   ├── auth/                 register, log in and out, profile and password (FR-01 – FR-03)
│   ├── admin/                members (Q-01, FR-04) and the monthly report (Q-02)
│   ├── catalog/              game catalog, search (Q-03), admin game CRUD
│   ├── collection/           personal collections CRUD
│   ├── events/               venues, game nights, upcoming list (Q-04), venue popularity (Q-05)
│   ├── registrations/        seats, waitlist (Q-06), attendance (Q-07), brought games
│   ├── plays/                plays, dashboard (Q-09), statistics (Q-08), reviews
│   │   └── queries.py        all SQL of the area (the convention for every blueprint)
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
│   ├── milestones/           Milestone 1 proposal, Milestone 2 and 3 reports
│   ├── milestone3/           report sections of the members, screenshots and the evidence of the report
│   └── ai-usage/             AI usage rules (README.md) and one log per member
├── scripts/                  dev shortcut (dev.cmd, dev.ps1, dev.sh), wiki publishing, report screenshots
├── .github/                  CI workflow, CODEOWNERS, CONTRIBUTING.md, issue and pull request templates
├── README.md
├── CITATION.cff              how to cite the project
└── AGENTS.md · CLAUDE.md     rules for AI coding agents
```

</details>
