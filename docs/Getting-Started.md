# 🚀 Getting started

From a fresh clone to a running application with sample data takes about five minutes.

```mermaid
flowchart LR
    A["Clone"]:::shared --> B["pip install"]:::shared --> C["Copy .env"]:::shared
    C --> D[("Start PostgreSQL<br/>docker compose up")]:::db
    D --> E["Seed<br/>python db/seed.py"]:::db
    E --> F["Run<br/>python -m app"]:::shared
    F --> G(["Open 127.0.0.1:5000"]):::shared
    E -.-> T["Test<br/>python -m pytest"]:::shared
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

## Requirements

- Python 3.11 or newer
- Docker Desktop, or a PostgreSQL 16 server you already run
- Git

## 1. Install and run

**Windows (PowerShell)**

```powershell
git clone https://github.com/haruntamar/tabletop-nights.git
cd tabletop-nights
pip install -r app/requirements.txt
copy app\.env.example .env
docker compose -f db/docker-compose.yml up -d
python db/seed.py
python -m app
```

**macOS / Linux**

```bash
git clone https://github.com/haruntamar/tabletop-nights.git
cd tabletop-nights
pip install -r app/requirements.txt
cp app/.env.example .env
docker compose -f db/docker-compose.yml up -d
python db/seed.py
python -m app
```

Then open <http://127.0.0.1:5000>.

| Step | What it does |
|---|---|
| `pip install -r app/requirements.txt` | Installs Flask, psycopg2, Werkzeug, Faker and python-dotenv |
| `copy app\.env.example .env` | Creates your local settings file. `.env` is never committed |
| `docker compose -f db/docker-compose.yml up -d` | Starts PostgreSQL 16 on `localhost:5432` in the container `tabletop_db` (user, password and database are all `tabletop`) |
| `python db/seed.py` | Runs `db/schema.sql` (drops and recreates all 13 tables) and inserts the sample data |
| `python -m app` | Starts the Flask development server |

> [!TIP]
> After the first `pip install`, the dev shortcut replaces the last four steps. It starts the database,
> waits until it accepts connections, seeds it only if the tables are missing, and runs Flask.
>
> | | Windows | macOS / Linux |
> |---|---|---|
> | Start everything | `scripts\dev start` | `./scripts/dev.sh start` |
> | SQL shell | `scripts\dev db` | `./scripts/dev.sh db` |
> | Run a SQL file | `scripts\dev sql db\sql\efe_plays.sql` | `./scripts/dev.sh sql db/sql/efe_plays.sql` |
> | Reset the data | `scripts\dev seed` | `./scripts/dev.sh seed` |
> | Tests | `scripts\dev test` | `./scripts/dev.sh test` |
> | Stop the database | `scripts\dev stop` | `./scripts/dev.sh stop` |

## 2. Log in

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | admin |
| `demo` | `demo123` | user |
| any generated user | `password123` | user |

> [!WARNING]
> Until the real login page is merged, **Log in** in the navigation bar opens the temporary development
> login at `/dev/login-as`, where you pick a user from a list without a password. Four generated accounts
> are suspended on purpose (for FR-04); a suspended user is sent back to the login page.

## 3. Check that everything works

```powershell
python -m pytest
```

The tests need the seeded database. They check that every table has data, that the home page and the
catalog search answer, that collection items and plays can be added, edited and deleted, that the rules
for plays and reviews hold, that the seed produces the promised number of play records, and that every
SQL check in the [test scenarios](test-scenarios.md) runs on the sample data.

> [!NOTE]
> Every test that writes cleans up after itself, so the sample data is the same before and after a run.
> CI runs the same steps on every pull request: schema, seed, every member's SQL file, then the tests.

## Settings

`.env` holds two values:

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | `postgresql://tabletop:tabletop@localhost:5432/tabletop` | Where PostgreSQL runs. Change it if you use your own server |
| `SECRET_KEY` | `change-me-for-local-dev` | Signs the Flask session cookie |

## Working with the database

Open a SQL shell:

```powershell
docker exec -it tabletop_db psql -U tabletop -d tabletop
```

Run a member's SQL file:

```powershell
cmd /c "docker exec -i tabletop_db psql -U tabletop -d tabletop < db\sql\efe_plays.sql"
```

```bash
docker exec -i tabletop_db psql -U tabletop -d tabletop < db/sql/efe_plays.sql
```

> [!NOTE]
> Write operations in the `db/sql/` files are wrapped in `BEGIN ... ROLLBACK`, so running them never changes
> the data. They exist to be read and demonstrated.

Reset the data at any time with `python db/seed.py`. It uses a fixed random seed, so everyone gets the same
data set, and it runs in one transaction, so it inserts everything or nothing.
`python db/seed.py --no-reset` inserts into existing empty tables without recreating them.

## Troubleshooting

Find the message you see and open it.

<details>
<summary><code>connection refused</code> on port 5432</summary>

The database container is not running. Start Docker Desktop, then:

```powershell
docker compose -f db/docker-compose.yml up -d
docker ps          # tabletop_db must be listed
```

</details>

<details>
<summary><code>port is already allocated</code> when starting the container</summary>

Another PostgreSQL already uses port 5432. Stop it, or change the port mapping in `db/docker-compose.yml`
(for example `"5433:5432"`) and use the same port in `DATABASE_URL` in `.env`.

</details>

<details>
<summary><code>relation "users" does not exist</code></summary>

The tables were never created. Run `python db/seed.py`.

</details>

<details>
<summary><code>password authentication failed</code></summary>

`DATABASE_URL` in `.env` does not match the server. With the Docker setup the user, the password and the
database are all `tabletop`.

</details>

<details>
<summary>The tests fail on an empty or changed database</summary>

Run `python db/seed.py` again to restore the sample data, then `python -m pytest`.

</details>

<details>
<summary>After logging in I am sent back to the login page</summary>

The account you picked is suspended. Pick another user, or `admin` / `demo`.

</details>

<details>
<summary>Turkish characters look broken in PowerShell</summary>

Run `chcp 65001` before `psql`, or use Windows Terminal.

</details>

Next: [Architecture](Architecture.md) explains how the application is put together.
