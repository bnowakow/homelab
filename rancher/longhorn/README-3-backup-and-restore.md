# Longhorn backup and restore

## Native NAS backup

The live `nas-daily-backup` RecurringJob is defined in
`../fleet/infrastructure/longhorn-backups/recurring-job.yaml`.
It runs at `0 1 * * *` (01:00 in the Kubernetes controller timezone;
the generated CronJob has no explicit `timeZone`). It retains the newest
14 backups per selected volume, runs one volume at a time, and performs a
full upload every seven incremental backups. Unchanged volumes do not produce
a new backup on every run. Detached volumes are currently skipped.

On 5 November 2026 the existing RecurringJob was adopted into Fleet's
`longhorn-backups` Helm release in `longhorn-system`. Its schedule, retention
and concurrency matched Git before ownership repair. The bundle and its
current BundleDeployment were confirmed Ready at the end of the
[Fleet health repair](../fleet-health-repair-2026-11-05.md). This ownership
validation did not execute a new backup or restore test.

Target:
`nfs://nas.localdomain.bnowakowski.pl:/mnt/MargokPool/archive/Backups/rancher/longhorn`.
Backup and recovery use your NAS and Longhorn without the CloudCasa service.
The NAS must remain available and its backup data must be preserved.

Opt each migrated application PVC into this schedule:

```yaml
metadata:
  labels:
    recurring-job.longhorn.io/source: enabled
    recurring-job-group.longhorn.io/nas-backup: enabled
```

These labels are present on `apps-homer-test/homer-test-config-longhorn-rwx`
both live and in its Fleet manifest. Restore test volumes are not selected.
The Fleet files have not been committed or pushed by this procedure.

Check or run the actual scheduled job:

```bash
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
kubectl -n longhorn-system get recurringjob nas-daily-backup
kubectl -n longhorn-system get cronjob nas-daily-backup
kubectl -n longhorn-system create job --from=cronjob/nas-daily-backup YOUR_UNIQUE_JOB_NAME
kubectl -n longhorn-system logs job/YOUR_UNIQUE_JOB_NAME
kubectl -n longhorn-system get backupvolumes.longhorn.io
```

## Verification on 2026-10-08

Native job `nas-backup-test-20261008` completed successfully and created
`backup-dbc8be0668184c97` for
`pvc-3bc8aad0-e2c6-41d9-9923-1bdc76670b8c`.
The backup was restored using a separate StorageClass with `fromBackup`
pointing to that NAS backup URL, a new 10Mi RWX PVC, and a Homer pod.

- Namespace: `apps-homer-test-native-restore`
- PVC: `homer-restored`
- Restored volume: `pvc-d229fc43-effb-4944-92ef-5e3a6b6783cc`
- StorageClass: `homer-native-restore-20261008` (Retain)
- Pod: `restore-check`, assets mounted read-only
- All 43 source regular files matched their SHA-256 checksums.
- HTTP requests to `/` and `/assets/config.yml` succeeded.
- Restore manifest: `/tmp/homer-native-restore.json` (temporary).
- Source checksums: `/tmp/homer-test-source-sha256.txt` (temporary).

CloudCasa copy backup `6ac7e1d4375b3c53c0ec1e81` completed successfully.
The agent reported a live-PVC copy, about 897 KB.
CloudCasa restore `6ac7e2efbb44c249233a46db` completed with zero errors and
two warnings. It restored into the **existing** `apps-homer-test` PVC with
resource update policy; it did not create an isolated replacement volume.
Both counted warnings were rejected patches attempting to clear `spec.nodeName`
on the two existing running Homer pods. The data mover successfully wrote
43 files (897,167 bytes); these pod metadata warnings did not prevent copying.
Afterward all 43 checksums matched and Homer served both HTTP paths.
The native schedule labels survived the restore.
The PVC request was subsequently aligned from 1273Ki to its already allocated
10Mi capacity, addressing CloudCasa's separate backup capacity warning.

CloudCasa schedule inclusion/frequency/retention and a restore to a new
namespace still require confirmation from the CloudCasa service UI.
For the isolated test, restore only the PVC and map `apps-homer-test` to
`apps-homer-test-cloudcasa-restore`, retaining storage class `longhorn`.
Keep workloads excluded and use a separate read-only verification pod.

Run the reusable verification script against a pod mounting the recovered
PVC at `/www/assets`:

```bash
bash longhorn/verify-homer-restore.sh NAMESPACE POD CONTAINER /tmp/homer-test-source-sha256.txt
```

The source checksum list excludes filesystem `lost+found`. This verifies
Homer's regular files and HTTP startup, not database application consistency.
For database apps, include their database backup/quiesce procedure before
copying volumes.

The test namespace, pod, PVC, volume, and StorageClass remain for inspection.
Deleting a PVC with Retain does not remove its Longhorn data automatically;
review the associated PV/volume before eventual cleanup.

References:
- https://longhorn.io/docs/1.13.0/snapshots-and-backups/scheduling-backups-and-snapshots/
- https://longhorn.io/docs/1.13.0/snapshots-and-backups/backup-and-restore/restore-from-a-backup/
- https://docs.cloudcasa.io/help/reference-pv-types.html

## Local-path PVC archives and NAS copies of k3s snapshots

Fleet bundle `nas-filesystem-backups` schedules these jobs in Europe/Warsaw.
They use the same NAS as Longhorn, under
`/mnt/MargokPool/archive/Backups/rancher/storage`.

- At 04:15, 04:30 and 04:45, respectively, archive the entire mounted
  BookStack MariaDB, Piwigo MariaDB and YouTubeDL Material MongoDB
  `local-path` PVCs. The jobs mount the claims read-only and publish
  `pvc-*.tar.gz` files in the corresponding `db-dumps/<app>` directories.
  Archives must pass a read check before publication. MongoDB’s job accepts
  tar status 1 and logs when files changed during the live read. Fatal tar
  errors prevent publication. Because the databases remain online, these archives do not
  guarantee a consistent database image. Use the existing 02:15 logical
  dumps for database recovery.
- At 03:10 and 03:20, copy the newest recent scheduled local k3s etcd
  snapshot from `proxmox2-old` and `proxmox3` into
  `etcd-snapshots/<node>`. Each job mounts the node snapshot directory
  read-only, compares the NAS copy byte-for-byte before publication, and
  requires private destination directories (mode 0700). Keep access to
  the NFS export restricted because etcd snapshots contain cluster state
  and secrets. Preserve the k3s server token separately for disaster recovery.
  Add a node-specific job when adding an etcd server.

Each job prunes only its own published artifacts older than 14 days after a
successful write. Check the CronJobs' last successful times and recent job
logs. Archive and copy checks do not replace restore tests.

### Verification TODO

- [x] Verified the first scheduled runs on 28 December 2026. All five Jobs
  completed, and their logs recorded publication on the mounted NAS. Both
  etcd copies passed SHA-256 comparison. YouTubeDL Material logged that
  MongoDB diagnostic files changed during the live read. The archive passed
  its read check. Use the logical dump for database recovery.
- [ ] Plan an isolated restore test for a PVC archive and an etcd snapshot.
  Use the logical dumps to validate database recovery.

| Scheduled Job | Completed (CET) | Published NAS filename |
| --- | --- | --- |
| `etcd-snapshot-copy-proxmox2-old-29973730` | 03:10:16 | `etcd-snapshot-proxmox2-old-1798412403` |
| `etcd-snapshot-copy-proxmox3-29973740` | 03:20:08 | `etcd-snapshot-proxmox3-1798412403` |
| `bookstack-pvc-archive-29973795` | 04:15:09 | `pvc-20261228T031502Z.tar.gz` |
| `piwigo-pvc-archive-29973810` | 04:30:07 | `pvc-20261228T033001Z.tar.gz` |
| `youtubedl-material-pvc-archive-29973825` | 04:45:46 | `pvc-20261228T034501Z.tar.gz` |

## Backup coverage audit — 28 December 2026

Of 56 live PVCs, 51 had fresh protection: 48 completed Longhorn backups and
three successful local-path archives with separate logical database dumps.
Both current k3s servers published checksum-verified etcd copies to the NAS.

| Gap or limitation | Verified finding |
| --- | --- |
| Piwigo recovery PVC | `apps-piwigo/piwigo-mariadb-recovered-longhorn-crypto` (`pvc-bf36b606-0aab-4fad-bd8e-6031c0606a08`) has no matching completed backup in the Longhorn catalog. |
| Four other detached PVCs | Filebot config, output and watch last had completed backups on 24 October. Piwigo's `piwigo-mariadb-data-longhorn-crypto` last had one on 24 November. The daily job skips detached volumes. |
| Direct NAS mounts | Cluster jobs do not cover the mounted NAS datasets. NAS-native protection was unverified for `/mnt/PlexPool/plex` (including books and audiobooks), the Whisparr directories under `/mnt/MargokPool/archive/Movies`, and the YouTubeDL Material audio, video and subscriptions directories under `/mnt/MargokPool/archive/Data/rancher/youtubedl-material`. |
| Control-plane recovery inputs | NAS etcd copies were verified, but a separate recoverable copy of the k3s server token and node configuration was not verified. |
| NAS failure | A second copy outside the backup NAS and its failure domain was not verified. |
| Restore integrity | Scheduled publication and checksums were verified. The new PVC archives, logical dumps and etcd copies still need isolated restore validation. Live database file archives are supplemental; prefer logical dumps for database recovery. |

### Recommended follow-up

- [ ] **First, resolve the unprotected Piwigo recovery claim.** Revalidate
  that Piwigo stays stopped, review whether the retained recovery data is
  still needed, and locate any independent copy. If it is needed and no
  copy exists, arrange a one-time backup and verify it. Preserve the claim
  until that review is complete. Follow the [PVC migration maintenance
  procedure](README-5-pvc-migration-maintenance.md) for any migration or restore.
- [ ] Review the four older detached backups against the retained claims.
  Record whether their current recovery points are sufficient or whether
  a one-time refresh is needed. Keep intentionally stopped workloads
  stopped.
- [ ] Audit NAS snapshot and replication tasks for each directly mounted
  dataset above. Record the last successful run, destination, retention,
  and a sample restore result. Add separate NAS-native protection where
  the required paths are missing.
- [ ] Verify or add an encrypted, access-restricted backup of the k3s server
  token and the host configuration needed to rebuild the servers. Keep the
  token out of Git and job logs. Include access to it in the isolated
  control-plane restore checklist.
- [ ] Verify an independent copy of the NAS backup datasets. If absent,
  add replication to a separate destination and test retrieving a sample
  from that copy.
- [ ] Complete the isolated restore test above and record which artifacts
  were restored, how data was checked, and how long recovery took.
