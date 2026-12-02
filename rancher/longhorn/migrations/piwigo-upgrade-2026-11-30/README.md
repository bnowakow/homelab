# Piwigo upgrade plan and preflight — 30 November 2026

Status: offline render tests completed; runtime migration/restore testing blocked
by session network/socket and Docker permissions. Production was not changed.
Do not treat render success as database compatibility or upgrade approval.

## Scope and decision

Current Fleet source pins chart 22.3.2 and database claim
`piwigo-original-copy-longhorn-crypto`. Both cached charts 22.3.2 and 23.0.1
specify Piwigo **16.5.0**, with different image digests. A chart upgrade is
therefore not evidence of a newer Piwigo application version. Verify the live
application version before deciding whether an application update is needed.
23.0.1 is the newest locally cached candidate, not a verified registry latest.

Prefer retaining the recovered database stack if only updating Piwigo itself.
If chart 23.0.1 is required, treat it as a database migration, not a routine
Helm version bump. Never mount MariaDB 13.1.1 physical data in 11.8.6.

## Execution plan

1. With authorized host access, inventory live images/digests, SQL server and
   Piwigo versions, plugins/themes, claim mounts/encryption, replica health,
   Fleet state and current application data. Historical counts (44 images,
   2 categories, 2 users) are reference values, not a fresh baseline. Check
   target image availability and PHP/plugin compatibility. Review chart 23.0.1's
   maximum-Kubernetes annotation (1.35.0) against the documented 1.36 cluster;
   Helm rendering alone does not establish support. Resolve this before cutover.
2. Save fresh private workload/UID/replica/schedule/reconciliation states.
   Follow [cluster maintenance](../../README-5-pvc-migration-maintenance.md):
   hold reconciliation/autoscaling/jobs, stop applications cluster-wide, verify
   actual shutdown and low I/O pressure; retain essential infrastructure.
   Historical NVMe exclusion/taint instructions are superseded by the completed
   30 November disk recovery; use current health gates and placement checks.
3. Make consistent encrypted backups of database, config and gallery. Restore
   into new encrypted test claims; never reuse retained Filebot/Piwigo claims.
   Record checksums and verify restore completeness. Keep SQL dumps, credentials
   and photos off unencrypted host filesystems and out of Git/logs.
4. Run original pinned MariaDB against a disposable physical clone only when
   needed for logical export. Export application schema/data with the matching
   client; import into a fresh candidate database. Do not copy mysql system
   tables into the older server. Check SQL definitions/collations, grants and
   every import error; logical downgrade compatibility must be demonstrated.
5. Test in an isolated namespace with no public ingress and only test claims.
   Use the new dependency key, remove the old hostname-rewriting init script,
   and update the cloned database.inc.php to the target Service. Set test
   credentials privately and verify POSTSETUP before startup to prevent the
   chart's first-install hook from initializing an unintended gallery.
   Prevent outbound mail, external jobs and unintended backup selection.
6. Require matching table/row inventories and canonical content comparisons,
   gallery/config file hashes, successful authenticated browsing and originals/
   thumbnails, metadata/GPS/tags, uploads/deletes of disposable test photos,
   admin/plugin/theme checks, anonymous-access denial, encryption and ready
   endpoints. Restart the test workloads and repeat persistence/login checks.
   Restore the backup independently to prove rollback. A failed gate stops cutover.
7. Keep cluster applications stopped through bulk copy/restore/verification.
   Select conservative transfer limits from current host pressure; record every
   requested and confirmed cap, time, reason, pressure and outcome in private
   cap/action logs. Confirm live-worker enforcement; pause if pressure rises.
8. After successful rehearsal, prepare reviewed Fleet changes selecting fresh
   production target claims and matching hostname/credentials. Apply cutover
   through Fleet with old sources held. Validate data and application behavior
   again before gradually restoring saved database/frontend replicas, schedules
   and reconciliation; preserve workloads already at zero.
9. Before target writes, rollback can restore the held original source and
   matching config/chart. After target writes, stop writers and reconcile those
   writes before rollback; never blindly activate the stale source. Keep all
   retained claims/backups until a separate reviewed cleanup decision.

## Tests and results

Run `python3 preflight.py` from this directory (or by absolute path). It uses
cached charts and writes temporary renders outside the repository. No Kubernetes,
Docker, SQL, production credentials or network access is used.

- Baseline 22.3.2: selects the recovered database claim and original MariaDB
  image digest, plus encrypted config/gallery claims.
- Unmodified values with 23.0.1: **rejected**. Render selects
  `piwigo-mariadb-data` instead of the recovered claim and database Service
  `piwigo-mariadb-main`, reproducing the earlier failure mechanism.
- Corrected isolated 23.0.1 candidate: selects only three named test claims,
  creates no PVC/Ingress resources, and removes the obsolete hostname rewrite.
  It still uses MariaDB 11.8.6: SQL migration remains untested.
- Full schema validation: **blocked** because schemas reference remote URLs
  inaccessible in this session. Offline renders explicitly skip schema validation.
- Runtime SQL restore, gallery behavior and rollback: **not run**. SSH socket
  creation is denied and Docker socket access is denied. No cluster shutdown,
  data copy, cap change, deployment or production mutation occurred.

Pinned cached chart SHA-256:

| Chart | SHA-256 |
| --- | --- |
| 22.3.2 | 7fc8a704dd82e71effa3f235b9e0cc8cd6ade80fdfa86c29e852656a4a772547 |
| 23.0.1 | f0ba187749910cd2abe3f21b4c8f455de427af76a5f10d8bf1c88c5b6cdc9112 |

References: [recovery findings](../piwigo-2026-11-27/README.md),
[Piwigo upgrade guidance](https://doc.piwigo.org/self-hosting-piwigo/update-guides/manual-update/),
[MariaDB downgrade limits](https://mariadb.com/docs/server/server-management/install-and-upgrade-mariadb/downgrading-between-major-versions-of-mariadb).
