#!/bin/bash
# Dumps the GCK database (with the photos) to run/backup/gck.dump and refreshes gck-monthly.dump.
# The dump is written to a temporary file and checked before it replaces the previous one, so a failed
# run never leaves a truncated backup. logrotate (mac/pg-backup-rotate.sh) turns the files into history.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
umask 077
dir=run/backup
mkdir -p "$dir"
tmp="$(mktemp "$dir/.gck-dump.XXXXXX")"
trap 'rm -f "$tmp"' EXIT

docker compose exec -T postgres sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' >"$tmp"
[ -s "$tmp" ] || { echo "pg_dump returned an empty dump" >&2; exit 1; }
# pg_restore can only list a complete custom-format archive.
docker compose exec -T postgres pg_restore -l <"$tmp" >/dev/null || { echo "pg_dump wrote an unreadable dump" >&2; exit 1; }

mv "$tmp" "$dir/gck.dump"
# logrotate does not rotate hard-linked files. An APFS clone is a separate file that shares the disk blocks.
cp -c "$dir/gck.dump" "$dir/gck-monthly.dump" 2>/dev/null || cp "$dir/gck.dump" "$dir/gck-monthly.dump"
echo "Backup written to $dir/gck.dump ($(TZ=Europe/Warsaw date '+%Y-%m-%d %H:%M:%S %z'))"
