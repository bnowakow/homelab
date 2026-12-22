#!/bin/bash
set -Eeuo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../upgrade-k3s-rancher.sh"
test_dir="$(mktemp -d)"
trap 'rm -rf "$test_dir"' EXIT
log_file="$test_dir/test.log"
metadata_cache_dir="$test_dir/cache"
mkdir -p "$metadata_cache_dir"
index='<a href="/suse-rancher/support-matrix/all-supported-versions/rancher-v2-16-1">latest</a>
<a href="/suse-rancher/support-matrix/all-supported-versions/rancher-v2-15-5/">previous</a>
<a href="/suse-rancher/support-matrix/all-supported-versions/rancher-v2-9-9/">older</a>'
charts='  version: 2.16.0
  version: 2.15.5
  version: 2.9.9'
match="$(select_published_rancher_match "$index" "$charts")"
[[ "$match" == 'v2.15.5 https://www.suse.com/suse-rancher/support-matrix/all-supported-versions/rancher-v2-15-5/' ]]
[[ "$(select_published_rancher_match "$index" "$charts
  version: 2.16.1")" == v2.16.1\ * ]]
if select_published_rancher_match "$index" '  version: 2.16.0'; then
  echo 'Unexpected match for unpublished matrix' >&2; exit 1
fi
target_version_is_newer v2.15.5 v2.16.0
! target_version_is_newer v2.16.0 v2.15.5
# Mock only the transport: exercise real HTTP classification and fetch logic.
curl() {
  printf '%s\n' "$*" >>"$test_dir/requests"
  case "$transport" in
    missing) printf 404; return 22 ;;
    timeout) printf 000; return 28 ;;
    effective) printf '200 https://example.test/matrix/' ;;
    success)
      local previous='' arg
      for arg in "$@"; do
        if [[ "$previous" == -o ]]; then printf 'fixture body' >"$arg"; break; fi
        previous="$arg"
      done
      printf 200 ;;
  esac
}
use_cached_metadata_if_approved() { echo cache >>"$test_dir/prompts"; return 1; }
fetch_retry_approved() { echo retry >>"$test_dir/prompts"; return 1; }
transport=missing
if fetch_url https://example.test/missing >"$test_dir/body" 2>"$test_dir/error"; then exit 1; fi
[[ ! -e "$test_dir/prompts" ]]
[[ ! -s "$test_dir/body" ]]
grep -q 'HTTP 404' "$test_dir/error"
transport=timeout
if fetch_url https://example.test/timeout >"$test_dir/body" 2>"$test_dir/error"; then exit 1; fi
[[ "$(cat "$test_dir/prompts")" == $'cache\nretry' ]]
transport=success
[[ "$(fetch_url https://example.test/body)" == 'fixture body' ]]
transport=effective
[[ "$(fetch_effective_url https://example.test/redirect)" == 'https://example.test/matrix/' ]]
grep -q -- '--connect-timeout 10 --max-time 30 --retry 2 --retry-max-time 65' "$test_dir/requests"
echo 'Discovery and metadata failure tests passed.'
