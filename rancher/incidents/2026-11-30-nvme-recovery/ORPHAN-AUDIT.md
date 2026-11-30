# Read-only orphan replica audit

Checked 30 November 2026 at approximately 17:45 CET. No data or cluster settings
changed. Detailed per-directory results: [orphan-audit.json](orphan-audit.json).

- 43 orphan records map to 43 existing replica directories on proxmox2-old.
- Total allocated file space: **58.65 GiB** (du allocated bytes; actual filesystem
  and ZFS space reclaimed can differ, particularly with snapshots).
- All 43 report DataCleanable=True; none has a live Replica object referencing
  its directory on this node. No open file or working-directory references were
  found in the host process scan, including container paths prefixed /host.
- No other replica directories were unaccounted for by live replicas or orphans.
- 42 associated volumes are attached/healthy, with two running replicas and two
  RW engine replica entries. These orphan directories are cleanup candidates,
  subject to fresh checks and verifying no required historical/rollback data.
- One orphan belongs to apps-uptime-kuma/uptime-kuma-config-longhorn-rwo. That
  volume is healthy but intentionally configured for one replica, currently
  running on proxmox3. Retain this orphan until backup/rollback requirements
  have been reviewed; healthy status here does not establish two-copy redundancy.
- This audit did not verify backup restorability or establish that historical
  contents have no rollback value. Do not treat orphan classification alone as
  authorization to delete data. No deletion was requested or performed.

Largest orphan directories:

| Claim | Allocated GiB | Directory |
| --- | ---: | --- |
| apps-docker-mailserver/docker-mailserver-mail-data-longhorn-rwo | 23.47 | `pvc-5c0231b0-5a7c-4014-871b-30700927ebe3-3c4269f1` |
| apps-mailpile/mailpile-path1-longhorn-rwo | 11.94 | `pvc-775212e9-ac49-4664-9dd0-a239dc72bf1c-d0e26a6f` |
| apps-zabbix/zabbix-postgresql-data-longhorn-rwo | 10.35 | `pvc-885c02ea-0331-4c7e-9408-e07f7ac6ec70-f5a866dd` |
| apps-whisparr/whisparr-config-longhorn-rwo | 3.59 | `pvc-b86eaeed-3cca-4bce-b4da-f08919e2b096-f42b3a2d` |
| apps-radarr/radarr-config-longhorn-rwo | 1.10 | `pvc-cc5816ae-faa7-4d82-a8e6-401a8ce2379f-7617f695` |

Before any cleanup, refresh orphan/Replica/engine inventory and process references,
verify retained healthy copies and backup/rollback requirements, and remove only
confirmed orphan data through the supported Longhorn orphan lifecycle. Verify
filesystem headroom and replica health afterward. Preserve the single-replica
Kuma orphan until its protection has been explicitly resolved.

## Subsequent cleanup

The 42 two-replica candidates were revalidated and removed at ~17:49 CET on
30 November. All directory removals confirmed; 73 GiB free, all 48 attached
volumes healthy. Kuma orphan retained. See README.md and the cleanup action log.
