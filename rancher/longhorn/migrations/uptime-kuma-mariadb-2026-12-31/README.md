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
