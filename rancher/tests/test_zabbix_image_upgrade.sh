#!/bin/bash
set -Eeuo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../lib/helm-zabbix-image-upgrade.sh"
test_root="$(mktemp -d)"
trap 'rm -rf "$test_root"' EXIT
script_dir="$test_root"
log_dir="$test_root"
log_file="$test_root/log"
kubeconfig_path=unused
check_summary_body=healthy
mkdir -p "$test_root/zabbix" "$test_root/fleet"
cat > "$test_root/zabbix/is-zabbix-docker-image-up-to-date.sh" <<'HELPER'
printf '%s\n' "$fixture_result"
exit "$fixture_rc"
HELPER
log() { :; }
record_failure_and_maybe_abort() { echo failure >>"$test_root/events"; }
fleet_file_for_app() { echo "$test_root/fleet/fleet.yaml"; }
fleet_version_from_file() { echo 8.0.2; }
get_local_chart_version() { echo zabbix-8.0.2; }
run_prechecks() { echo precheck >>"$test_root/events"; }
show_app_modal() { [ "$approved" = 1 ]; }
apply_fleet_bundle() { echo apply >>"$test_root/events"; [ "$apply_ok" = 1 ]; }
verify_fleet_upgrade_version() { echo verify >>"$test_root/events"; }
run_postchecks() { echo postcheck >>"$test_root/events"; }
timeout() { shift; "$@"; }
helm() { printf '{"zabbixImageTag":"%s"}' "$live_tag"; }
stage_fleet_file() { echo stage >>"$test_root/events"; }
reset_case() {
  printf 'zabbixImageTag: ubuntu-8.0.0\npostgresql:\n  tag: preserve-me\n' >"$test_root/fleet/values.yaml"
  : >"$test_root/events"
  dry_run=0 approved=1 apply_ok=1
  skipped_count=0 dry_run_approved_count=0 staged_fleet_count=0 updated_count=0
  live_tag=ubuntu-8.0.1
  export fixture_result=false,ubuntu-8.0.0,ubuntu-8.0.1 fixture_rc=1
}
reset_case
upgrade_zabbix_image_if_needed
grep -q '^zabbixImageTag: ubuntu-8.0.1$' "$test_root/fleet/values.yaml"
grep -q 'preserve-me' "$test_root/fleet/values.yaml"
[[ "$(cat "$test_root/events")" == $'precheck\napply\nverify\npostcheck\nstage' ]]
[[ "$updated_count" == 1 && "$staged_fleet_count" == 1 ]]
for mode in decline dry current bad major downgrade failed verify-failed drift; do
  reset_case
  case "$mode" in
    decline) approved=0 ;;
    dry) dry_run=1 ;;
    current) export fixture_result=true fixture_rc=0 ;;
    bad) export fixture_result=false,error-fetching-docker-tags fixture_rc=3 ;;
    major) export fixture_result=false,ubuntu-8.0.0,ubuntu-8.2.1 ;;
    downgrade) export fixture_result=false,ubuntu-8.0.0,ubuntu-8.0.0 ;;
    failed) apply_ok=0 ;;
    verify-failed) live_tag=ubuntu-8.0.0 ;;
    drift) sed -i 's/ubuntu-8.0.0/ubuntu-8.0.2/' "$test_root/fleet/values.yaml" ;;
  esac
  before="$(cat "$test_root/fleet/values.yaml")"
  rc=0
  upgrade_zabbix_image_if_needed || rc=$?
  ! grep -q '^stage$' "$test_root/events"
  case "$mode" in
    failed|verify-failed) [[ "$rc" == 1 ]]; grep -q '^apply$' "$test_root/events" ;;
    *) [[ "$(cat "$test_root/fleet/values.yaml")" == "$before" ]]; ! grep -q '^apply$' "$test_root/events" ;;
  esac
done
echo 'Zabbix image upgrade tests passed.'
