#!/bin/bash
# Installs or replaces the current user's daily database backup cron job.
# CRON_SCHEDULE overrides the time (default 02:30). DRY_RUN=1 only prints the resulting crontab.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
project="$(pwd -P)"
marker=gck-pg-backup
schedule="${CRON_SCHEDULE:-30 2 * * *}"
make_bin="${CRON_MAKE:-$(command -v make)}"
log="$project/run/backup/cron.log"

if current="$(crontab -l 2>&1)"; then
    :
elif [[ "$current" == *"no crontab for"* ]]; then
    current=""
else
    echo "Cannot read the existing crontab: $current" >&2
    exit 1
fi

mkdir -p "$project/run/backup"
file="$(mktemp)"
trap 'rm -f "$file"' EXIT
chmod 600 "$file"
if [ -n "$current" ]; then
    printf '%s\n' "$current" | grep -vF "# $marker" >"$file" || true
fi
# Cron has a minimal PATH, and "PATH=... cd" would set it for cd only, so export it.
# Docker Desktop (per-user CLI in ~/.docker/bin) and Homebrew tools live in these directories.
printf '%s PATH=%q:/usr/local/bin:/opt/homebrew/bin:/opt/homebrew/sbin:/usr/bin:/bin:/usr/sbin:/sbin; export PATH; cd %q && %q docker-pg-backup-rotate >> %q 2>&1 || echo %q # %s\n' \
    "$schedule" "$HOME/.docker/bin" "$project" "$make_bin" "$log" "GCK database backup failed; see $log" "$marker" >>"$file"

if [ "${DRY_RUN:-0}" = 1 ]; then
    cat "$file"
    exit 0
fi
crontab "$file"
echo "Installed the daily database backup cron job ($schedule):"
grep -F "# $marker" "$file"
echo "Log: $log. Docker Desktop must be running at that time."
