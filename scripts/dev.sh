#!/usr/bin/env sh
# Development helper for macOS / Linux (same commands as scripts\dev.cmd on Windows):
#   ./scripts/dev.sh start | db | sql <file> | seed | test | stop
set -e
cd "$(dirname "$0")/.."
PSQL="docker exec -it tabletop_db psql -U tabletop -d tabletop"

wait_db() {
  i=0
  until docker exec tabletop_db pg_isready -U tabletop -d tabletop >/dev/null 2>&1; do
    i=$((i + 1)); [ "$i" -gt 30 ] && { echo "PostgreSQL did not start. Is Docker running?"; exit 1; }
    sleep 1
  done
}

case "${1:-help}" in
  start)
    [ -f .env ] || { cp app/.env.example .env; echo "Created .env from app/.env.example"; }
    docker compose -f db/docker-compose.yml up -d
    wait_db
    [ "$(docker exec tabletop_db psql -U tabletop -d tabletop -Atc "SELECT to_regclass('public.users') IS NOT NULL")" = "t" ] || python3 db/seed.py
    echo "App: http://127.0.0.1:5000  (SQL shell in another terminal: ./scripts/dev.sh db)"
    python3 -m app ;;
  db)   $PSQL ;;
  sql)  [ -f "$2" ] || { echo "Usage: ./scripts/dev.sh sql db/sql/<file>.sql"; exit 1; }
        docker exec -i tabletop_db psql -U tabletop -d tabletop < "$2" ;;
  seed) python3 db/seed.py ;;
  test) python3 -m pytest ;;
  stop) docker compose -f db/docker-compose.yml stop ;;
  *)    sed -n '2,3p' "$0" | sed 's/^# \{0,1\}//' ;;
esac
