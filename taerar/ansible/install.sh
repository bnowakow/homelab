#!/bin/bash
set -euo pipefail

usage() { echo "Usage: $0 [--automatically-approve]"; }
auto_approve=false
for argument in "$@"; do
  case "$argument" in
    --automatically-approve) auto_approve=true ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done

if [[ $(uname -s) != Darwin || $EUID -eq 0 ]]; then
  echo 'Run this script on macOS as your normal user, without sudo.' >&2
  exit 1
fi
if ! command -v brew >/dev/null; then
  export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
fi
if ! command -v brew >/dev/null; then
  echo 'Homebrew is required. Run provision.sh first.' >&2
  exit 1
fi
shellenv=$(brew shellenv bash)
eval "$shellenv"
if ! command -v ansible-playbook >/dev/null; then
  echo 'Ansible is required. Run provision.sh first.' >&2
  exit 1
fi
if [[ "$auto_approve" == true ]]; then
  export NONINTERACTIVE=1 HOMEBREW_NO_ASK=1
else
  unset NONINTERACTIVE HOMEBREW_NO_ASK
fi
if ! HOMELAB_PROVISION_TTY=$(tty); then
  echo 'Run install.sh from an interactive Terminal.' >&2
  exit 1
fi
export HOMELAB_PROVISION_TTY
script_dir=$(cd "$(dirname "$0")" && pwd)
env_file="$script_dir/.env"
if [[ -f "$env_file" ]]; then
  while IFS= read -r line || [[ -n "$line" ]]; do
    line=${line%$'\r'}
    if [[ -z "${HOMELAB_PROVISION_ENV:-}" && "$line" =~ ^[[:space:]]*HOMELAB_PROVISION_ENV[[:space:]]*=[[:space:]]*[\"\']?([A-Za-z]*)[\"\']?[[:space:]]*$ ]]; then
      HOMELAB_PROVISION_ENV=${BASH_REMATCH[1]}
    fi
  done < "$env_file"
fi
provision_env=${HOMELAB_PROVISION_ENV:-PROD}
case "$provision_env" in
  PROD|TEST) ;;
  *) echo "HOMELAB_PROVISION_ENV must be PROD or TEST, not '$provision_env' (check $env_file)." >&2; exit 2 ;;
esac

umask 077
mkdir -p "$HOME/.homelab-provision-state"
exec ansible-playbook -i localhost, -c local \
  "$script_dir/homebrew-preflight_playbook.yml" \
  "$script_dir/terminal-ui_playbook.yml" \
  "$script_dir/dia_playbook.yml" \
  "$script_dir/install_playbook.yml" \
  --extra-vars "{\"provision_auto_approve\": $auto_approve, \"provision_env\": \"$provision_env\"}"
