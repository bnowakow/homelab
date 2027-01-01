# Uptime Kuma SQLite to MariaDB migration

## Preflight, 31 December 2026

At 09:17 CET, the Kubernetes API reported ready. Both hosts reported online
ZFS pools with physical headroom. The original Longhorn claim
`uptime-kuma-config-longhorn-rwo` was attached and healthy. Its SQLite
database contained one user, nine monitors and 925,987 heartbeat rows.
The MariaDB claim `uptime-kuma-mariadb-data` was mounted at `/config`,
with 168 GiB available on its backing filesystem. MariaDB held Kuma's
initialized schema with zero users.

Shutdown and transfer did not begin. Three attached application volumes
were degraded with one running replica each. Longhorn reported insufficient
storage for a replacement replica for all three.

- `apps-mailpile/mailpile-path1-longhorn-rwo`
- `apps-zabbix/zabbix-postgresql-data-longhorn-rwo`
- `apps-whisparr/whisparr-config-longhorn-rwo`

The Longhorn disk on proxmox2-old had about 37.9 GiB available of 147.1 GiB,
near the configured 25% minimum. Recheck replica health before stopping
applications. No workload, schedule, reconciliation, PVC, database or
transfer limit was changed.

The source uses the legacy SQLite schema. Test Kuma's schema and heartbeat
aggregation upgrades on a consistent copy before importing into the
Kuma-initialized MariaDB schema. Preserve the original SQLite database as
rollback data and validate the user, monitors and history before restoring
other applications. Follow the [PVC maintenance procedure](../../README-5-pvc-migration-maintenance.md).

## Storage follow-up

Verified root SSH access to proxmox2-old. The online Longhorn ext4
filesystem is directly on the sparse 150 GiB `rpool/longhorn` zvol.
The backing pool was healthy and reported roughly 167 GiB available to
the dataset. Longhorn reports about 37.9 GiB available on its filesystem
against a 25% minimum and needs to rebuild approximately 29 GiB of current
replica data. The three volumes each report a backup from today; those
backups have not been restore-tested in this preflight.

A proposed online grow to 200 GiB would create scheduling room while
keeping the 25% floor and existing rebuild concurrency. No resize was
performed.

## Approved storage expansion and rebuild

At 09:42:47 CET, grew the sparse zvol on proxmox2-old from 150 GiB to
200 GiB and expanded the mounted ext4 filesystem online. The filesystem
reported 197 GiB total and 79 GiB available to unprivileged processes
immediately afterward. Longhorn detected 210,779,353,088 bytes total.
See [the resize log](storage-grow.log). The free-space floor and rebuild
concurrency were preserved.

Mailpile began rebuilding before 09:44 CET. The receiving host then saw
sustained I/O pressure, API readiness errors, and a k3s restart
(`NRestarts` 5 to 6). No application shutdown or live database copy
had started. A UID-checked restoration inventory was saved at 09:46.

The importer passed a rehearsal using Kuma 2.5.14, MariaDB 11.8.6, the
source SQLite schema, and synthetic account, monitor and heartbeat records.
The rehearsal verified time-bucket rollups, MariaDB row counts, foreign
keys and the dry-run rollback before committing to the scratch database.

## Rebuild instability and write cap (Claude Code, continuing from Codex)

Shutdown, copying and import have still not started. Uncapped rebuilding on
proxmox2-old wrote about 108 MB/s. The node went NotReady at 09:54:33 and
replicas degraded repeatedly, up to 16 volumes.

Cap history, applied as a runtime cgroup v2 `io.max` write limit for `zd0`
on the Longhorn instance-manager container on proxmox2-old:

| Time (CET) | Previous | New | Observed outcome |
|---|---|---|---|
| about 09:56 | unlimited | 20 MiB/s | Whisparr rebuilt; node NotReady again about 10:05 during the next large rebuild |
| about 10:07 | 20 MiB/s | 6 MiB/s | Node Ready 10:08-10:14, pool write latency 6 s down to about 0.1 s |

Rebuild concurrency was unchanged at 1. The cap also applies to application
replica writes. It disappears if the instance-manager container restarts.
To remove it, write `230:0 wbps=max` to that cgroup's `io.max`.

The likely bottleneck, not proven, is the WD Green SN3000 500 GB NVMe: sensor 1
reached 93 C, the pool was 70% fragmented and `autotrim` was off. SMART
reported no media errors. No TRIM or pool property change was made.
Measurements are in [actions.log](actions.log).

## Traefik CRD install loop (separate, unresolved)

`helm-install-traefik-crd` fails and is recreated about every 10 seconds; the
Helm release had reached revision 128489 at 10:43 CET. proxmox2-old runs k3s
v1.36.4 (chart 40.1.4) and proxmox3 runs v1.36.7 (chart 40.1.8). The installed
Gateway API CRDs are v1.7.0, and the `safe-upgrades` admission policy rejects
the older ones. The loop adds API/etcd writes; its share of the disk pressure
was not measured. The probable repair is matching k3s versions. No policy, CRD
or k3s version was changed. `maintenance.py` ignores only this job in its
active-job check. The restoration baseline must be refreshed immediately before
shutdown because fleet-agent was recreated with a new UID.

## Orphaned replica data on proxmox2-old

At 11:14 CET, Longhorn listed 48 orphans on proxmox2-old, roughly 80 GB by
`du`, with no matching replica record. Records were detected at 10:08; the data
origin was not established. The filesystem had 38 GB available, below the 25%
floor, so no new replicas can be scheduled there. Existing replicas can still
rebuild. Nothing was deleted; cleanup needs user approval.

## Result: migration complete

All times CET, 31 December 2026.

| Time | Step |
|---|---|
| 11:17-11:19 | Fresh restoration baseline, then cluster-wide shutdown verified. AdGuard, Traefik, cert-manager, Rancher webhook and Longhorn stayed up |
| 11:20-11:24 | Read-only copy at 8 MiB/s and schema upgrade of the copy; integrity check ok |
| 11:24 | Trial import rolled back, then committed import; row counts identical |
| 11:25 | Kuma started on MariaDB |
| 11:26-12:16 | Applications restored; paused twice for disk pressure on proxmox2-old |
| 13:34 | All 68 workloads and 14 schedules match the baseline; 48 attached volumes healthy |

Imported: 1 user, 9 monitors, 1 notification, 13,156 heartbeats, 684 daily,
6,462 hourly and 11,304 minutely statistics. Kuma's own upgrade condensed the
925,987 source heartbeats. Values matched in the 10 populated tables compared,
except hourly/daily average ping, which MariaDB stores as `float(20,2)`
(difference at most 0.005 ms). All nine monitors were up at 13:34.

**Rollback data:** `kuma.db` and `kuma.db-wal` remain on
`uptime-kuma-config-longhorn-rwo`. Do not delete them until rollback is no
longer wanted. Results recorded after 11:25 exist only in MariaDB, whose
`uptime-kuma-mariadb-data` claim is `local-path` on proxmox2-old and therefore
has no Longhorn replica.

## Disk recovery on proxmox2-old

- 45 verified orphans deleted (`orphans-deleted.json`); 105 GB free afterwards.
  The old Zabbix orphan `...-ee28aaa6` was kept.
- Autotrim enabled on proxmox2-old and proxmox3 with
  `nas/ansible/proxmox-zfs-autotrim_playbook.yml`.
- `zpool trim -r 100M rpool` ran 13:04-13:29. Average write latency was
  measured in seconds during the incidents and 0.6 ms near the end of the TRIM.
  Load also fell in that period, so the TRIM is a likely, not proven, cause.
- The 6 MiB/s Longhorn write cap is still applied; removal awaits the user.

## Open items

- `upgrade-k3s-rancher.sh` now uses `ingress.tls.source=secret` with the
  `letsencrypt` ClusterIssuer annotation. Checked with `helm template`; not yet
  exercised by a real Rancher upgrade.
- The k3s join token was printed in an agent session transcript. The user
  decided on 31 December not to rotate it.
- Fleet bundle `cloudcasa` reports Modified (ownership and deployment drift).

## MariaDB backup

Added `uptime-kuma-db-dump` to `fleet/apps/db-backups`: nightly at 02:15 to the
NAS folder `db-dumps/uptime-kuma`, kept 14 days, applied with `fleet apply`.
A manual run at 14:14 wrote 866,635 bytes and was then loaded into a scratch
MariaDB 11.8.6 container as a restore test. The live database now gains rows
every minute, so its counts run slightly ahead of any dump.

## k3s upgrade on proxmox2-old

Upgraded v1.36.4 to v1.36.7 at 17:18 CET by replacing the binary, checked
against the official SHA-256, and restarting k3s; service settings unchanged.
The node was Ready again in about 20 seconds. `helm-install-traefik-crd` then
completed at revision 130920 and stopped recurring. Rollback material on the
node: snapshot `pre-k3s-1367-proxmox2-old-1798733868` and
`/usr/local/bin/k3s.v1.36.4`.

## Traefik rollout and remaining autotrim hosts

- Traefik now replaces one pod at a time (`maxSurge: 0`, `maxUnavailable: 1`),
  because a surge pod can never get host ports 80/443 on two occupied nodes.
  Each node's own IP stops serving for several seconds during a rollout.
- Fleet could not apply this at first: a manual `kubectl apply` on 15 November
  still owned `spec.valuesContent` of HelmChartConfig `kube-system/traefik`. The
  live value matched Git, so only that stale managedFields entry was removed.
  Do not `kubectl apply` this object by hand; use `fleet apply`.
- Autotrim enabled on proxmox4 and proxmox5. Their SSH host keys were verified
  against the RSA keys in the Proxmox cluster's records on proxmox2-old.

## Cap change after the migration

| Time | Previous | New | Reason | Observed |
|---|---|---|---|---|
| 2026-12-31 23:54 CET | 6 MiB/s | 12 MiB/s | Normal app writes (Sonarr 17:58, Zabbix vacuum 20:21-20:37) hit the cap while the SSD answered in under 1 ms | Before: `full avg10=0.01 avg60=0.09 avg300=0.20 total=6583679597`. After about 32 s: `23:54:51 longhorn writes 976 KiB/s full avg10=0.18` |

User approved. Confirmed in the live instance-manager `io.max`. No rebuild has
been tested at 12 MiB/s; go back to 6 MiB/s if proxmox2-old struggles. The cap
is lost when the instance-manager pod or host restarts.
