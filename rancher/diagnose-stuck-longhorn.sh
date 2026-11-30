#!/usr/bin/env bash
set -u

# Read-only diagnostics for Longhorn/Kuma pods stuck in Terminating or
# ContainerStatusUnknown. Never force-deletes pods or edits finalizers.

kubeconfig=${KUBECONFIG:-/etc/rancher/k3s/k3s.yaml}
lh_namespace=longhorn-system
kuma_namespace=${KUMA_NAMESPACE:-apps-uptime-kuma}
manager_pod=${LONGHORN_MANAGER_POD:-longhorn-manager-n4f65}
instance_pod=${INSTANCE_MANAGER_POD:-instance-manager-d3fcafc43c01bde60d0358c3be85ac94}
kuma_pod=${KUMA_POD:-uptime-kuma-856fd6dddb-6kgj5}

if [[ ! -r "$kubeconfig" ]]; then
  echo "Cannot read kubeconfig: $kubeconfig" >&2
  exit 1
fi

kc=(kubectl --kubeconfig "$kubeconfig" --request-timeout=15s)
stamp=$(date -u +%Y%m%dT%H%M%SZ)
out=${DIAGNOSTIC_OUTPUT_DIR:-/var/tmp/stuck-longhorn-$stamp}
mkdir -p "$out"

capture() {
  local name=$1; shift
  { echo "+ $*"; "$@"; } >"$out/$name" 2>&1 || true
}

capture manager-describe "${kc[@]}" -n "$lh_namespace" describe pod "$manager_pod"
capture manager-yaml "${kc[@]}" -n "$lh_namespace" get pod "$manager_pod" -o yaml
capture instance-describe "${kc[@]}" -n "$lh_namespace" describe pod "$instance_pod"
capture instance-yaml "${kc[@]}" -n "$lh_namespace" get pod "$instance_pod" -o yaml
capture kuma-describe "${kc[@]}" -n "$kuma_namespace" describe pod "$kuma_pod"
capture kuma-yaml "${kc[@]}" -n "$kuma_namespace" get pod "$kuma_pod" -o yaml
capture longhorn-node "${kc[@]}" -n "$lh_namespace" get nodes.longhorn.io proxmox2-old -o yaml
capture longhorn-events "${kc[@]}" -n "$lh_namespace" get events --sort-by=.lastTimestamp
capture kuma-events "${kc[@]}" -n "$kuma_namespace" get events --sort-by=.lastTimestamp
capture k3s-journal journalctl -u k3s --since '30 minutes ago' --no-pager -o short-iso
capture containerd-journal journalctl -u containerd --since '30 minutes ago' --no-pager -o short-iso
capture kubelet-journal journalctl -u kubelet --since '30 minutes ago' --no-pager -o short-iso
capture mounts sh -c 'findmnt | grep -E "longhorn|kubelet" || true'
capture processes ps auxww
capture pressure cat /proc/pressure/io
capture kernel-storage sh -c 'journalctl -k --since "30 minutes ago" --no-pager | grep -Ei "I/O error|read error|nfs: server|blk_update|longhorn|ext4" || true'

printf 'Diagnostics written to %s\n' "$out"
printf 'No pods were deleted and no finalizers were changed.\n'
