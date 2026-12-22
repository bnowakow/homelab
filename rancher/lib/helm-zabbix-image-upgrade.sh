#!/bin/bash
# Globals and workflow functions are supplied by helm-upgrade-apps.sh.
# shellcheck disable=SC2154

# Called independently of chart discovery: a current chart may pin an old image.
upgrade_zabbix_image_if_needed() {
  local result rc=0 current target status extra fleet_file values_file pinned chart backup temporary live
  local helper="$script_dir/zabbix/is-zabbix-docker-image-up-to-date.sh"
  result="$(KUBECONFIG="$kubeconfig_path" timeout 90s bash "$helper" 2>>"$log_file")" || rc=$?
  log "zabbix: image check (status=$rc): $result"
  [ "$rc" -ne 0 ] || { [ "$result" = true ] && return 0; }
  IFS=, read -r status current target extra <<<"$result"
  if [ "$rc" -ne 1 ] || [ "$status" != false ] || [ -n "$extra" ] ||
      [[ ! "$current" =~ ^ubuntu-[0-9]+\.[0-9]+\.[0-9]+$ ]] ||
      [[ ! "$target" =~ ^ubuntu-[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    record_failure_and_maybe_abort 'Zabbix image check failed' "Unexpected image check result: $result (status=$rc). No image change made."
    return 1
  fi
  # Automatic image updates stay within the installed major/minor series.
  if [ "${current%.*}" != "${target%.*}" ] ||
      [ "$(printf '%s\n' "$current" "$target" | sort -V | tail -n 1)" != "$target" ] ||
      [ "$current" = "$target" ]; then
    record_failure_and_maybe_abort 'Zabbix image needs manual review' "Installed $current; available $target. Only newer patches within the installed series are automated."
    return 1
  fi
  fleet_file="$(fleet_file_for_app zabbix)" || return 1
  values_file="$(dirname "$fleet_file")/values.yaml"
  chart="$(fleet_version_from_file "$fleet_file")" || return 1
  pinned="$(awk '$1 == "zabbixImageTag:" {gsub(/[\042\047]/,"",$2); print $2}' "$values_file")"
  if [ "$pinned" != "$current" ]; then
    record_failure_and_maybe_abort 'Zabbix image configuration drift' "Fleet pin $pinned differs from installed $current. Reconcile this before upgrading the image."
    return 1
  fi
  local installed_chart
  installed_chart="$(get_local_chart_version zabbix)"
  if [ "${installed_chart#zabbix-}" != "$chart" ]; then
    log "zabbix: image update deferred: Fleet chart $chart differs from installed $installed_chart; continuing chart checks. Rerun after chart reconciliation."
    return 0
  fi
  run_prechecks zabbix apps-zabbix || return 1
  if ! show_app_modal zabbix apps-zabbix "$current" "$target" 'Zabbix image patch' \
      "Update zabbixImageTag in $values_file from $current to $target through Fleet at chart $chart. Zabbix workloads will roll out.\n\n$check_summary_body"; then
    skipped_count=$((skipped_count + 1))
    return 0
  fi
  if [ "$dry_run" -eq 1 ]; then
    log "zabbix: DRY RUN image $current -> $target; no files or workloads changed"
    dry_run_approved_count=$((dry_run_approved_count + 1))
    return 0
  fi
  backup="$(mktemp -d "$log_dir/zabbix-image-XXXXXX")" || return 1
  chmod 700 "$backup"
  cp -p "$values_file" "$backup/values.yaml" || return 1
  temporary="$(mktemp "${values_file}.XXXXXX")" || return 1
  if ! awk -v target="$target" '
      /^zabbixImageTag:/ {print "zabbixImageTag: " target; next} {print}
    ' "$values_file" >"$temporary" || ! chmod --reference="$values_file" "$temporary" ||
      ! mv "$temporary" "$values_file"; then
    rm -f "$temporary"
    return 1
  fi
  log "zabbix: applying image $current -> $target; backup=$backup/values.yaml"
  if ! apply_fleet_bundle zabbix "$(dirname "$fleet_file")" apps-zabbix "$chart" ||
      ! verify_fleet_upgrade_version zabbix apps-zabbix "$chart" ||
      ! run_postchecks zabbix apps-zabbix; then
    log "zabbix: image update failed validation; values left unstaged; backup=$backup/values.yaml"
    return 1
  fi
  live="$(timeout 20s helm get values zabbix -n apps-zabbix --kubeconfig "$kubeconfig_path" -o json 2>>"$log_file" |
    jq -r '.zabbixImageTag // empty')" || live=""
  if [ "$live" != "$target" ]; then
    record_failure_and_maybe_abort 'Zabbix image verification failed' "Requested $target; live Helm value is $live. Values remain unstaged. Backup: $backup/values.yaml"
    return 1
  fi
  stage_fleet_file "$values_file" || return 1
  staged_fleet_count=$((staged_fleet_count + 1))
  updated_count=$((updated_count + 1))
  log "zabbix: image $target applied, health checks passed, values staged"
}
