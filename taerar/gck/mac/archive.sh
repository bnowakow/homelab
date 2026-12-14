#!/bin/bash
# PhotoKit grants Photos access to an app bundle, not to a command-line tool started by a service.
# The Swift code therefore runs inside GckArchive.app and reports its exit code through a file.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
result="$(mktemp)"
trap 'rm -f "$result"' EXIT
open -W -n -a "$here/GckArchive.app" --args --result "$result" "$@" || exit 98
code="$(cat "$result" 2>/dev/null)"
exit "${code:-99}"
