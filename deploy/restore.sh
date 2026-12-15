#!/bin/sh
# Restore a backup made by backup.sh. Run from the repository folder on the server:
#   deploy/restore.sh backups/db-YYYYMMDD-HHMMSS.dump [backups/appdata-YYYYMMDD-HHMMSS.tar.gz]
# The dump is restored into a NEW database first; only when that succeeds is it swapped in.
# The old database is kept (renamed agri_before_restore_<time>) so nothing is lost.
set -eu
DUMP=${1:?usage: restore.sh <db dump> [appdata tar.gz]}
DATA=${2:-}
COMPOSE="docker compose -f docker-compose.prod.yml --env-file deploy/stack.env"
OLD="agri_before_restore_$(date +%Y%m%d%H%M%S)"

printf 'This replaces the live database with %s (the current one is kept as %s). Type RESTORE to continue: ' "$DUMP" "$OLD"
read -r answer
[ "$answer" = "RESTORE" ] || { echo "Cancelled."; exit 1; }

$COMPOSE exec -T db createdb -U agri agri_restore
$COMPOSE exec -T db pg_restore -U agri --no-owner --exit-on-error --dbname=agri_restore < "$DUMP"

$COMPOSE stop backend frontend
$COMPOSE exec -T db psql -U agri -d postgres -v ON_ERROR_STOP=1 \
  -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='agri' AND pid <> pg_backend_pid();" \
  -c "ALTER DATABASE agri RENAME TO $OLD;" \
  -c "ALTER DATABASE agri_restore RENAME TO agri;"

if [ -n "$DATA" ]; then
  # Unpacks over the current app data (files not in the backup are left alone).
  $COMPOSE run --rm --no-deps -v "$(cd "$(dirname "$DATA")" && pwd):/in:ro" --entrypoint sh backend -c \
    "cd /app/data && tar -xzf /in/$(basename "$DATA")"
fi
$COMPOSE start backend frontend
echo "Restored. The previous database is kept as $OLD."
