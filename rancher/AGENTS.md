# PVC migration requirement

For **any PVC migration in this cluster**, first temporarily scale application
workloads across the cluster to **zero replicas**, including applications not
being migrated. Stopping only the source application is insufficient. This is
a standing user instruction, established on 27 October 2026.

The cluster has repeatedly experienced severe I/O pressure spikes, etcd/API
failures and k3s restarts when PVC migrations ran alongside other applications.
The underlying cause is unknown. Scaling applications down is the required
mitigation; do not describe it as a proven hardware or storage repair.

Save replica counts and schedule states, prevent reconciliation from restarting
applications, and verify the workloads have actually stopped before copying.
Keep services required for Kubernetes, DNS/networking, admission, Longhorn/CSI,
and the migration itself running. After migration validation, restore the saved
application replica counts gradually; preserve applications already at zero.
Log the shutdown, migration and restoration, and update migration documentation.

Follow [the PVC migration maintenance procedure](longhorn/README-5-pvc-migration-maintenance.md).

Document every transfer-cap change, including automatic safety reductions:
record the time, previous/new limits, reason, observed I/O pressure and outcome
in the migration's cap-change record and action log. Verify the live worker
applied the limit; distinguish a requested limit from a confirmed change.

# Post-replacement follow-up

Disk replacement was confirmed on 30 November 2026. Replica rebuilding, orphan
cleanup and fresh ZFS scrub are complete: 48 attached volumes healthy, zero
orphans, about 73 GiB free; scrub repaired 0B with zero errors at 19:04:50 CET.
The reviewed Homer restore-test volume was explicitly deleted by user request.
The five remaining detached claims are disabled Filebot storage (three) and
retained Piwigo recovery data (two); do not activate/delete them merely to clear
unknown robustness. Revalidate their stopped replicas before use.

Both Kubernetes nodes are Ready with no maintenance taints. Longhorn scheduling
is enabled. Multipathd service/socket were stopped and masked on both nodes
because no multipath maps or Proxmox SAN dependencies were found; both Longhorn
multipath conditions now pass. Do not enable multipath without reviewing its
interaction with Longhorn devices. Preserve existing rebuild concurrency limits.

Still investigate earlier network instability and the proxmox3 k3s exit at
17:51:58 CET. Both hosts now have persistent, boot-enabled
k3s-etcd-latency-monitor.service collectors with verified fresh samples in
/var/log/k3s-etcd-monitor and hourly retention. They collect evidence, not alerts.
Current healthy etcd checks do not prove the underlying cause was repaired.

See [final review](incidents/2026-11-30-nvme-recovery/FINAL-REVIEW.md),
[monitoring](incidents/2026-11-30-nvme-recovery/MONITORING.md), and
[recovery checklist](incidents/2026-11-30-nvme-recovery/README.md). Follow the PVC
maintenance procedure for migrations/restores. Do not restore obsolete NVMe
cordons or maintenance taints from historical notes.

# Proxmox reminder

After replacing the disk on `proxmox2-old` and copying the old disk to the new
one with `dd`, remember to try to repair Secure Boot.

# Kavita config storage

On 26 December 2026, Kavita 0.8.9.1 in `apps-calibre` crash-looped after an
upgrade. Its startup database migration could not write a backup on the 256 MiB
config filesystem, and Traefik returned HTTP 503. Check the Kavita pod logs and
free space on `/config` before retrying an upgrade that runs database migrations.

Recovered by expanding `kavita-config-longhorn-rwo` in place to 1 GiB and
restarting Kavita after kubelet completed the filesystem resize. The PVC
manifest records the new size. Longhorn initially blocked expansion because
`proxmox2-old` was below its 25% free-space floor. The cluster setting was
temporarily lowered to 24% for the PVC resize request and immediately restored
to 25%. Check disk headroom before future expansions. This was an in-place
resize of the existing claim. Kavita logged completed migrations, had 719 MiB
available on `/config`, and the Tailscale `/home` endpoint returned HTTP 200.
