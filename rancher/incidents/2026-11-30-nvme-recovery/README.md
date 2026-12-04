# NVMe replacement: Longhorn replica recovery

2026-11-30, Europe/Warsaw. User confirmed disk replacement and explicitly
requested Longhorn enablement and monitoring. This operation rebuilds existing
Longhorn replicas; no PVC migration or claim cutover is being performed.

## Outstanding tasks after disk replacement

Status recorded on 30 November 2026 from the latest status check; these counts
are a snapshot, not a continuously updated dashboard.

- Disk replacement confirmed by the user; replacement SMART passed and ZFS
  reported healthy. NVMe maintenance taint removed and node uncordoned.
- Both Kubernetes nodes Ready. Longhorn node and disk allowScheduling=true on
  proxmox2-old; the separate maintenance=storage-repair:NoSchedule taint remains.
- Latest volume inventory: **28 healthy, 20 degraded, 6 detached/unknown**.
  Detached/unknown does not by itself establish data loss or a failed volume.
- Longhorn reports the replacement disk below its 25% free-space threshold and
  therefore not schedulable for additional replica placement, despite scheduling
  being enabled in spec. The latest host filesystem sample had 25 GiB available.
- Last monitoring samples showed both local etcd health endpoints passing and
  zero k3s restarts on proxmox2-old. Monitoring is not running persistently.

Remaining work:

- [x] Finish replica recovery and verify the intended replica count and healthy
  replica placement for every attached volume. Review the six detached volumes
  against intended application state; do not attach them merely to change status.
- [x] Resolve storage headroom before remaining rebuilds exhaust space. Review
  the 43 orphan replica records on proxmox2-old, map each to its actual directory,
  and verify it is unreferenced and not needed for rollback before any cleanup.
  Alternatively assess expansion of the Longhorn backing filesystem; underlying
  ZFS pool free space does not automatically enlarge its 150 GiB zvol. Preserve
  healthy replicas and reserve thresholds while deciding the capacity solution.
- [ ] Investigate the earlier ~1.1–1.4 second network latency, packet loss,
  NotReady transitions and etcd health timeouts. Connectivity later recovered to
  ~0.26 ms, but the cause is unknown; disk replacement is not proof of a repair
  for those symptoms. Check stability during and after rebuilding.
- [x] Investigate and resolve Longhorn's MultipathdIsRunning warning on both
  nodes, checking legitimate multipath dependencies before service changes.
- [x] After storage and control-plane validation, remove the separate
  maintenance=storage-repair:NoSchedule taint and verify normal scheduling.
  Do not rebalance application pods solely because the node becomes available.
  Recheck the two pending Traefik pods and their current scheduling events.
- [ ] Close this recovery record with final replica, capacity, SMART/ZFS, etcd,
  node and application checks; remove the temporary recovery section from
  AGENTS.md once all recovery work is complete.

This checklist documents follow-up work; no orphan deletion, expansion,
threshold adjustment, multipath change or maintenance-taint removal has been
performed as part of documenting it. Preserve the existing one-rebuild-per-node
limit unless a deliberate change is made and recorded. For any PVC migration,
follow the cluster-wide application shutdown procedure in
[the maintenance guide](../../longhorn/README-5-pvc-migration-maintenance.md).

## Action log

- 16:07:39 CET: enabled Longhorn node and default-disk scheduling on proxmox2-old;
  confirmed live spec values true and Ready/Schedulable conditions true.
- Preserved Kubernetes maintenance=storage-repair:NoSchedule taint.
- Preserved existing rebuild concurrency limit of 1 per node and sync limit 1.
  No transfer cap or concurrency change requested or applied.
- Baseline: 46 degraded attached, 2 healthy attached, 6 detached/unknown volumes.
- Baseline replacement host: SMART passed, ZFS ONLINE (298 GiB free), Longhorn
  filesystem 82 GiB available; full I/O PSI avg10 0.00; k3s NRestarts=0.
- Both local etcd health endpoints passed before enablement.
- Automatic monitoring checks volume/rebuild status, replacement-host full I/O
  PSI, k3s restarts and both etcd health endpoints every ~10 seconds. It disables
  new replica scheduling if full PSI avg10 exceeds 20%, etcd is unhealthy or
  replacement-host k3s restart count changes. This stops new scheduling, not an
  active rebuild. Monitor errors require operator review.

Machine-readable observations are in monitor.jsonl. The pre-change node,
volume inventory and global settings are saved alongside this record.

## Cap-change record

No cap changes. Existing concurrency remains 1 replica rebuild per node and
1 concurrent sync; V1 reports appliedRebuildingMBps=0 (no bandwidth cap).

## Recovery attempt paused

- ~16:08:34 CET: first rebuild reached 79%, replacement-host full I/O PSI
  avg10 0.83%, both etcd health endpoints passed; no k3s restart.
- ~16:09 CET: rebuild reached 97%, monitoring SSH request timed out. Independent
  check connected to local etcd HTTP listener but got no body within 5 seconds.
- ~16:09 CET: disabled Longhorn node scheduling (live spec confirmed false).
- Longhorn reported FailedRebuilding / error reading from server: EOF on first
  rebuilt replica, PVC b86eaeed-3cca-4bce-b4da-f08919e2b096. Kubernetes subsequently
  reported proxmox2-old NotReady (NodeStatusUnknown). No active rebuild appeared
  in the subsequent engine status inventory.
- 16:10 CET: ping from proxmox3 to 10.0.0.72 showed ~1.1–1.2 second RTT and packet
  loss. Host reported low I/O PSI (full avg10 0.00), k3s NRestarts=0, and no recent
  k3s warning journal entries. These observations do not establish root cause.
- 16:10:57 CET: also restored disk allowScheduling=false. Both Longhorn node and
  disk scheduling are disabled; Kubernetes maintenance taint remains.
- Global concurrency/sync/bandwidth settings unchanged throughout. No transfer
  cap changes were made. Automatic monitor exited on a command timeout; the
  scheduling pause was performed manually and confirmed through the API.
- Volume counts remained 46 degraded, 2 healthy, 6 detached/unknown. No claim
  cutovers, replica-count reductions, application scaling or disk/network resets.

## Explicit retry, 16:12–16:13 CET

- User requested retry. Node still NotReady; preflight ping ~1.15s with 25%
  loss. Replacement-host SSH requests timed out; surviving host etcd healthy.
- 16:12:33: enabled node and disk scheduling, live spec confirmed true/true.
- Rebuild of PVC 8a77b8d0-23e1-45dd-b2d1-35e5c8786353 started, but stayed at
  2% across all four samples from 16:12:47 through 16:13:18. Node remained
  NotReady. No new reported rebuild error in those samples.
- 16:13:28: disabled node and disk scheduling again, live spec confirmed
  false/false, because host/etcd monitoring remained unavailable and node had
  not recovered. This prevents new scheduling; it does not cancel an active
  rebuild. Last engine snapshot is retry-engines-after.json.
- Ping still ~1.19 seconds. Volume counts unchanged (46 degraded, 2 healthy,
  6 unknown). Global concurrency, replica counts and transfer caps unchanged;
  no cap change requested or applied. Kubernetes maintenance taint retained.

## Third enablement, 16:17:11 CET

User explicitly requested re-enablement again. Longhorn node and disk scheduling
were enabled and live values confirmed true/true. Node remained NotReady and
volume counts remained 46 degraded, 2 healthy, 6 unknown at enablement. No active
rebuild was listed in the initial engine snapshot. Existing rebuild concurrency
remains 1; no cap changes. The separate maintenance taint was absent at inspection
(only automatic unreachable taints remained), so it was restored to keep
application scheduling blocked during recovery. Longhorn scheduling is left enabled.

## Monitoring 16:18–16:22 CET

Observed stalled recovery initially (no active rebuild, 46 degraded). At 16:19:41
Longhorn node and disk became Ready; Kubernetes node also Ready. Ping recovered
from ~1.37 seconds to ~0.26ms. Both local etcd health checks passed; replacement
host k3s NRestarts=0 and I/O PSI was initially zero. Instance-manager recreation
waited through a two-minute controller backoff, then became running around 16:21.
A new rebuild of PVC 885c02ea-0331-4c7e-9408-e07f7ac6ec70 advanced from 0% to 15%
at 16:22:19 and 37% at 16:22:39 with no reported error. Full PSI avg10 sampled
0.52%, both etcd checks still healthy. Volume counts remain 46 degraded, 2
healthy, 6 unknown until rebuilds complete. Longhorn scheduling remains enabled;
no caps, settings, workloads or taints changed during this monitoring window.
Samples are in third-monitor.jsonl. Monitoring window ended after the 16:22:39
sample; this is not a persistent background monitoring service.

## Follow-up monitoring 16:38–16:41 CET

Healthy volumes increased 19 -> 26; degraded decreased 29 -> 22. Six detached
volumes remain unknown. Sequential rebuilds advanced without reported errors
in the sampled rebuild status. Both nodes Ready throughout; both local etcd
health endpoints passed in all ten samples; replacement-host NRestarts=0.
Full I/O PSI avg10 fell from 0.82% to 0.00%. No settings, caps or scheduling
states changed. Longhorn scheduling remains enabled, concurrency unchanged.
Capacity warning: Longhorn reports replacement disk below 25% free-space
threshold for new placement; df at ~16:38 showed 27 GiB available (81% used).
Underlying pool had 255 GiB free. 43 orphan replica records exist on that node;
no orphan deletion, filesystem expansion or threshold changes performed.
Existing scheduled replicas continued rebuilding despite placement warning.
Samples in followup-monitor.jsonl; observation window ended at 16:41:39 CET.

## Read-only orphan audit, 17:45 CET

See [the audit](ORPHAN-AUDIT.md): 43 orphan directories use 58.65 GiB; none
is referenced by a live replica or observed open process handle. 42 volumes have
two healthy RW replicas. The Kuma volume has only one configured replica; retain
its orphan pending backup/rollback review. No data deleted or settings changed.

## Orphan cleanup completed, 30 November ~17:49 CET

Fresh validation identified 42 unused directories with no live replica or open
process references, two running replicas on separate nodes per associated
volume, healthy volume state and two RW engine entries. Completed backups dated
30 November were recorded for all candidate volumes (restore tests not performed).
Deleted only these 42 explicitly named orphan CRs via the documented Longhorn
orphan lifecycle, in ascending size order, checking first deletion and volume
health before continuing. Live orphan UIDs, directory names, volume health and
replica references were rechecked before each deletion.

All 42 directory removals were confirmed on disk. Allocated orphan data removed:
58.56 GiB. Filesystem changed from ~90% used / 15 GiB free to **49% used / 73 GiB
free**. Longhorn disk Ready=True and Schedulable=True. All 48 attached volumes
remain healthy; six detached volumes remain unknown. Both local etcd health
checks passed; final full I/O PSI avg10 0.01%.

Retained the single Kuma orphan (about 97 MiB), because Kuma has only one
configured live replica. Its backup/rollback review remains outstanding. No
replica counts, free-space thresholds, transfer caps, concurrency settings or
application taints changed. Plan and per-deletion action log are saved in
orphan-cleanup-plan.json and orphan-cleanup-actions.jsonl. Cleanup method:
https://longhorn.io/docs/1.13.0/advanced-resources/data-cleanup/orphaned-data-cleanup/

This supersedes earlier space warnings and audit statements that no deletion
had been performed. Historical measurements above remain as the action record.

## Final Kuma orphan removed

2026-11-30T17:58:43.586067+01:00 — User explicitly requested
deletion of the retained Kuma orphan after safety review. Deleted orphan
`orphan-d4f52668ca61351b41866ac6ea4a139416efd82a8ac5e2b0ddb78e29b7610097`
through Longhorn. On-disk directory removal confirmed. Kuma volume remained
attached/healthy. Previous check found no directory references or open handles
and a completed backup from 2026-11-30T00:28:06Z (restore not tested).
Kuma remains configured with one replica. No replica-count or cap changes.

## Final review and checklist reconciliation

See [FINAL-REVIEW.md](FINAL-REVIEW.md) for the detached-volume evidence,
multipath explanation, current validation and outstanding stability findings.
Completed checklist boxes refer to verified current outcomes; the maintenance
taint was already absent, not removed by this review. Earlier single-Kuma-orphan
instructions were superseded by its explicitly requested deletion.

Replica rebuilding, capacity cleanup, detached-claim classification and normal
scheduling checks are complete. Stability investigation and multipath work remain
open; closeout is therefore not checked. The separate Secure Boot reminder remains.

## Requested follow-up actions — 30 November 2026, ~19:00–19:05 CET

- User reviewed and authorized deletion of the Homer restore-test volume.
  Verified no consuming pods; saved PVC/PV metadata, then deleted
  apps-homer-test-native-restore/homer-restored, its Retain PV and the explicit
  Longhorn volume pvc-d229fc43-effb-4944-92ef-5e3a6b6783cc. No production Homer
  claim was touched. Now 48 attached/healthy and five detached/unknown volumes.
- Both hosts had no multipath maps and no Proxmox iSCSI/RBD storage configured;
  local storage was ZFS. Mounted mapper devices on proxmox3 were encrypted PVCs,
  not multipath maps. Disabled/stopped and masked multipathd.service and
  multipathd.socket on both nodes. Restarted Longhorn manager pods sequentially,
  waiting for each replacement Ready, to refresh the 1800-second environment
  check. Both nodes now report Multipathd=True, empty warning message. All
  active workloads remain ready. No engine/replica or k3s restart was requested.
  Rollback if legitimate multipath is later required: unmask the two units,
  configure Longhorn device exclusions before enabling the service/socket.
- Found no active latency collector on either host. Installed persistent,
  enabled k3s-etcd-latency-monitor services and hourly retention on both;
  verified running with NRestarts=0 and fresh 15-second metric samples.
  See [monitoring configuration and limits](MONITORING.md). Collectors capture
  evidence locally and do not send alerts. Existing source script was reused.
- Fresh replacement-pool scrub started 19:01:45 CET and completed 19:04:50 CET:
  repaired 0B, zero errors. Sampled I/O pressure stayed low and local etcd health
  passed throughout; samples saved in scrub-monitor.jsonl. Final cluster-wide
  etcd health confirmed all three endpoints healthy (~4.3–4.5ms).
- Final state: both Kubernetes nodes Ready, all active Deployments/StatefulSets
  at desired readiness, 48 attached healthy volumes, five detached retained
  claims, zero Longhorn orphans. Both multipath checks pass. No replica-count,
  concurrency, transfer-cap, capacity-threshold or application-taint change.

The earlier network/lease-timeout root cause remains unproven; persistent
collectors now cover both Kubernetes hosts for recurrence. Leave investigation
and final incident closure open rather than claiming permanent repair.
Secure Boot remains disabled and the separate Proxmox reminder is retained;
this task did not change firmware/bootloader or reboot a host.
