#!/usr/bin/env bash
# Run directly as sup, then through sudo, or via the provisioning playbook.
set -euo pipefail

sup_home=${1:-$(getent passwd sup | cut -d: -f6)}
codex_cli=$sup_home/.local/bin/codex
printf 'Host=%s account=%s HOME=%s CODEX_HOME=%s\n' \
  "$(hostname)" "$(id -un)" "$HOME" "${CODEX_HOME:-<default>}"
id
"$codex_cli" --version
codex_executable=$(readlink -f "$codex_cli")
printf 'Codex executable access path:\n'
namei -l "$codex_executable"
namei -l "$sup_home/code" "$sup_home/docker"
if command -v getfacl >/dev/null; then
  getfacl -p "$sup_home" "$sup_home/code" "$sup_home/docker" \
    "$sup_home/.codex" "$(dirname "$(dirname "$codex_executable")")" \
    "$(dirname "$codex_executable")"
fi
if command -v findmnt >/dev/null; then
  findmnt -T "$sup_home/code" -o TARGET,SOURCE,FSTYPE,OPTIONS
fi
printf 'UID and GID namespace maps:\n'
cat /proc/self/uid_map /proc/self/gid_map
printf 'Daemon socket directory metadata (no contents):\n'
stat -c '%U:%G %a %n' "/tmp/codex-daemon-$(id -u)" || true
printf 'Effective account config: sandbox settings only\n'
python3 - <<'PY'
import os
from pathlib import Path
import tomllib

config = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))) / "config.toml"
print(config)
if config.exists():
    settings = tomllib.loads(config.read_text())
    for key in ("sandbox_mode", "approval_policy", "sandbox_workspace_write"):
        print(f"{key}={settings.get(key)!r}")
PY

probe_script=$(cat <<'BASH'
set -euo pipefail
for root in "$1/code" "$1/docker" "$PWD"; do
  test -r "$root" && test -x "$root"
  probe=$(mktemp "$root/.codex-workspace-check.XXXXXX")
  trap 'rm -f -- "$probe"' EXIT
  printf "workspace check\n" > "$probe"
  test "$(cat "$probe")" = "workspace check"
  rm -- "$probe"
  trap - EXIT
done
printf "Workspace shell OK as %s in %s\n" "$(id -un)" "$PWD"
python3 - <<'PY'
import socket

# No external dependency: blocked socket creation/connect reproduces the
# sandbox failure that prevented kubectl reaching the host's Kubernetes API.
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
    listener.settimeout(5)
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    with socket.create_connection(listener.getsockname(), timeout=5) as client:
        with listener.accept()[0] as peer:
            client.sendall(b"codex-network-check")
            assert peer.recv(64) == b"codex-network-check"
print("Sandbox TCP network access OK")
PY
BASH
)

workdirs=(/tmp "$sup_home/code")
if [[ -d $sup_home/code/homelab/rancher ]]; then
  workdirs+=("$sup_home/code/homelab/rancher")
fi
for workdir in "${workdirs[@]}"; do
  for attempt in 1 2 3; do
    printf '\nCodex sandbox: cwd=%s attempt=%s\n' "$workdir" "$attempt"
    # `codex sandbox` defaults to read-only even when config.toml sets
    # workspace-write. The diagnostic must request that mode explicitly;
    # writable_roots still come from the account's existing configuration.
    if ! (cd "$workdir" && "$codex_cli" sandbox -c 'sandbox_mode="workspace-write"' -- \
      /bin/bash --noprofile --norc -c "$probe_script" codex-workspace-check "$sup_home"); then
      printf 'Codex sandbox failed as %s in %s (attempt %s).\n' "$(id -un)" "$workdir" "$attempt" >&2
      exit 1
    fi
  done
done
