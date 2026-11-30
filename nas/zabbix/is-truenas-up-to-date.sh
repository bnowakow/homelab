#!/usr/bin/env bash
set -o pipefail

update_base_url=https://update.ixsystems.com/scale
local_version=$(< /etc/version)

if [[ ! $local_version =~ ^([0-9]+\.[0-9]+) ]]; then
    echo "error,invalid-local-version,$local_version"
    exit 0
fi
release_series=${BASH_REMATCH[1]}

if ! trains_json=$(curl -fsSL --connect-timeout 5 --max-time 15 "$update_base_url/trains_v2.json" 2>/dev/null); then
    echo 'error,fetch-trains'
    exit 0
fi

# The stable train description ends with its release series (for example,
# "TrueNAS SCALE Goldeye 25.10"); beta, RC, and nightly descriptions do not.
if ! train=$(jq -er --arg series "$release_series" '
    [.trains | to_entries[] | select(.value.description | endswith(" " + $series)) | .key]
    | if length == 1 then .[0] else error("expected one stable train") end
' <<< "$trains_json" 2>/dev/null); then
    echo "error,find-stable-train,$release_series"
    exit 0
fi

if ! manifest_json=$(curl -fsSL --connect-timeout 5 --max-time 15 "$update_base_url/$train/manifest.json" 2>/dev/null); then
    echo "error,fetch-manifest,$train"
    exit 0
fi

if ! latest_version=$(jq -er '.version | select(type == "string" and length > 0)' <<< "$manifest_json" 2>/dev/null); then
    echo "error,parse-manifest,$train"
    exit 0
fi

if [[ $latest_version == "$local_version" ]]; then
    echo true
else
    echo "false,$local_version,$latest_version"
fi

