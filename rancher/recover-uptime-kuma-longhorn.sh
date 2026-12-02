#!/usr/bin/env bash
set -u

# Guarded recovery helper. Read-only by default.
# It never formats, force-attaches, deletes replicas, or reboots a node.

namespace=${KUMA_NAMESPACE:-apps-uptime-kuma}
kubeconfig=${KUBECONFIG:-/etc/rancher/k3s/k3s.yaml}
volume=${KUMA_VOLUME:-pvc-326def38-faba-49f6-8a78-ebf719227220}
node=${LONGHORN_NODE:-proxmox2-old}
restart_csi=0

usage() {
  cat <<'EOF'
Usage: recover-uptime-kuma-longhorn.sh [--restart-csi]

Default: collect evidence and print status without changing the cluster.
--restart-csi: after the checks, delete only the Longhorn manager and CSI
                plugin pods on the affected node so DaemonSet/Deployment
                controllers recreate them. Requires CONFIRM_LONGHORN_RECOVERY=1.

This script never formats a disk, force-attaches a volume, deletes replicas,
reboots a node, or changes application replicas.
EOF
}

while (($#)); do
  case "$1" in
    --restart-csi) restart_csi=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

if [[ ! -r "$kubeconfig" ]]; then
  echo "Cannot read kubeconfig: $kubeconfig" >&2
  exit 1
fi

kc=(kubectl --kubeconfig "$kubeconfig" --request-timeout=15s)
stamp=$(date -u +%Y%m%dT%H%M%SZ)
out=${RECOVERY_OUTPUT_DIR:-/var/tmp/kuma-recovery-$stamp}
mkdir -p "$out"

capture() {
  local name=$1; shift
  echo "+ $*" >"$out/$name"
  "$@" >>"$out/$name" 2>&1 || true
}

capture nodes "${kc[@]}" get nodes -o wide
capture kuma-pod "${kc[@]}" -n "$namespace" get pod -l app.kubernetes.io/name=uptime-kuma -o wide
capture kuma-events "${kc[@]}" -n "$namespace" get events --sort-by=.lastTimestamp
capture volume "${kc[@]}" -n longhorn-system get volume.longhorn.io "$volume" -o yaml
capture longhorn-node "${kc[@]}" -n longhorn-system get node.longhorn.io "$node" -o yaml
capture longhorn-pods "${kc[@]}" -n longhorn-system get pods -o wide
capture longhorn-events "${kc[@]}" -n longhorn-system get events --sort-by=.lastTimestamp
capture pressure cat /proc/pressure/io
capture zpool-status zpool status -v
capture zpool-iostat zpool iostat -v 5 3
capture block-devices lsblk -o NAME,MODEL,SERIAL,SIZE,FSTYPE,MOUNTPOINTS
capture mounts sh -c 'findmnt | grep -E "longhorn|kubelet" || true'
capture storage-errors sh -c 'journalctl -k --since "2 hours ago" --no-pager | grep -Ei "I/O error|read error|nfs: server|blk_update|zfs" || true'

echo "Evidence written to $out"
echo
echo "Safety checks: do not format $volume, force-attach it, delete replicas, or reboot $node."
echo "If block-device or ZFS errors continue, stop and investigate the physical/NFS storage first."

if ((restart_csi == 0)); then
  echo "No cluster changes made. Re-run with --restart-csi only after storage checks are clean."
  exit 0
fi

if [[ ${CONFIRM_LONGHORN_RECOVERY:-} != 1 ]]; then
  echo "Refusing CSI restart: set CONFIRM_LONGHORN_RECOVERY=1 explicitly." >&2
  exit 2
fi

echo "Restarting only Longhorn manager and CSI plugin pods on $node..."
"${kc[@]}" -n longhorn-system delete pod \
  -l 'app=longhorn-manager' --field-selector="spec.nodeName=$node" \
  --wait=false
"${kc[@]}" -n longhorn-system delete pod \
  -l 'app=longhorn-csi-plugin' --field-selector="spec.nodeName=$node" \
  --wait=false

echo "Waiting for the Kuma pod and Longhorn node to reconcile..."
sleep 10
"${kc[@]}" -n longhorn-system get nodes.longhorn.io "$node" -o wide
"${kc[@]}" -n longhorn-system get pods -o wide
"${kc[@]}" -n "$namespace" get pod,svc,endpoints -o wide
