# proxmox2-old memory pressure — investigation handoff

Status: unresolved; read-only assessment on 13 December 2026, approximately
20:16–20:18 CET (19:16–19:18 UTC). The owner will investigate with Codex on
proxmox2-old. No services, workloads, configuration or storage were changed.

## Findings

Kubernetes is available, but the cluster is not fully healthy. Both nodes were
Ready, without taints or reported MemoryPressure/DiskPressure/PIDPressure.
The API `/readyz?verbose` passed, including etcd and etcd-readiness. These
point-in-time successes do not rule out the observed host resource exhaustion.

**Use current node addresses below.** They differ from the historical mapping
in the November monitoring notes. Hostnames were confirmed through SSH.

| Node | Current internal IP | k3s version | Service active since (CET) | systemd NRestarts |
| --- | --- | --- | --- | --- |
| proxmox2-old | 10.0.0.72 | v1.36.4+k3s1 | 2026-12-11 03:18:34 | 4 |
| proxmox3 | 10.0.0.50 | v1.36.7+k3s1 | 2026-12-10 17:42:46 | 2 |

The restart counters are cumulative service counters, not evidence of four/two
restarts during this incident. Node Ready transitions were dated December 10.
The mixed patch versions were observed; their cause was not investigated.

### Host memory and OOM events

At 20:18:09 CET, proxmox2-old reported 30 GiB total memory, 29 GiB used,
256 MiB free, **305 MiB available**, and no swap. Its memory PSI was:

| PSI | avg10 | avg60 | avg300 |
| --- | --- | --- | --- |
| memory some | 16.61 | 12.67 | 5.37 |
| memory full | 10.72 | 7.73 | 3.20 |
| I/O some | 22.40 | 21.06 | 11.86 |
| I/O full | 2.50 | 2.00 | 1.96 |

Kernel journal confirmed **global OOM**, with `constraint=CONSTRAINT_NONE`,
including these victims (CET):

- 20:16:03: Jenkins `org.jenkinsci.p` process, PID 3961143, about 1.17 GiB
  anonymous RSS, and a `tini` process.
- 20:17:08: Sonarr PID 3805145, about 330 MiB anonymous RSS, plus shared memory,
  and its `tini` process.
- 20:17:35: Java PID 3963857, about 786 MiB anonymous RSS, and associated
  processes. The log identified `k3s-server` as invoking the OOM killer;
  **this does not mean k3s was the victim or the root cause**.

Multiple app probes timed out around the same interval: Jenkins, Sonarr,
Piwigo, Bazarr, Jellyseerr, Cleanuparr, Profilarr, youtubedl-material,
Homer test, Traefik and Longhorn manager. Jenkins had eight recorded container
restarts at the initial snapshot and subsequently entered restart backoff.
Sonarr was unready after its restart.

A later `ps -eo comm,rss --sort=-rss` snapshot on proxmox2-old showed two KVM
processes at 8,043,456 and 3,987,168 KiB RSS, k3s-server at 1,850,148 KiB, and
several Java processes (largest 1,742,576 and 1,551,676 KiB). Process RSS is not
an additive accounting of all physical memory; VM identities and Java owners
remain to be established. ZFS ARC `size` was 1,017,827,872 bytes, with `c_max`
3,252,682,752 bytes. These observations do not establish which workload caused
the exhaustion; do not assume the OOM victims were the largest consumers.

At 20:18:12 CET, proxmox3 had 31 GiB total, 16 GiB used, approximately 14 GiB
available, no swap and zero memory PSI averages. `kubectl top nodes` shortly
afterward reported proxmox2-old at 88% CPU / 89% memory and proxmox3 at 37% /
42%. Metrics-server accounting differs from host `free` and can lag.

### Control plane and monitoring

Both hosts had active k3s and active `k3s-etcd-latency-monitor.service`.
Collector sample freshness and the third, etcd-only member were not checked.
Local etcd metrics on both hosts reported `has_leader=1`, `is_leader=0` and
`proposals_pending=0`. Leader-change counters were 3 on proxmox2-old and 4 on
proxmox3; these are cumulative counters, not changes measured in this window.

At 20:18:22–20:18:23, proxmox2-old logged repeated etcd `apply request took
too long` warnings, approximately 103–535 ms against a 100 ms expected duration,
covering reads and writes. No endpoint-wide etcd health/status or alarm-list
test was performed. Memory and I/O pressure were concurrent observations;
causality and any relationship to earlier instability remain unproven.

### Other outstanding issues

- Traefik pod `kube-system/traefik-59c7699b65-l7sfp` had been Pending for
  about 2 days 16 hours. Scheduler: both nodes lack free requested host ports.
  Two other Traefik pods were running (one per node, different ReplicaSets).
  Inspect rollout strategy, host ports and ownership before changing anything.
- Longhorn: 47 attached healthy volumes, one attached degraded volume:
  `pvc-885c02ea-0331-4c7e-9408-e07f7ac6ec70`, claim
  `apps-zabbix/zabbix-postgresql-data-longhorn-rwo`. Replica-level cause was
  not inspected. Five detached volumes had unknown robustness; preserve them
  according to the standing recovery instructions.
- Several Longhorn CSI/controller pods had historical restarts, last observed
  termination around 08:16 UTC that day. This is separate from the 19:16 UTC
  OOM window until evidence connects them.

## Investigation from proxmox2-old

First preserve evidence before restarting or changing resource limits. Run
read-only checks on the host with an account that can access its journals:

```bash
date -Is
hostname -f
free -h
cat /proc/pressure/memory /proc/pressure/io
ps -eo pid,ppid,comm,rss --sort=-rss | head -30
qm list
systemd-cgtop -b -n 1
journalctl -k --since '2026-12-13 20:10:00' --until '2026-12-13 20:25:00' --no-pager
journalctl -u k3s --since '2026-12-13 20:10:00' --until '2026-12-13 20:25:00' --no-pager
systemctl show k3s -p ActiveState -p ActiveEnterTimestamp -p NRestarts
systemctl status k3s-etcd-latency-monitor --no-pager
ls -lt /var/log/k3s-etcd-monitor/etcd-metrics-history | head
```

Journal times above assume the host's confirmed CET timezone. Inspect full
kernel OOM reports (task tables and memory statistics), map KVM PIDs to VMs,
map Java PIDs to pods/cgroups or host services, and compare actual usage with
VM allocations, pod requests/limits and host reservations. Review recent
Jenkins activity and other load changes without assuming a culprit.

For cluster follow-up, use the explicit kubeconfig:

```bash
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
kubectl get nodes -o wide
kubectl get --raw='/readyz?verbose'
kubectl top nodes
kubectl top pods -A --sort-by=memory
kubectl get events -A --field-selector type=Warning --sort-by=.lastTimestamp
kubectl get pods -A -o wide
kubectl describe deployment -n kube-system traefik
kubectl describe pod -n kube-system traefik-59c7699b65-l7sfp
kubectl describe volumes.longhorn.io -n longhorn-system pvc-885c02ea-0331-4c7e-9408-e07f7ac6ec70
```

Revalidate current state: names and conditions above are a snapshot. Check all
etcd members and collector evidence before concluding the control plane is
stable. Review Longhorn replica conditions and scheduling capacity without
changing rebuild concurrency or touching retained claims.

Do not restart k3s or migrate PVCs simply to clear symptoms. Any PVC migration
must follow [the cluster-wide shutdown and maintenance procedure](../longhorn/README-5-pvc-migration-maintenance.md).
Preserve the earlier [recovery findings](2026-11-30-nvme-recovery/FINAL-REVIEW.md)
and [monitoring context](2026-11-30-nvme-recovery/MONITORING.md); this assessment
does not establish that the earlier network/etcd instability was repaired.

## Access notes and next handoff

Assessment originated on proxmox3. In the agent environment, local sudo was
unavailable because of `no new privileges`, and the default SSH config had an
ownership error. Read-only host checks succeeded using
`ssh -F /dev/null -o BatchMode=yes root@10.0.0.72` (and `.50`), retaining normal
SSH host-key checking. These environment restrictions are not evidence of a
k3s failure.

Next investigator: append the cause, evidence paths, any authorized actions
and their exact timestamps, and post-action verification here. No commit or
push was made.

## Authorized VM-601 action and monitoring — 2026-12-13

At approximately 20:27 CET, the owner stopped VM 601 (`transmission`) on
proxmox2-old and began migrating it to another node. This was an authorized
host-VM action, not a PVC migration. No Kubernetes workloads, PVCs, Longhorn
settings, k3s services or configuration were changed by the investigator.

Read-only monitoring recorded:

- 20:27:40 CET: VM 601 still reported `running`; proxmox2-old had about 5.7
  GiB available memory. Short-term memory PSI was already improving
  (`some avg10=0`, `full avg10=0`), but recent OOM events included Fleet and
  Longhorn processes.
- 20:27:52–20:28:10 CET: VM 601 remained `running`; available memory was
  approximately 5.8 GiB and then 5.7 GiB. VM 601 was not present on
  proxmox3 during these checks.
- 20:28:29 CET: VM 601 reported `stopped` on proxmox2-old. Available memory
  increased to approximately 13.4 GiB; memory PSI remained at zero over the
  latest 10 seconds (`some=0`, `full=0`).
- 20:28:48 CET: VM 601 remained stopped; available memory was approximately
  13.4 GiB. VM 601 was still not visible on proxmox3 during the final poll, so
  destination placement and migration completion were not confirmed here.

The immediate host memory pressure improved substantially after VM 601 was
stopped. This is a strong mitigation signal, but not proof that VM 601 alone
caused the incident: the host had concurrent k3s, Longhorn, application and
Java/build memory demand, and had already recorded repeated global OOM kills.
After migration, verify the VM on its destination and separately recheck k3s,
etcd latency, Longhorn manager/engine health, node events and application
probes. Do not treat `Ready` alone as sufficient recovery evidence.
