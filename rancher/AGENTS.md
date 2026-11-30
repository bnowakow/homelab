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

# Proxmox2-old storage recovery pending

Disk replacement was confirmed by the user on 30 November 2026. Replacement
SMART passed and ZFS reported healthy; the NVMe maintenance taint was removed
and the node uncordoned. No further disk-replacement confirmation is needed.

Longhorn node and disk scheduling are enabled at the user's explicit request.
Keep the separate `maintenance=storage-repair:NoSchedule` taint while recovery
is pending. Latest observed volume counts: 48 healthy, zero degraded, six
detached/unknown. Both Kubernetes nodes were Ready. After revalidated cleanup
of 42 orphan directories, the Longhorn filesystem has 73 GiB free (49% used),
and disk Ready/Schedulable conditions are true. The final Kuma orphan was subsequently deleted at the user's explicit request
after confirming no live references and a completed backup; Kuma remains
configured with one live replica.

Remaining work includes replica recovery, safe storage-headroom resolution,
investigation of earlier connectivity failures and both nodes' multipathd
warnings, validation before removing the storage-repair taint, and checking
pending Traefik pods. Do not delete orphan data or lower capacity thresholds
merely to clear a warning. Preserve the existing one-rebuild-per-node limit.

Use [the recovery record and checklist](incidents/2026-11-30-nvme-recovery/README.md)
for evidence, current observations and completion criteria. Earlier retry
history is recorded there. Remove this temporary section after recovery and
validation are complete. Follow the PVC migration maintenance procedure for
any PVC migration.

# Proxmox reminder

After replacing the disk on `proxmox2-old` and copying the old disk to the new
one with `dd`, remember to try to repair Secure Boot.
