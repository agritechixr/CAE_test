#!/bin/sh
# Backup: PostgreSQL (custom-format dump) + the app data volume (accounts CSV, audit log,
# question images, local documents, Drive token). Keeps BACKUP_KEEP_DAYS days.
# Runs daily inside the `backup` service; to run it now:
#   docker compose -f docker-compose.prod.yml --env-file deploy/stack.env exec backup sh /backup.sh
set -eu
STAMP=$(date +%Y%m%d-%H%M%S)
DEST=${BACKUP_DIR:-/backups}
APPDATA=${APPDATA_DIR:-/appdata}
KEEP=${BACKUP_KEEP_DAYS:-14}
mkdir -p "$DEST"
umask 077

pg_dump --format=custom --no-owner --file="$DEST/db-$STAMP.dump.partial"
pg_restore --list "$DEST/db-$STAMP.dump.partial" > /dev/null   # fails if the dump is unreadable
mv "$DEST/db-$STAMP.dump.partial" "$DEST/db-$STAMP.dump"

if [ -d "$APPDATA" ]; then
  tar -czf "$DEST/appdata-$STAMP.tar.gz.partial" -C "$APPDATA" --exclude='*.lock' --exclude='*.tmp' .
  mv "$DEST/appdata-$STAMP.tar.gz.partial" "$DEST/appdata-$STAMP.tar.gz"
fi

# Retention: only this script's own files, older than KEEP days.
find "$DEST" -maxdepth 1 -name 'db-*.dump' -mtime +"$KEEP" -delete
find "$DEST" -maxdepth 1 -name 'appdata-*.tar.gz' -mtime +"$KEEP" -delete
find "$DEST" -maxdepth 1 -name '*.partial' -mmin +120 -delete
echo "$(date -Iseconds) backup ok: db-$STAMP.dump $(du -h "$DEST/db-$STAMP.dump" | cut -f1)"
