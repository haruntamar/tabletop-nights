# 🚀 Getting started

From a fresh clone to a running application with sample data takes about five minutes.

## Requirements

- Python 3.11 or newer
- Docker Desktop, or a PostgreSQL 16 server you already run
- Git

## 1. Install and run

**Windows (PowerShell)**

```powershell
git clone https://github.com/haruntamar/tabletop-nights.git
cd tabletop-nights
pip install -r requirements.txt
copy .env.example .env
docker compose up -d
python db/seed.py
python run.py
```

**macOS / Linux**

```bash
git clone https://github.com/haruntamar/tabletop-nights.git
cd tabletop-nights
pip install -r requirements.txt
cp .env.example .env
docker compose up -d
python db/seed.py
python run.py
```

Then open <http://127.0.0.1:5000>.

| Step | What it does |
|---|---|
| `pip install -r requirements.txt` | Installs Flask, psycopg2, Werkzeug, Faker and python-dotenv |
| `copy .env.example .env` | Creates your local settings file. `.env` is never committed |
| `docker compose up -d` | Starts PostgreSQL 16 on `localhost:5432` in the container `tabletop_db` (user, password and database are all `tabletop`) |
| `python db/seed.py` | Runs `db/schema.sql` (drops and recreates all 13 tables) and inserts the sample data |
| `python run.py` | Starts the Flask development server |

## 2. Log in

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | admin |
| `demo` | `demo123` | user |
| any generated user | `password123` | user |

Until the real login page is merged, click **Log in** in the navigation bar. It opens the temporary
development login at `/dev/login-as`, where you pick a user from a list.

## 3. Check that everything works

```powershell
python -m pytest
```

The smoke tests need the seeded database. They check that every table has data, that the home page and the
catalog search answer, that a collection item can be added, edited and deleted, and that only admins can
manage the catalog.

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

Run a member's SQL file. Write operations in these files are wrapped in `BEGIN ... ROLLBACK`, so running
them never changes the data:

```powershell
cmd /c "docker exec -i tabletop_db psql -U tabletop -d tabletop < sql\efe_plays.sql"
```

```bash
docker exec -i tabletop_db psql -U tabletop -d tabletop < sql/efe_plays.sql
```

Reset the data at any time with `python db/seed.py`. It uses a fixed random seed, so everyone gets the same
data set, and it runs in one transaction, so it inserts everything or nothing.
`python db/seed.py --no-reset` inserts into existing empty tables without recreating them.

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| `connection refused` on port 5432 | The database container is not running. Start Docker Desktop, then `docker compose up -d`. Check with `docker ps` |
| `port is already allocated` when starting the container | Another PostgreSQL already uses 5432. Stop it, or change the port mapping in `docker-compose.yml` and the port in `DATABASE_URL` |
| `relation "users" does not exist` | The tables were never created. Run `python db/seed.py` |
| `password authentication failed` | `DATABASE_URL` in `.env` does not match the server. With the Docker setup the user, password and database are all `tabletop` |
| The tests fail on an empty or changed database | Run `python db/seed.py` again to restore the sample data |
| Turkish characters look broken in PowerShell | Run `chcp 65001` before `psql`, or use Windows Terminal |

Next: [Architecture](Architecture.md) explains how the application is put together.
