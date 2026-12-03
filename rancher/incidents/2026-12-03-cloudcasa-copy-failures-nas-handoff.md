# CloudCasa copy failures — NAS Codex handoff, 3 December 2026

## Task

Continue the user's request to fix CloudCasa backups from a Codex session on
the NAS. Start with read-only MinIO investigation. Preserve existing backups.
No repository repair has been applied or validated.

This supersedes the current-state assumptions in
[the earlier PENDING handoff](2026-12-03-cloudcasa-pending.md), which could not
be edited because its file permissions denied writing in the investigating
session. That note records an earlier access-limited investigation.

## Confirmed agent recovery and remaining problem

Initial live checks found `cloudcasa-io/kubeagent` at zero replicas, while
`cloudcasa-kubeagent-manager` was Running and repeatedly logging:

```text
getKAserverAddress(): Endpoint for KA found, but, IP address not yet bound
```

The user authorized restoring the agent. This command succeeded:

```sh
kubectl -n cloudcasa-io scale deployment/kubeagent --replicas=1
```

Its initial 120-second rollout check timed out during image download.
Later checks confirmed both manager and agent Running at
`3.1.0-production.52`, and the agent received and executed the job below.
The intervening upgrade/recreation was observed, not performed or attributed
by this investigation. The original manager was `.48`; the original stopped
agent was `.50`. Fleet source still pins `.48` for chart `3.4.7` in
`fleet/infrastructure/cloudcasa/fleet.yaml`; re-read it before changing it.
No Fleet changes were made. No evidence currently shows that a Fleet change
would fix repository decryption. Review upgrade ownership separately before
changing the pin; do not blindly downgrade the working agent.

Why the agent was scaled to zero remains unknown. Maintenance code includes
CloudCasa in application shutdowns, but no matching action record established
the cause. Live `kube-system` UID was
`2f7a1045-6c28-40dc-b113-5f00cc507909`; it was not compared with the portal.
The previous UID-mismatch hypothesis remains unproven.

## Job and timeline

- Cluster display name: `rancher-proxmox3.2`.
- Backup: `Mon,Fri-30_day_retention proxmox3.2`.
- Job: `6b10c7d3a4acbcbd5a6fde97`, type K8S COPY.
- Times below are CET (UTC+1); raw pod logs use UTC, one hour earlier.

| Time | Verified observation |
| --- | --- |
| 02:37:24 | Agent received backup request. |
| 02:37:28 | MinIO PutObject permission validation succeeded; helper created. |
| 02:41:44 | Helper Ready after a 4m15s image pull. |
| 02:43:13 | Kubernetes-object Backup resource Completed, 4,869/4,869 items. |
| 02:43:25 | Agent started uploading about 81.8 MB of catalogue bundle to CloudCasa. |
| 02:50:49 | Catalogue upload completed; `CATALOG_BACKUP_RESULT` requested. |
| 02:51 onward | PVC copy/offload stage ran; many movers failed loading encrypted Kopia indexes. |
| 02:57:35–38 | `OffloadDone()` sent, cleanup completed, job removed from agent JobStore; agent reported free. |

The long catalogue-upload silence was not a stall: socket counters increased
from about 75.2 MB to 80.1 MB before completion. This was only an intermediate
stage, not an ETA for the whole K8S COPY job.

Portal screenshots/text initially showed `Backup Successful.` alongside RUNNING.
That message describes the completed object-backup stage, not successful PVC
copy. Final portal classification was not independently retrieved after
offload ended. Expect failures/partial coverage, not a fully successful backup.

The actual resource is `backups.cloudcasa.io`, not `backups.velero.io`:

```sh
kubectl -n cloudcasa-io get backups.cloudcasa.io \
  6b10c7d3a4acbcbd5a6fde97 -o jsonpath='{.status}{"\n"}'
```

## Failure evidence

Many namespaces failed before PVC data reads/transfers with errors like:

```text
unable to create shared content manager: error loading indexes:
error downloading indexes: error loading index blob
xn2_099a1ce3ee06100336506d1bad6a33ea-s386d0dfecee45795146-c1:
decrypt blob: ... unable to decrypt content: cipher: message authentication failed
```

That example is Sonarr. Matching failures were observed for mailserver,
Profilarr, AdGuard Home, Jellyseerr, Audiobookshelf, YouTubeDL Material,
BookStack, Flaresolverr, Scrutiny, DuckDNS, Calibre/Kavita, Cleanuparr,
Filebot, Homer/Homer test, Prowlarr, Radarr, Uptime Kuma, Smokeping,
Mailpile, Ubooquity, Authelia, DDClient, Zabbix and Openbooks.
This list is observed scope, not an exhaustive audited per-PVC inventory.

Agent progress messages explicitly reported **Piwigo and Jenkins namespace
copies completed**. This does not constitute a restore test or prove complete
coverage of every intended claim. Successes show the failure is not universal.

Whisparr was different: about 151 MB read and 111 MB transferred before
`SnapshotCreator.CreateSnapshot(): Upload ... failed with 1 errors`.
Estimated source size was 2,291,362,676 bytes. The detailed mover log had already
been removed locally when inspected; retrieve its uploaded job logs to identify
the underlying file/upload error rather than assuming it is the same failure.

The helper listed three local-path volumes skipped by snapshot/file-backup
paths: Piwigo MariaDB, BookStack MariaDB and YouTubeDL MongoDB. This is not the
final copy-stage inventory: later CloudCasa movers also attempted local-path
claims. Do not equate that helper summary with final PVC coverage.

Both Kubernetes nodes remained Ready during sampled checks. No evidence linked
these authentication failures to the portal's zero-days-remaining trial banner.
Neither healthy node checks nor low CPU/memory readings establish disk health
or resolve the earlier cluster I/O/network incidents.

## Strong lead: NAS cleanup script

Inspect this file from the homelab repository root:

```text
nas/minio-s3-delete-manualy-files-older-than.sh
```

It contains active commands adding 32-day bucket expiration and editing a rule
to 7 days, plus a historical comment explicitly recording these same Kopia
index/decryption errors after `rm --older-than 10d`. It also contains commented
bucket deletion/recreation commands. **Do not execute the script.**

This is a strong historical lead, not proof that those lifecycle rules are
currently active or that they caused this run's failures. Check live rules and
object history. Key mismatch, recreated format metadata and damaged objects
remain possibilities. No live repository contents were inspected yet.

An attempted preventive edit to comment out the expiration mutations failed
with a file write-permission error. The script remains unchanged. Correct it
from the NAS checkout, preserving the historical evidence and making its
default behavior read-only. This alone will not remove existing live rules.

## NAS access and private-network setting

- NAS: `nas.localdomain.bnowakowski.pl`, resolved inside the agent to `10.0.0.20`.
- MinIO endpoint: `https://minio.nas.localdomain.bnowakowski.pl/`, same IP.
- Bucket: `cloudcasa-backups`; client alias in historical script: `minio-admin`.
  Revalidate the alias URL before any operation.
- From the agent, HTTPS `/minio/health/live` returned **200** with normal TLS
  validation. The job successfully performed S3 writes and downloads.
- Backup annotation was `private-objectstore: true`.
- The user confirms NAS is not Internet-accessible. CloudCasa supports isolated
  storage with an active cluster as proxy. Verify the portal's configured proxy,
  but lack of public reachability does not explain the observed decrypt errors.

NAS Ansible inventory `nas/ansible/inventory/nas-local.yml` uses localhost/local
connection because it runs on the NAS. Provisioning identifies user `sup` and
ECDSA source `/mnt/MargokPool/home/sup/.ssh/id_ecdsa`; the Kubernetes host also
has `/root/.ssh/id_ecdsa`. Do not print or commit private keys.

The investigating session on proxmox3 intermittently allowed Kubernetes reads,
but SSH attempts hit DNS failures or `socket: Operation not permitted` before
authentication. These are session access failures, not proof the NAS is down.
The user is moving the task to NAS Codex to continue locally.

## Next checks on NAS

1. Read applicable AGENTS.md files. Locate the running MinIO service/container,
   its persistent dataset, and an existing authenticated client configuration.
   Do not expose keys in chat, command output or Git. Record metadata/evidence
   with timestamps and redact before saving to this repository.
2. Verify alias endpoint, then inspect bucket lifecycle and versioning:

   ```sh
   mc ilm rule ls minio-admin/cloudcasa-backups
   mc version info minio-admin/cloudcasa-backups
   ```

   Confirm this `mc` is the MinIO client (the Kubernetes host's `/usr/bin/mc`
   was not verified as such). Capture exact active rule IDs, enabled state,
   prefixes/tags, expiration and noncurrent-version handling. Do not add a rule.
3. If blanket expiration is active over repository data, save its exact
   configuration and stop the inappropriate expiration using the narrowest
   reversible supported change. Preserve unrelated rules. Verify the live
   result and record what changed. Let CloudCasa manage backup retention;
   do not run age-based `mc rm` against deduplicated repository objects.
4. Inspect existing MinIO object versions/delete markers and NAS/ZFS snapshots
   for the MinIO dataset. Record snapshot dates, but do not roll back a live
   dataset or delete versions. Determine whether matching older format/index
   objects can be recovered without overwriting newer valid backups.
5. Identify full S3 keys/prefixes for `kopia.repository` and the failing indexes
   from uploaded job logs/object listings. The object backup's known prefix is
   `6aac272d48f4438b6dd5b631/backups/6681996b5603f7fbb8eb891a/6938435f0c7d143c28eb3a0f/6b10c7d3a4acbcbd5a6fde97`;
   **do not assume that is the PVC Kopia repository prefix**.
   Compare failed Sonarr/mailserver repositories with successful Piwigo/Jenkins:
   creation/last-modified times, object sizes, format identity, versions and
   deletion/recreation history. Check zero-length objects and MinIO disk/heal
   errors using read-only inspection first.
6. Establish CloudCasa encryption/repository identity continuity across cluster
   registration, reinstallations and previous bucket cleanup. The agent cleaned
   up this job's temporary S3 credentials after completion; no persistent
   `backuprepositories.cloudcasa.io` resources existed in `cloudcasa-io` when
   checked. Do not regenerate keys or initialize a repository over old blobs.
   CloudCasa support may be required to inspect managed encryption material.
7. Retrieve Whisparr's uploaded mover log and final per-PVC results. Account for
   all selected claims and distinguish success, failures and intentional skips.
8. Choose a repair only after preserving evidence. Prefer recovering matching
   objects/metadata from retained versions/snapshots if available and validated.
   If recovery is unavailable, consider a new isolated backup destination while
   retaining the old repository for recovery investigation; document that this
   restores future protection rather than repairing historical backups.
9. Verify with a controlled backup and representative isolated restore. Any PVC
   migration/restore must follow the cluster-wide maintenance procedure below;
   do not start a restore casually to test credentials. Confirm final portal
   state and per-PVC contents, not just Kubernetes-object Backup Completed.

## Safety and authorization boundaries

The user requested fixing CloudCasa. Diagnosis and reversible targeted fixes
are authorized. Do not delete/recreate buckets, index blobs, repository format
files, namespaces or encryption keys as a speculative repair. Preserve old
backups and document any proposed irreversible recovery action before approval.

Do not manually activate/delete disabled Filebot or retained Piwigo recovery
claims merely to clear errors. CloudCasa automatically attempted Filebot claims
in this run; that is an observed job action, not authorization for manual reuse.
Review job scope and exclude intentionally retained/stopped storage as appropriate
before another backup rather than silently attaching it again.

For PVC migrations/restores, follow
[the maintenance procedure](../longhorn/README-5-pvc-migration-maintenance.md):
save replica/schedule states, stop application workloads cluster-wide, prevent
reconciliation restarts, verify shutdown, retain required infrastructure and
restore counts gradually after validation. Preserve existing rebuild limits.
This is a required I/O-pressure mitigation, not a proven hardware repair.

## References

- [CloudCasa private storage/proxy configuration](https://docs.cloudcasa.io/help/mystorage.html).
- [Kopia consistency and recovery guidance](https://kopia.io/docs/advanced/consistency/).
- [Kopia read-only S3 repository connection options](https://kopia.io/docs/reference/command-line/common/repository-connect-s3/).
- [Previous successful CloudCasa run and live-PVC configuration](../fleet/infrastructure/cloudcasa/README.md).

Upstream reports of similar errors are not evidence of this instance's cause.
Do not apply destructive workarounds copied from issue comments.
