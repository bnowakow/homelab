# UniFi network

Reference and troubleshooting notes for the home network, which runs on a UniFi Dream Machine SE.

This repository is public. Do not add WiFi passwords, MAC addresses, public IP addresses or the names of personal devices.

## Incidents

- [2026-12-31: no DHCP on Kalarepa-Guest through AP Living Room](guest-wifi-dhcp-incident-2026-12-31.md)

## Opening the console

Use <https://router.localdomain.bnowakowski.pl>. The certificate is only valid for that name, so `https://10.1.1.1` gives a certificate warning (`ERR_CERT_COMMON_NAME_INVALID`).

Pages in UniFi Network 11.1.69, relative to `/network/default`:

| Page | Path |
|---|---|
| Devices (APs, switches, gateway) | `/devices` |
| Clients | `/clients` |
| Connection history of one client | `/clients/observability` |
| Ports | `/ports` |
| System log | `/syslog/main` |
| Networks | `/settings/networks` |
| WiFi | `/settings/wifi` |
| Firewall rules with hit counters | `/settings/policy-table?preset=firewall` |

## Layout

As seen on 2026-12-31.

| Device | Model | Uplink |
|---|---|---|
| Arthas (gateway, `10.1.1.1`) | UDM SE | Internet, with mobile failover |
| Switch Bedroom | USW Flex Mini | Arthas port 5 |
| AP Bedroom | U6 Lite | Arthas port 6 (PoE) |
| Switch Living Room | USW Flex Mini | Arthas port 7 |
| AP Living Room | U6 Lite | Arthas port 8 (PoE) |
| USW Pro Max 16 | USW Pro Max 16 | Arthas port 11 (SFP+) |

| Network | VLAN | Subnet | WiFi names |
|---|---|---|---|
| Default | 1 | `10.0.0.0/10` | Kalarepa, Kalarepa-24, UniFi Identity |
| Guest | 2 | `172.16.0.0/24` | Kalarepa-Guest |

The Default network is a `/10`, so it covers `10.0.0.0` to `10.63.255.255`. Keep new networks out of that range.

### Guest settings that are known to work

Compare with these before changing anything:

- **Network:** Hotspot zone, *Allow Internet Access* on, automatic NAT on, DHCP server on with range `172.16.0.6` to `172.16.0.254`, automatic default gateway, DNS `1.1.1.1` and `8.8.8.8`, lease time 86400 s.
- **WiFi:** network *Guest (2)*, all APs, 2.4 and 5 GHz, WPA2, application *Hotspot*, type *Captive Portal* with the landing page disabled, client device isolation on.
- **AP port (checked on Arthas port 8):** native VLAN *Default (1)*, tagged VLANs *Allow All*.
- **Firewall:** the built-in rules *Allow DHCP* and *Allow Public DNS* exist for the Hotspot zone.

## Runbook: connected to WiFi, but no internet

### 1. Look at the client's IP address

Find the device under Clients. A laptop has separate entries for Ethernet and WiFi, so check the WiFi one.

| Address | Meaning | Next step |
|---|---|---|
| `169.254.x.x` | The device got no answer from DHCP | Step 2 |
| `172.16.0.x` on Kalarepa-Guest | DHCP works | Check DNS, firewall, NAT and the internet connection |
| `10.x.x.x` on Kalarepa-Guest | Wrong network | Check which network the WiFi name is assigned to |

### 2. Device or network?

Try a second device on the same WiFi, close to the same AP. Turn off mobile data on a phone, or it can hide the failure.

- **Second device works:** look at the first device. On Windows, run `ipconfig /all` and check that DHCP is enabled, then look for VPN or security software and driver problems.
- **Both fail:** continue with step 3.

### 3. Which AP?

Open the client's connection history. It shows the AP, signal, address and time of every connection. Then try the device next to the other AP:

- **Fails on one AP only:** that AP or its port is the problem.
- **Fails on both:** suspect the gateway's DHCP server or the network settings.

### 4. Do DHCP requests reach the gateway?

In the firewall rules, find *Allow DHCP* with source zone *Hotspot*. Note *Hits* and *Last Hit*, reconnect the device, wait a few minutes and reload.

- **Hits do not go up:** requests are probably lost before the gateway. Check the AP and the VLAN settings of its port.
- **Hits go up, but the device still has no address:** look at the gateway's DHCP server.

The counters lag by a few minutes. Check that other rules, such as *Allow Return Traffic*, are going up before drawing a conclusion.

### 5. Restart the AP

If the settings match the list above and one AP is the suspect:

1. If the problem has happened before, first use **Devices → the AP → Settings → Manage → Generate Support File**. A restart may remove the evidence.
2. Choose **Restart** in the same place. Clients move to the other AP or drop off for a few minutes, so avoid this during a monitored 3D print.
3. Wait. *Device Unreachable* and then *This AP is not broadcasting client-facing WiFi* are normal while it starts. Do not use *Set Replacement Device* or *Assign WiFi Network*.
4. Turn WiFi off and on on the affected device, then check its address again.

If restarts keep being needed, check for newer AP firmware or use **Revert** next to the AP's firmware version.
