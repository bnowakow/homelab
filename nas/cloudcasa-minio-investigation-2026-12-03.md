# CloudCasa MinIO repository investigation (NAS, 2026-12-03)

Follow-up to `rancher/incidents/2026-12-03-cloudcasa-copy-failures-nas-handoff.md`.
All bucket and snapshot inspections here were read-only. Times are Europe/Warsaw
unless marked UTC.

## Findings

- The MinIO data mount is `MargokPool/ix-apps/app_mounts/minio/export` at
  `/mnt/.ix-apps/app_mounts/minio/export`. The bucket occupies about 18 GiB.
- The bucket metadata at
  `.minio.sys/buckets/cloudcasa-backups/.metadata.bin/xl.meta` contains an
  **enabled, bucket-wide 32-day expiration rule** with ID
  `db382fmo7fdbgfvul1j0`, empty prefix, and update time
  `2026-10-07T17:28:30Z`. This is on-disk evidence; confirm the currently
  served configuration through the MinIO API before changing it. No bucket
  versioning XML was visible in the metadata; confirm versioning through the API.
- The export dataset has one visible ZFS snapshot:
  `MargokPool/ix-apps/app_mounts/minio/export@ix-apps-backup-system-update--2026-11-05_20:54:13`.
  It contains older repository format objects. Do not delete this snapshot.
- In 28 of 31 visible `kopia.*` repositories, the current `kopia.repository`
  JSON has a different `uniqueID` from that snapshot. Its
  `encryptedBlockFormat` also differs in a checked Sonarr example. Jenkins and
  Whisparr retain the same repository ID; Piwigo was absent in the snapshot.
- For 23 of those 28 changed repositories, the older format object was created
  on October 7 and the current format object was written on November 9 near
  01:07, just after the 32-day expiry threshold. Other examples follow the
  same pattern: Ubooquity and Uptime Kuma changed October 19 to November 20
  (32 days); Calibre and Openbooks changed October 23 to November 27 (35 days,
  at their next observed copy).
- The failed Sonarr index
  `xn2_099a1ce3ee06100336506d1bad6a33ea-s386d0dfecee45795146-c1`
  exists both now and in the November 5 snapshot with identical `xl.meta`
  bytes; it was written November 2. Sonarr's older repository format was
  written October 7 at 17:06, and its current format was written November 9
  at 01:07. Its repository ID and encrypted format changed. The index is older
  than the current format. A 32-day expiration would make the old format
  eligible around November 8, before the next observed format write.

**Assessment:** The bucket-wide 32-day rule likely expired old Kopia format
objects. CloudCasa then created new repository formats while older encrypted
indexes remained, explaining the widespread authentication failures. The
timing, unchanged index, changed repository IDs, and success of repositories
without that change are strong evidence. Kopia derives encryption keys using
the format's `uniqueID`; see [Kopia encryption documentation](https://kopia.io/docs/advanced/encryption/).
The exact MinIO delete events and CloudCasa reinitialization actions still
need API/job-log confirmation. The Whisparr upload error is separate.

## Changes and access limits

`minio-s3-delete-manualy-files-older-than.sh` now has no active bucket-changing
commands; its historical commands remain commented for evidence. **The live
MinIO lifecycle rule has not been changed.** On this NAS `/usr/bin/mc` is GNU
Midnight Commander, not the MinIO client. The sandbox blocks Docker socket,
local network, and `/dev/zfs` access, so MinIO API checks, rule disabling and
snapshot hold could not be performed here. Do not edit MinIO's `xl.meta` files
directly.

### Sudo Codex handoff (03:54 CET)

The user explicitly authorized using the TrueNAS API or `docker exec` to
disable the offending rule. Both were retried, including with a terminal:

- `docker ps` could not connect to `/var/run/docker.sock`: `connect: operation
  not permitted`.
- `midclt call app.query` could not connect to its Unix socket:
  `PermissionError: [Errno 1] Operation not permitted`.
- Local MinIO HTTPS access was blocked by the same sandbox's network policy.
- A read-only check of the on-disk bucket metadata after these attempts still
  showed rule `db382fmo7fdbgfvul1j0` **Enabled**, empty prefix, 32 days.

The user will restart Codex with sudo. The next session should start with
`docker ps` or `midclt`, identify the running MinIO app, and verify the live
rule through MinIO's `mc` before changing anything. The TrueNAS MinIO app
template uses `mc` for its container health check and exposes
`MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD`, and `MC_HOST_health` inside that
container. Do not print these values or include them in logs. Discover the
container by Compose project/service labels rather than assuming a name:

```sh
docker ps --filter label=com.docker.compose.project=ix-minio \
  --filter label=com.docker.compose.service=minio --format '{{.ID}} {{.Names}}'
```

Use the container's MinIO client with a temporary alias pointing to
`MC_HOST_health`, list the live lifecycle rules and versioning, then disable
only ID `db382fmo7fdbgfvul1j0` if it is still enabled and has the verified
empty-prefix 32-day expiration. Verify the rule is disabled afterwards and
record the result here. Do not run `minio-s3-delete-manualy-files-older-than.sh`
as a remediation; it is now historical notes only.

## Immediate NAS actions using an authenticated MinIO client

1. In the MinIO app shell or another environment with the **MinIO** `mc`
   client, verify that `minio-admin` resolves to the intended NAS endpoint.
   Do not print access/secret keys. Inspect the live rules and versioning:

   ```sh
   mc ilm rule ls minio-admin/cloudcasa-backups
   mc version info minio-admin/cloudcasa-backups
   ```

2. If the live rule matches ID `db382fmo7fdbgfvul1j0`, enabled, empty prefix,
   32-day expiration, disable **that rule only**, then list rules again:

   ```sh
   mc ilm rule edit --id db382fmo7fdbgfvul1j0 --disable minio-admin/cloudcasa-backups
   mc ilm rule ls minio-admin/cloudcasa-backups
   ```

   MinIO [documents `--disable`](https://docs.min.io/aistor/reference/cli/mc-ilm-rule/mc-ilm-rule-edit/)
   as retaining the rule while stopping expiration. Do not delete or recreate
   the bucket or run age-based `mc rm` on repository objects.

3. Preserve the November 5 snapshot while recovery is investigated. On the
   NAS with suitable ZFS privileges:

   ```sh
   zfs hold cloudcasa-investigation-20261203 'MargokPool/ix-apps/app_mounts/minio/export@ix-apps-backup-system-update--2026-11-05_20:54:13'
   ```

4. Have CloudCasa support review the previous repository identities and
   managed encryption material. Test any old format/index combination in an
   isolated copy of the bucket. Never overwrite the live format object as a
   trial repair. The snapshot may preserve old format metadata but may not
   contain all objects needed for a complete restore.

Disabling the rule prevents further age-based damage; it does not repair
existing mixed repositories or prove a successful backup. Verify with a
controlled backup and representative isolated restore after a recovery plan.
