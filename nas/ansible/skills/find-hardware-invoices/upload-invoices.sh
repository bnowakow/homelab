#!/usr/bin/env bash
# Run from the homelab repository root. Remote paths are relative to sup's home.
set -euo pipefail
umask 077
host=sup@nas.localdomain.bnowakowski.pl
destination=code/homelab/nas/invoices/
transport='ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10'
source_dir=nas/invoices/
[[ -d "$source_dir" && ! -L nas/invoices ]] || exit 1

ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 "$host" '
    set -eu
    umask 077
    cd code/homelab
    test ! -L nas/invoices
    git check-ignore -q nas/invoices/hardware-invoice-checklist.json
    mkdir -p nas/invoices
    chmod 700 nas/invoices
'

options=(
    --recursive --times --perms --chmod=D700,F600 --checksum
    --exclude='*.env' --exclude='*.env.*' --exclude='/bookstack-backups/'
    --exclude='/README.md' --exclude='.DS_Store' --exclude='/.report-stage-*/'
    --exclude='__pycache__/' --exclude='*.tmp'
    --rsh="$transport"
)
rsync "${options[@]}" "$source_dir" "$host:$destination"
changes=$(rsync "${options[@]}" --dry-run --itemize-changes "$source_dir" "$host:$destination")
if [[ -n "$changes" ]]; then
    echo "NAS verification found pending changes. Retry after local writes finish." >&2
    exit 1
fi
echo "NAS copy verified."
