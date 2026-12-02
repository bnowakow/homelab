# Post-replacement review — 30 November 2026, ~18:53–18:58 CET

## Detached claims

Repository-wide documentation searches were cross-checked against migration
records, current PVC/PV mappings, pod mounts, Deployment claim references and
Longhorn objects. All six claims remain Bound, intentionally unmounted. No
claims were attached, removed or modified during this review.

| Namespace / claim | Explanation and evidence | Disposition |
| --- | --- | --- |
| apps-filebot / filebot-config-longhorn-rwo | Filebot intentionally has zero replicas; its Deployment references this claim. [Migration README](../../longhorn/migrations/filebot-2026-10-24/README.md) and [results](../../longhorn/migrations/filebot-2026-10-24/RESULTS.md) explicitly require keeping Filebot disabled. | Keep; revalidate before later activation. |
| apps-filebot / filebot-output-longhorn-rwo | Preserved empty output storage; output mount intentionally disabled. Same migration records. | Keep; review size before activation. |
| apps-filebot / filebot-watch-longhorn-rwo | Preserved empty watch storage; watch mount intentionally disabled. Same migration records. | Keep; review size before activation. |
| apps-piwigo / piwigo-mariadb-data-longhorn-crypto | Original encrypted database retained as rollback data. Production now mounts piwigo-original-copy-longhorn-crypto. [Piwigo recovery record](../../longhorn/migrations/piwigo-2026-11-27/README.md), especially the prepared production recovery section. | Preserve original; no automatic deletion. |
| apps-piwigo / piwigo-mariadb-recovered-longhorn-crypto | Unused recovery target; documentation explicitly says it remains preserved but unused. The production claim is different. | Retain pending a separate cleanup decision. |
| apps-homer-test-native-restore / homer-restored | Isolated native restore drill from 8 October; 43 checksums and HTTP checks passed then. [Backup/restore guide](../../longhorn/README-3-backup-and-restore.md). No current consumer. | Historical test artifact, not a broken production workload; optional later cleanup. |

Each detached volume currently has one stopped replica on proxmox3, despite a
desired replica count of two. Unknown robustness is expected while detached,
but this is NOT proof of two-copy redundancy or current file integrity. Recheck
and rebuild before using these claims. Detached recurring backups were explicitly
documented as skipped for Filebot. No restore test was run during this review.

## Longhorn multipath warning

Both nodes report Multipathd=False with reason MultipathdIsRunning. The daemon
can claim Longhorn iSCSI block devices and cause mount-busy/attachment failures.
This is a compatibility warning, not proof of an active data or mount failure.
[Official explanation](https://longhorn.io/kb/troubleshooting-volume-with-multipath/).

multipath -ll returned no maps on either host. multipathd show paths on proxmox3
lists sd devices with orphan status (unmapped paths); these are NOT Longhorn
orphan replica directories. proxmox2-old has no listed multipath paths. All active
pods and workloads are ready. Before disabling multipath or configuring exclusions,
verify Proxmox/SAN dependencies; this review made no service/config changes.

## Current validation

- Both Kubernetes nodes Ready; neither has a maintenance taint. No active
  Deployment/StatefulSet below desired readiness; no nonready active pods.
- All 48 attached volumes healthy; running/nonfailed replica counts and engine
  RW counts match desired replicas. No attached-volume count exception found.
- All three etcd voters started and healthy: proxmox2-old, proxmox3 and proxmox5
  (etcd-only member, absent from Kubernetes Node list). Same Raft term/index/
  applied index across endpoints; no etcd alarms; API readyz passes.
- Bidirectional 10-packet ping: zero loss, ~0.40 ms average proxmox3 -> old host,
  ~0.24 ms reverse. Replacement NIC rx/tx errors zero; no post-start link flaps
  found in the sampled kernel log. proxmox3 has 22 cumulative rx_missed_errors;
  a single counter sample cannot establish when or why they occurred.
- Replacement NVMe SMART passed, critical warning 0, media/integrity errors 0,
  error log entries 0, temperature 28 C. 14 cumulative unsafe shutdowns recorded;
  not proof of an active disk fault. ZFS ONLINE, zero read/write/checksum errors.
  Last scrub shown is 8 November, predating replacement: a fresh scrub is not
  verified. Pool reports optional unsupported/not-enabled features; no upgrade
  was performed and pool version upgrades are not required to close this incident.
- Longhorn filesystem 49% used / 73 GiB available; orphan cleanup previously
  verified complete. No capacity-threshold change required.
- k3s active on both nodes. proxmox2-old NRestarts=0; proxmox3 NRestarts=3 with
  last start 17:52:04. At 17:51:55 logs show slow etcd ReadIndex, API lease-update
  timeout and lost cloud-controller leadership; process exited status 1 at
  17:51:58 and restarted. This is an outstanding stability investigation, not
  evidence of continuous stability since disk replacement. Present health passes.
- HTTP spot checks: Homer without auth 200; Piwigo and Kuma 302. Redirects prove
  ingress responds, not authenticated user flows or application data correctness.
- mokutil reports SecureBoot disabled on proxmox2-old. The separate Proxmox
  reminder in AGENTS.md still applies; no bootloader/firmware changes made.

## Still open

1. Explain earlier network latency/packet loss and the later proxmox3 k3s exit;
   current healthy checks do not establish the root cause or a permanent repair.
2. Resolve multipath compatibility after checking storage dependencies.
3. Follow the existing Secure Boot repair reminder, and consider a separately
   scheduled post-replacement scrub. No scrub or boot changes started here.
4. Restore testing / later disposition of retained Piwigo and Homer claims are
   separate follow-ups; follow the cluster-wide PVC maintenance rule for restores.

## Follow-up superseding earlier findings (~19:05 CET)

Homer restore-test PVC/PV/Longhorn volume deleted at explicit user request;
remaining detached claims are the three disabled Filebot claims and two retained
Piwigo claims. Multipathd service/socket stopped, disabled and masked on both
hosts; both Longhorn Multipathd conditions now True. Two manager pods were
replaced sequentially and both are Ready. Fresh ZFS scrub finished at 19:04:50,
repaired 0B with zero errors. Persistent evidence collectors installed, enabled
and verified on both hosts; see MONITORING.md. All three etcd endpoints healthy,
all active workloads ready, 48 attached volumes healthy, zero orphans.

Remaining: root-cause investigation of intermittent etcd/network instability
and the separate Secure Boot reminder. Retained claims stay untouched. Older
statements above about multipath being active, scrub unverified, or the Homer
claim retained describe the earlier review snapshot, not the current state.

## Investigation handoff (~20:14 CET)

Both persistent collectors were verified running with fresh samples at ~19:55.
A proxmox3 capture directory timestamped 20:10:01 was subsequently found but
not inspected. Further investigation was blocked by session SSH/network and
root-only file access restrictions; no fix was applied and no root cause was
established. See [the monitoring handoff](MONITORING.md#investigation-handoff--30-november-2026-2014-cet)
for evidence limits and next steps. Stability investigation remains open.
