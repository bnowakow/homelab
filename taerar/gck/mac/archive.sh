#!/bin/bash
# PhotoKit grants Photos access to an app bundle, not to a command-line tool started by a service.
# The Swift code therefore runs inside GckArchive.app and reports its exit code through a file.
# `open -W` is not used: it fails when the app exits quickly, so the result file is polled instead.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
result="$(mktemp)"
trap 'rm -f "$result"' EXIT
open -n -a "$here/GckArchive.app" --args --result "$result" "$@" || exit 98
# The first run may wait for the user to allow Photos access, so allow a generous time.
for _ in $(seq 1 360); do
    [ -s "$result" ] && break
    sleep 0.5
done
code="$(cat "$result" 2>/dev/null)"
exit "${code:-99}"
