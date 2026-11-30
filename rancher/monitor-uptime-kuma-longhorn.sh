#!/usr/bin/env bash
set -u

# Read-only incident snapshot for Uptime Kuma and its Longhorn dependency.
# Run on a k3s server as root (or a user that can read the kubeconfig).

namespace=${KUMA_NAMESPACE:-apps-uptime-kuma}
kubeconfig=${KUBECONFIG:-/etc/rancher/k3s/k3s.yaml}
out=${1:-"kuma-incident-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$out"

kc=(kubectl --kubeconfig "$kubeconfig" --request-timeout=15s)
run() {
  local name=$1; shift
  "$@" >"$out/$name" 2>&1 || true
}

date -Is >"$out/collected-at.txt"
hostname >"$out/hostname.txt" 2>&1 || true
run nodes "${kc[@]}" get nodes -o wide
run node-conditions "${kc[@]}" get nodes -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{range .status.conditions[*]}  {.type}={.status} {.reason}: {.message}{"\n"}{end}{end}'
run kuma-pod "${kc[@]}" -n "$namespace" get pod -l app.kubernetes.io/name=uptime-kuma -o wide
run kuma-describe "${kc[@]}" -n "$namespace" describe pod -l app.kubernetes.io/name=uptime-kuma
run kuma-service "${kc[@]}" -n "$namespace" get svc,endpoints,endpointslices -o wide
run kuma-pvc "${kc[@]}" -n "$namespace" get pvc -o wide
run kuma-events "${kc[@]}" -n "$namespace" get events --sort-by=.lastTimestamp
run longhorn-pods "${kc[@]}" -n longhorn-system get pods -o wide
run longhorn-nodes "${kc[@]}" -n longhorn-system get nodes.longhorn.io -o wide
run longhorn-volumes "${kc[@]}" -n longhorn-system get volumes.longhorn.io -o wide
run longhorn-replicas "${kc[@]}" -n longhorn-system get replicas.longhorn.io -o wide
run longhorn-events "${kc[@]}" -n longhorn-system get events --sort-by=.lastTimestamp
run readyz "${kc[@]}" get --raw='/readyz?verbose'
run recent-k3s-journal journalctl -u k3s --since '2 hours ago' --no-pager -o short-iso
run kernel-storage-journal journalctl -k --since '2 hours ago' --no-pager -o short-iso
run pressure cat /proc/pressure/io
run memory-pressure cat /proc/pressure/memory
run vmstat vmstat 1 5
run mounts findmnt -T /var/lib/longhorn -T /var/lib/rancher/k3s -o TARGET,SOURCE,FSTYPE,OPTIONS
run bridge-netfilter sh -c 'for f in /proc/sys/net/bridge/bridge-nf-call-iptables /proc/sys/net/bridge/bridge-nf-call-ip6tables; do printf "%s=" "$f"; cat "$f"; done'

printf 'Snapshot written to %s\n' "$out"
