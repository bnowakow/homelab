# NAS Zabbix agent

The NAS runs `zabbix-agent2` with `/etc/zabbix/zabbix_agent2.conf`. The
repository copy is `~/code/homelab/zabbix/zabbix_agent2.conf`. Custom item keys
are defined in the repository's `*/zabbix/zabbix*.conf` files, including
`nas/zabbix/zabbix-nas.conf`. The agent loads installed copies from
`/etc/zabbix/zabbix_agent2.d/*.conf`.

## TrueNAS update check

`is-truenas-up-to-date.sh` compares `/etc/version` with the current stable
release on the same TrueNAS update train, using the official JSON update feed.
It returns `true` when they match, `false,<installed>,<latest>` when a newer
release is listed, or `error,<reason>` when the feed cannot be checked. The
error is returned as a supported text item so the existing `<>"true"` trigger
continues to alert. An empty latest version must not be treated as an update.

On 2026-11-30, the old download-page scraper returned `false,25.10.8,` even
though 25.10.8 was the latest release on the Goldeye train. The page scrape
yielded no version, producing a false alert.

## Home Assistant certificate check

The Zabbix item `bnowakow.nas.ha.is-home-assistant-cert-valid` checks the
certificates served by both Home Assistant HTTPS hostnames. The local hostname
uses a direct connection. The Tailscale hostname uses a SOCKS5 proxy because
the TrueNAS Tailscale app runs in userspace mode.

In the TrueNAS Tailscale app's container environment, set
`TS_SOCKS5_SERVER=127.0.0.1:1055` and redeploy the app. The container
`ix-tailscale-tailscale-1` uses host networking, so this loopback listener
is reachable by the NAS Zabbix agent. Keep it bound to loopback.

Verify the listener and HTTPS connection from the NAS:

```bash
ss -ltn 'sport = :1055'
host=home-assistant.tailscale.bnowakowski.pl
curl -v --max-time 8 --noproxy '' --proxy socks5://127.0.0.1:1055 \
  "https://$host/" -o /dev/null
```

## Repair configuration drift

On 2026-11-05, the Zabbix server pod's request to NAS `10.0.0.20:10050` failed
with `Connection reset by peer`. The installed agent config was the 2025 stock
file with `Server=127.0.0.1`, so it rejected the server pod. After the server
allowlist was restored, the item
`bnowakow.nas.truenas.is-truenas-up-to-date` reported `Unknown metric` because
there were no top-level UserParameter files in
`/etc/zabbix/zabbix_agent2.d/`.

On the NAS, install both the agent config and the UserParameter files using the
existing update script. Run the command as one line:

```bash
sudo bash ~/code/homelab/zabbix/update-zabbix-metadata.sh
```

This copies the repository's agent config and `zabbix*.conf` files into
`/etc/zabbix`, then restarts `zabbix-agent2`. Validate the installed config and
the service:

```bash
sudo zabbix_agent2 -T
systemctl is-active zabbix-agent2
grep '^Server=' /etc/zabbix/zabbix_agent2.conf
ls /etc/zabbix/zabbix_agent2.d/zabbix-nas.conf
```

From proxmox3, test the same path used by the Zabbix server pod:

```bash
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl -n apps-zabbix exec deploy/zabbix-zabbix-server -c zabbix-server -- zabbix_get -s 10.0.0.20 -p 10050 -k agent.ping
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl -n apps-zabbix exec deploy/zabbix-zabbix-server -c zabbix-server -- zabbix_get -s 10.0.0.20 -p 10050 -k bnowakow.nas.truenas.is-truenas-up-to-date
```

On 2026-11-05, these returned `1` and `true`, respectively. The NAS
`ansible/zabbix-agent2_playbook.yml` also installs the config and metadata files
for managed redeployments.
