#!/bin/bash
# Turns the fresh dumps into history with logrotate: 31 daily copies and 12 monthly ones.
# Needs the configuration written by `make install-pg-backup-logrotate`.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
dir=run/backup
export PATH="/opt/homebrew/sbin:/opt/homebrew/bin:/usr/local/sbin:/usr/local/bin:$PATH"

if [ ! -f "$dir/logrotate-daily.conf" ] || [ ! -f "$dir/logrotate-monthly.conf" ]; then
    echo "No logrotate configuration. Run: make install-pg-backup-logrotate" >&2
    exit 1
fi
command -v logrotate >/dev/null || { echo "logrotate is not installed (brew install logrotate)" >&2; exit 1; }

# The daily dump is rotated every time (-f) because it was just replaced. The monthly copy is rotated by
# logrotate itself on the first run of a new month, so the oldest month is dropped after twelve.
logrotate -f -s "$dir/logrotate-daily.status" "$dir/logrotate-daily.conf"
logrotate -s "$dir/logrotate-monthly.status" "$dir/logrotate-monthly.conf"
