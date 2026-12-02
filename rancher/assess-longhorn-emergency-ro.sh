#!/usr/bin/env bash
set -u

# Read-only assessment for Longhorn filesystems remounted emergency_ro.
# Never runs fsck, unmount, reboot, pod deletion, or workload scaling.

kubeconfig=${KUBECONFIG:-/etc/rancher/k3s/k3s.yaml}
stamp=$(date -u +%Y%m%dT%H%M%SZ)
out=${ASSESSMENT_OUTPUT_DIR:-/var/tmp/longhorn-emergency-ro-$stamp}
mkdir -p "$out"

capture() {
  local name=$1; shift
  { echo "+ $*"; "$@"; } >"$out/$name" 2>&1 || true
}

capture identity sh -c 'date -Is; hostname; uptime'
capture zpool-status zpool status -v
capture zpool-iostat zpool iostat -v 5 3
capture zfs-list zfs list -o name,used,avail,refer,mountpoint,health 2>/dev/null
capture block-devices lsblk -o NAME,MODEL,SERIAL,SIZE,TYPE,FSTYPE,MOUNTPOINTS
capture mounts sh -c 'findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS | grep -E "longhorn|kubelet|emergency_ro" || true'
capture longhorn-device-links sh -c 'ls -l /dev/longhorn 2>/dev/null || true'
capture kernel-storage sh -c 'journalctl -k --since "12 hours ago" --no-pager | grep -Ei "EXT4-fs error|Remounting filesystem read-only|I/O error|read error|nvme|sd[a-z]+|blk_update|longhorn|nfs: server" || true'
capture dmesg-storage sh -c 'dmesg --color=never 2>/dev/null | grep -Ei "EXT4-fs error|Remounting filesystem read-only|I/O error|read error|nvme|sd[a-z]+|blk_update|longhorn|nfs: server" || true'
capture pressure cat /proc/pressure/io
capture vmstat vmstat 1 5
capture k3s-status systemctl status k3s --no-pager -n 80
capture containerd-status systemctl status containerd --no-pager -n 80
capture k3s-journal journalctl -u k3s --since '2 hours ago' --no-pager -o short-iso
capture containerd-journal journalctl -u containerd --since '2 hours ago' --no-pager -o short-iso
capture etcd-ready "${K3S_BIN:-k3s}" kubectl --kubeconfig "$kubeconfig" get --raw='/readyz?verbose'
capture longhorn-node kubectl --kubeconfig "$kubeconfig" -n longhorn-system get nodes.longhorn.io proxmox2-old -o yaml
capture longhorn-volumes kubectl --kubeconfig "$kubeconfig" -n longhorn-system get volumes.longhorn.io -o wide
capture longhorn-pods kubectl --kubeconfig "$kubeconfig" -n longhorn-system get pods -o wide
capture kuma-state kubectl --kubeconfig "$kubeconfig" -n apps-uptime-kuma get pod,svc,endpoints,pvc -o wide

if command -v smartctl >/dev/null 2>&1; then
  capture smartctl smartctl -a /dev/nvme0n1
else
  echo 'smartctl not installed' >"$out/smartctl"
fi
if command -v nvme >/dev/null 2>&1; then
  capture nvme-smart nvme smart-log /dev/nvme0n1
else
  echo 'nvme-cli not installed' >"$out/nvme-smart"
fi

cat >"$out/README.txt" <<EOF
Collected: $(date -Is)
Host: $(hostname)

This is a read-only assessment. No fsck, unmount, reboot, pod deletion,
workload scaling, or Longhorn replica changes were performed.

Review kernel-storage, mounts, smartctl, nvme-smart, zpool-status,
containerd-journal, and longhorn-node first.
EOF

printf 'Assessment written to %s\n' "$out"
printf 'No filesystem repair, unmount, reboot, pod deletion, or workload scaling was performed.\n'
