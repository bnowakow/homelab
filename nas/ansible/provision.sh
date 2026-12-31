#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C.utf8

usage() {
  printf 'Usage: %s [--limit aeonus.localdomain.bnowakowski.pl | --inventory inventory/aeonus.yml | --inventory inventory/nas-local.yml]\n' "$0" >&2
}

aeonus_host=aeonus.localdomain.bnowakowski.pl
aeonus_inventory=inventory/aeonus.yml
aeonus_only=false
nas_only=false
if [[ $# -gt 0 ]]; then
  if [[ $# -ne 2 ]]; then
    usage
    exit 2
  fi
  case $1 in
    --limit)
      [[ $2 == "$aeonus_host" ]] || { usage; exit 2; }
      ;;
    --inventory)
      case $2 in
        "$aeonus_inventory") aeonus_only=true ;;
        inventory/nas-local.yml) nas_only=true ;;
        *) usage; exit 2 ;;
      esac
      ;;
    *) usage; exit 2 ;;
  esac
  if [[ $1 == --limit ]]; then
    aeonus_only=true
  fi
fi

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd "$script_dir"

inventory=inventory/proxmox-vms.yml
host_group='VM and Proxmox hosts'
if [[ $aeonus_only == true ]]; then
  inventory=$aeonus_inventory
  host_group=Aeonus

  # A newly installed Aeonus may allow password SSH but not yet have the NAS key.
  if ! ssh -o BatchMode=yes -o ConnectTimeout=10 "sup@$aeonus_host" true; then
    public_key=/mnt/MargokPool/home/sup/.ssh/id_ecdsa.pub
    if [[ ! -r $public_key ]]; then
      printf 'SSH public key is missing or unreadable: %s\n' "$public_key" >&2
      exit 1
    fi
    if [[ ! -t 0 || ! -t 1 ]]; then
      printf 'Aeonus needs SSH key setup. Run ssh-copy-id -i %s sup@%s from a terminal.\n' \
        "$public_key" "$aeonus_host" >&2
      exit 1
    fi
    printf 'Installing the NAS SSH key on %s; enter the SSH password when prompted.\n' "$aeonus_host"
    ssh-copy-id -i "$public_key" "sup@$aeonus_host"
    if ! ssh -o BatchMode=yes -o ConnectTimeout=10 "sup@$aeonus_host" true; then
      printf 'Key-based SSH to Aeonus still failed; provisioning was not started.\n' >&2
      exit 1
    fi
  fi
fi
bold_blue=
normal=
if [[ -t 1 ]]; then
  bold_blue=$'\033[1;34m'
  normal=$'\033[0m'
fi
temporary_become_password_files=()
selected_become_password_file=

cleanup() {
  local password_file
  for password_file in "${temporary_become_password_files[@]}"; do
    rm -- "$password_file"
  done
}
trap cleanup EXIT

select_become_password_file() {
  local host_group=$1
  local supplied_file=$2
  local become_password

  if [[ -n "$supplied_file" ]]; then
    if [[ ! -r "$supplied_file" ]]; then
      echo "Cannot read password file for $host_group: $supplied_file" >&2
      exit 2
    fi
    selected_become_password_file=$supplied_file
    return
  fi

  umask 077
  read -r -s -p "Sudo password for ${bold_blue}${host_group}${normal}: " become_password
  printf '\n'
  if [[ -z "$become_password" ]]; then
    echo 'A sudo password is required.' >&2
    exit 2
  fi
  selected_become_password_file=$(mktemp /tmp/ansible-become-password.XXXXXX)
  printf '%s\n' "$become_password" >"$selected_become_password_file"
  temporary_become_password_files+=("$selected_become_password_file")
  unset become_password
}

provision_nas() {
  select_become_password_file NAS "${NAS_ANSIBLE_BECOME_PASSWORD_FILE:-}"
  export ANSIBLE_BECOME_PASSWORD_FILE=$selected_become_password_file
  local playbook
  for playbook in \
    github-ssh_playbook.yml \
    ssh-private-key_playbook.yml \
    zabbix-agent2_playbook.yml \
    zabbix-repository-migration_playbook.yml \
    zabbix-update-metadata_playbook.yml \
    codex-sudo_playbook.yml \
    codex-upgrade_playbook.yml \
    codex-config_playbook.yml \
    codex-workspace-check_playbook.yml \
    claude-install_playbook.yml \
    claude-upgrade_playbook.yml \
    sup-dotfiles_playbook.yml; do
    ansible-playbook -i inventory/nas-local.yml "$playbook"
  done
}

if [[ $nas_only == true ]]; then
  provision_nas
  exit 0
fi

select_become_password_file "$host_group" "${ANSIBLE_BECOME_PASSWORD_FILE:-}"
proxmox_become_password_file=$selected_become_password_file
export ANSIBLE_BECOME_PASSWORD_FILE=$proxmox_become_password_file

# The root-only bootstrap is a separate, one-time playbook.
for playbook in initial-config_playbook.yml ssh-private-key_playbook.yml git-config_playbook.yml; do
  ansible-playbook -i "$inventory" "$playbook"
done
ansible-playbook -i "$inventory" zabbix-agent2_playbook.yml
ansible-playbook -i "$inventory" zabbix-update-metadata_playbook.yml
ansible-playbook -i "$inventory" tailscale_playbook.yml
ansible-playbook -i "$inventory" proxmox-post-install_playbook.yml
ansible-playbook -i "$inventory" codex-sudo_playbook.yml
ansible-playbook -i "$inventory" codex-upgrade_playbook.yml
# Installs acl and configures workspace filesystem and network access before
# checking both accounts. Restart existing Codex sessions after provisioning.
# The NAS and OVH calls to this playbook below do the same on those hosts.
ansible-playbook -i "$inventory" codex-config_playbook.yml
ansible-playbook -i "$inventory" codex-workspace-check_playbook.yml
ansible-playbook -i "$inventory" claude-install_playbook.yml
ansible-playbook -i "$inventory" claude-upgrade_playbook.yml
ansible-playbook -i "$inventory" 1password_playbook.yml

if [[ $aeonus_only == true ]]; then
  exit 0
fi

# NAS and OVH are outside the VM inventory and can have different sudo passwords.
provision_nas

select_become_password_file OVH "${OVH_ANSIBLE_BECOME_PASSWORD_FILE:-}"
export ANSIBLE_BECOME_PASSWORD_FILE=$selected_become_password_file
ansible-playbook -i inventory/ovh.yml github-ssh_playbook.yml
ansible-playbook -i inventory/ovh.yml ssh-private-key_playbook.yml
ansible-playbook -i inventory/ovh.yml zabbix-agent2_playbook.yml
ansible-playbook -i inventory/ovh.yml zabbix-repository-migration_playbook.yml
ansible-playbook -i inventory/ovh.yml zabbix-update-metadata_playbook.yml
ansible-playbook -i inventory/ovh.yml tailscale_playbook.yml
ansible-playbook -i inventory/ovh.yml codex-sudo_playbook.yml
ansible-playbook -i inventory/ovh.yml codex-upgrade_playbook.yml
ansible-playbook -i inventory/ovh.yml codex-config_playbook.yml
ansible-playbook -i inventory/ovh.yml codex-workspace-check_playbook.yml
ansible-playbook -i inventory/ovh.yml claude-install_playbook.yml
ansible-playbook -i inventory/ovh.yml claude-upgrade_playbook.yml
ansible-playbook -i inventory/ovh.yml sup-dotfiles_playbook.yml
ansible-playbook -i inventory/ovh.yml ovh-hestia-backup-space_playbook.yml

export ANSIBLE_BECOME_PASSWORD_FILE=$proxmox_become_password_file

# Prezto is currently configured only for proxmox5 in its playbook.
ansible-playbook -i "$inventory" proxmox-prezto_playbook.yml

# Continuous TRIM for NVMe-only ZFS pools of the Proxmox VE hosts.
ansible-playbook -i "$inventory" proxmox-zfs-autotrim_playbook.yml --limit 'proxmox*'

# Dotfiles are for Proxmox hosts, NAS and OVH; non-Proxmox VMs are not targeted.
# Files and the per-host .screenrc mapping: vars/sup-dotfiles.yml.
ansible-playbook -i "$inventory" sup-dotfiles_playbook.yml --limit 'proxmox*'

# Package and firmware upgrades remain separate because apt-upgrade_playbook.yml
# may require a reboot confirmation.
