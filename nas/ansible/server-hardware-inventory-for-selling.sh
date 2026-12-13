#!/usr/bin/env bash
set -euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
output="$repo/nas/server-hardware-inventory-for-selling.md"
inventories=()
commit_report=true
become=true

usage() {
  cat <<'EOF'
Usage: ./server-hardware-inventory-for-selling.sh [--inventory FILE]... [--output FILE] [--no-commit] [--no-become]

Default: collect every host in proxmox-vms, nas-local and aeonus inventories,
publish nas/server-hardware-inventory-for-selling.md, and commit only that report.
Unreachable hosts are marked failed in the committed report; the script then exits 1.
Use ANSIBLE_BECOME_PASSWORD_FILE for unattended sudo; an interactive run prompts.
--no-become requires --no-commit and is only for diagnostic scans.
EOF
}

while (($#)); do
  case "$1" in
    --inventory|--output)
      (($# >= 2)) || { usage >&2; exit 2; }
      if [[ "$1" == --inventory ]]; then inventories+=("$2"); else output=$2; fi
      shift 2 ;;
    --no-commit) commit_report=false; shift ;;
    --no-become) become=false; shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done

if ((${#inventories[@]} == 0)); then
  inventories=(inventory/proxmox-vms.yml inventory/nas-local.yml inventory/aeonus.yml)
fi
if [[ "$become" == false && "$commit_report" == true ]]; then
  echo 'A scan without sudo cannot be committed. Add --no-commit.' >&2
  exit 2
fi
if [[ "$commit_report" == true && "$output" != "$repo/nas/server-hardware-inventory-for-selling.md" ]]; then
  echo 'A custom output path requires --no-commit.' >&2
  exit 2
fi

umask 077
work=$(mktemp -d "${TMPDIR:-/tmp}/server-hardware-inventory.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/records" "$work/ansible-local"
export ANSIBLE_LOCAL_TEMP="$work/ansible-local"
export ANSIBLE_REMOTE_TMP=/tmp
hosts="$work/hosts.txt"
: > "$hosts"
had_failures=false

for inventory in "${inventories[@]}"; do
  if [[ "$inventory" != /* ]]; then inventory="$here/$inventory"; fi
  [[ -f "$inventory" ]] || { echo "Missing inventory: $inventory" >&2; exit 2; }
  echo "Listing hosts in $inventory"
  ansible-inventory -i "$inventory" --list | python3 -c 'import json,sys; data=json.load(sys.stdin); print("\n".join(data["_meta"]["hostvars"].keys()))' >> "$hosts"

  password_file=${ANSIBLE_BECOME_PASSWORD_FILE:-}
  if [[ "$become" == true && -z "$password_file" ]]; then
    if [[ -t 0 && -t 2 ]] && command -v dialog >/dev/null 2>&1; then
      secret=$(dialog --stdout --passwordbox "Sudo password for $inventory" 9 70) || { echo 'Password prompt cancelled.' >&2; exit 1; }
      password_file="$work/become-password"
      printf '%s\n' "$secret" > "$password_file"
      unset secret
    elif [[ -t 0 && -t 2 ]]; then
      # dialog is unavailable; Ansible's own terminal prompt is the safe fallback.
      password_file=
    else
      echo 'No interactive terminal. Set ANSIBLE_BECOME_PASSWORD_FILE to a readable password file.' >&2
      exit 1
    fi
  fi

  echo "Collecting $inventory"
  args=(-i "$inventory" "$here/server-hardware-inventory-for-selling_playbook.yml" -e "hardware_inventory_output_dir=$work/records" -e "hardware_inventory_become=$become")
  if [[ "$become" == true && -z "$password_file" ]]; then args+=(--ask-become-pass); fi
  inventory_failed=false
  if [[ -n "$password_file" ]]; then
    if ! ANSIBLE_BECOME_PASSWORD_FILE="$password_file" ansible-playbook "${args[@]}"; then inventory_failed=true; fi
  else
    if ! ansible-playbook "${args[@]}"; then inventory_failed=true; fi
  fi
  if [[ "$inventory_failed" == true ]]; then
    had_failures=true
    echo "Collection failed for one or more hosts in $inventory; available results will still be published." >&2
  fi
  rm -f -- "$work/become-password"
done

draft="$work/report.md"
python3 "$here/files/render-server-hardware-for-selling.py" --hosts "$hosts" --input-dir "$work/records" --output "$draft"
mkdir -p -- "$(dirname -- "$output")"
if [[ -f "$output" ]] && cmp -s -- "$draft" "$output"; then
  echo "Report unchanged: $output"
  if [[ "$had_failures" == true ]]; then exit 1; fi
  exit 0
fi
published_tmp=$(mktemp "$(dirname -- "$output")/.hardware-report.XXXXXXXX")
install -m 0644 -- "$draft" "$published_tmp"
mv -f -- "$published_tmp" "$output"
echo "Wrote $output"
if [[ "$commit_report" == true ]]; then
  git -C "$repo" add -- "$output"
  git -C "$repo" commit --only -m 'Update server hardware inventory for selling' -- "$output"
fi
if [[ "$had_failures" == true ]]; then
  echo 'Report committed with failed hosts marked; rerun after they are reachable.' >&2
  exit 1
fi
