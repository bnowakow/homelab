# Persistent monitoring on both k3s hosts

Installed 30 November 2026 after discovering no active latency collectors on
proxmox2-old or proxmox3. Older documentation used transient systemd-run units,
which did not survive reboot. A retention timer alone is not a running collector.

| Host | Peer sampled | Service |
| --- | --- | --- |
| proxmox2-old | 10.0.0.50 | k3s-etcd-latency-monitor.service |
| proxmox3 | 10.0.0.72 | k3s-etcd-latency-monitor.service |

Both services are enabled at boot and Restart=always. Unit source is saved in
[k3s-etcd-latency-monitor.service](k3s-etcd-latency-monitor.service).
The installed executable is /usr/local/sbin/monitor-k3s-etcd-latency, copied from
rancher/k3s-embedded-etcd-monitor/monitor-k3s-etcd-latency.sh. Peer configuration
is /etc/default/k3s-etcd-latency-monitor. Both use pool rpool.

While idle, filtered etcd metrics are recorded every 15 seconds with a 40-minute
rolling history. On serious k3s/etcd journal signals, the collector records
journals, process state, CPU/memory/I/O pressure, vmstat, ZFS/ARC/I/O metrics,
NIC/TCP counters and peer ping. Capture cooldown is 300 seconds. Network ping
is event-triggered, not continuous; etcd peer RTT metrics supply the rolling
peer-latency history. This collects local evidence; it does not send alerts or
claim to resolve the underlying intermittent fault. No collector was installed
on the third, etcd-only member proxmox5 during this task.

Logs: /var/log/k3s-etcd-monitor, restricted by service UMask=0077. Hourly enabled
k3s-etcd-monitor-retention.timer applies the existing compression/10 GB archive
budget through /usr/local/sbin/prune-k3s-etcd-monitor-logs and logrotate config.
Existing evidence was not intentionally purged except through that retention
policy. Current samples and service state were verified on both hosts.

Inspect on each host:

```bash
systemctl status k3s-etcd-latency-monitor
systemctl is-enabled k3s-etcd-latency-monitor
journalctl -u k3s-etcd-latency-monitor --since '1 hour ago'
ls -lt /var/log/k3s-etcd-monitor/etcd-metrics-history | head
systemctl status k3s-etcd-monitor-retention.timer
```

To stop collection, stop the service. To undo installation, disable its service
and timer before removing their files. Preserve incident evidence as needed.

## Investigation handoff — 30 November 2026, ~20:14 CET

Live checks at ~19:55 CET confirmed both collectors active and boot-enabled.
proxmox3's collector started at 19:01:44 with NRestarts=0; proxmox2-old's
started at 19:01:38. Latest observed metric samples were 19:55:05 and 19:55:08
respectively. Both hourly retention timers were active. These are point-in-time
checks, not a guarantee of continued collection.

During the subsequent investigation, a directory named
`/var/log/k3s-etcd-monitor/20261130T201001+0100` was listed on proxmox3.
Its contents and triggering event have **not** been inspected; the directory
alone does not establish a new outage or its cause. The collector was installed
after the 17:51:58 k3s exit, so it cannot supply contemporaneous rolling metrics
for that earlier event. Historical journals may still provide evidence.

The session subsequently could no longer open SSH sockets (`Operation not
permitted`) and could not read the root-only local capture (`Permission denied`).
No corrective configuration changes were made. Root cause and incident closure
remain open.

Next investigation with authorized host/network access:

1. Inspect and preserve the 20:10:01 capture and its trigger before normal
   retention rotates evidence; correlate timestamps across both hosts.
2. Read both hosts' k3s and kernel journals around 17:51:58 and the capture's
   actual event window. Determine whether storage/CPU stalls, network failures,
   or another condition preceded the etcd and lease timeouts.
3. Compare captured I/O pressure, ZFS latency, etcd WAL/backend latency and peer
   RTT with NIC/TCP counters and peer ping. Separate observed symptoms from
   demonstrated causes before choosing and validating a fix.
