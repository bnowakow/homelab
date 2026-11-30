#!/usr/bin/env bash
set -u

# Guarded preparation for evacuating the unhealthy proxmox2-old node.
# Default is read-only. --execute only cordons and adds a NoSchedule taint.
# It never drains, scales workloads, migrates PVCs, removes etcd members,
# force-attaches volumes, deletes replicas, or reboots a host.

node=${EVACUATE_NODE:-proxmox2-old}
kubeconfig=${KUBECONFIG:-/etc/rancher/k3s/k3s.yaml}
execute=0
stamp=$(date -u +%Y%m%dT%H%M%SZ)
out=${EVACUATION_OUTPUT_DIR:-/var/tmp/evacuation-$node-$stamp}

usage() {
  cat <<'EOF'
Usage: prepare-proxmox2-old-evacuation.sh [--execute]

Default: read-only preflight and inventory.
--execute: after all safety checks pass, cordon the node and apply:
           storage-risk=true:NoSchedule

This does not drain workloads, migrate PVCs, remove an etcd member, or reboot.
PVC migration must follow longhorn/README-5-pvc-migration-maintenance.md.
EOF
}

while (($#)); do
  case "$1" in
    --execute) execute=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

if [[ ! -r "$kubeconfig" ]]; then
  echo "Cannot read kubeconfig: $kubeconfig" >&2
  exit 1
fi

kc=(kubectl --kubeconfig "$kubeconfig" --request-timeout=20s)
mkdir -p "$out"
capture() { local name=$1; shift; { echo "+ $*"; "$@"; } >"$out/$name" 2>&1 || true; }

capture nodes "${kc[@]}" get nodes -o wide
capture node "${kc[@]}" get node "$node" -o yaml
capture node-pods "${kc[@]}" get pods -A --field-selector="spec.nodeName=$node" -o wide
capture controllers "${kc[@]}" get deploy,statefulset,daemonset -A -o wide
capture pvcs "${kc[@]}" get pvc -A -o wide
capture pvcs-on-node sh -c "${kc[*]} get pods -A --field-selector=spec.nodeName=$node -o json | jq -r '.items[] | [.metadata.namespace,.metadata.name,([.spec.volumes[]? | select(.persistentVolumeClaim) | .persistentVolumeClaim.claimName] | join(","))] | @tsv'"
capture longhorn-nodes "${kc[@]}" -n longhorn-system get nodes.longhorn.io -o wide
capture longhorn-volumes "${kc[@]}" -n longhorn-system get volumes.longhorn.io -o wide
capture longhorn-pods "${kc[@]}" -n longhorn-system get pods -o wide
capture etcd-members "${kc[@]}" get pods -n kube-system -l k8s-app=kube-apiserver -o wide
capture readyz "${kc[@]}" get --raw='/readyz?verbose'
capture taints "${kc[@]}" get node "$node" -o jsonpath='{.spec.taints}'
capture emergency-ro sh -c 'findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS | grep -c emergency_ro || true'
capture pressure cat /proc/pressure/io
capture zpool-status zpool status -v
capture smartctl smartctl -a /dev/nvme0n1

echo "Inventory written to $out"

if ((execute == 0)); then
  echo "Read-only mode: no cluster changes made."
  echo "Review the inventory, complete the PVC maintenance procedure, then rerun with --execute."
  exit 0
fi

fail=0
if ! "${kc[@]}" get node "$node" >/dev/null 2>&1; then
  echo "REFUSING: node $node is not present" >&2; fail=1
fi
if ! "${kc[@]}" get --raw='/readyz' >/dev/null 2>&1; then
  echo "REFUSING: Kubernetes API is not ready" >&2; fail=1
fi
if "${kc[@]}" get nodes --no-headers 2>/dev/null | awk '$1 != "'"$node"'" && $3 ~ /control-plane|master/ {n++} END {exit !(n >= 2)}'; then
  :
else
  echo "REFUSING: fewer than two other control-plane nodes detected; do not risk etcd quorum" >&2
  fail=1
fi
if [[ -s "$out/emergency-ro" ]] && [[ $(tail -1 "$out/emergency-ro") -gt 0 ]]; then
  echo "REFUSING: emergency_ro Longhorn mounts remain" >&2; fail=1
fi
if "${kc[@]}" -n longhorn-system get nodes.longhorn.io "$node" -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}' 2>/dev/null | grep -q True; then
  echo "REFUSING: Longhorn node unexpectedly reports Ready; inspect before evacuation" >&2
  fail=1
fi

if ((fail)); then
  echo "No changes made. Resolve the listed safety gates first." >&2
  exit 3
fi

"${kc[@]}" cordon "$node"
"${kc[@]}" taint node "$node" storage-risk=true:NoSchedule --overwrite
echo "Applied cordon and storage-risk=true:NoSchedule to $node."
echo "Existing pods were not evicted. PVC migration and etcd removal remain pending."
