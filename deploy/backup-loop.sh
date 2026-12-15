#!/bin/sh
# Runs backup.sh once a day at BACKUP_HOUR (server time, 0-23). Used by the `backup` service.
HOUR=$(printf %02d "${BACKUP_HOUR:-2}")
echo "Daily backups at ${HOUR}:00"
while true; do
  if [ "$(date +%H)" = "$HOUR" ]; then
    sh /backup.sh || echo "$(date -Iseconds) BACKUP FAILED"
    sleep 3700
  fi
  sleep 300
done
