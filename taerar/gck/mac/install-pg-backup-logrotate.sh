#!/bin/bash
# Writes the logrotate configuration for the database backups into run/backup and checks it.
# Nothing outside the project is touched: logrotate runs as this user from the backup cron job.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export PATH="/opt/homebrew/sbin:/opt/homebrew/bin:/usr/local/sbin:/usr/local/bin:$PATH"
command -v logrotate >/dev/null || { echo "logrotate is not installed. Run: brew install logrotate" >&2; exit 1; }

umask 077
mkdir -p run/backup
dir="$(cd run/backup && pwd -P)"
for kind in daily monthly; do
    # logrotate refuses configuration files that other users can write.
    sed "s|@BACKUP_DIR@|$dir|g" "mac/logrotate-pg-backup-$kind.conf" >"$dir/logrotate-$kind.conf"
    chmod 644 "$dir/logrotate-$kind.conf"
    logrotate -d -s "$dir/logrotate-$kind.status.check" "$dir/logrotate-$kind.conf" >/dev/null 2>&1 \
        || { logrotate -d -s "$dir/logrotate-$kind.status.check" "$dir/logrotate-$kind.conf"; exit 1; }
done
rm -f "$dir"/logrotate-*.status.check
echo "Installed logrotate configuration in $dir:"
echo "  daily   gck.dump          -> gck.dump-YYYYMMDD         (31 copies)"
echo "  monthly gck-monthly.dump  -> gck-monthly.dump-YYYYMM   (12 copies)"
echo "Rotation runs after every backup: make docker-pg-backup-rotate"
