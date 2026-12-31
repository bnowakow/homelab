# No DHCP on Kalarepa-Guest through AP Living Room (2026-12-31)

Devices could join Kalarepa-Guest but had no internet, because they never got an IP address. Restarting AP Living Room fixed it. No settings were changed.

**Status at 19:45 on 2026-12-31:** fixed. Why the AP got into this state is not known, so it may happen again. For the general procedure, see the [runbook](README.md#runbook-connected-to-wifi-but-no-internet).

All times are local.

## Symptoms

- A Dell Latitude 5500 had internet over Ethernet (Default network), but not on Kalarepa-Guest.
- On guest WiFi its address was always `169.254.87.253`, which Windows assigns to itself when DHCP does not answer.
- The signal was strong, about -48 dBm.
- A phone also had no internet on Kalarepa-Guest. This was tested by hand. Its attempt was not found in the UniFi log.
- The main Kalarepa WiFi kept working, including on the same AP.

## Timeline

| Time | Event |
|---|---|
| 03:31 | UniFi Network updates itself to 11.1.69 |
| 10:40 | An iPhone joins Kalarepa-Guest through AP Living Room and has the address `172.16.0.241` |
| 17:46 | The iPhone leaves after 7 hours and about 1 GB of downloads |
| 18:45 to 18:59 | The Dell repeatedly joins through AP Living Room and gets no address |
| 19:37 to 19:40 | More attempts by the Dell, same result |
| about 19:41 | AP Living Room is restarted |
| 19:42 | The Dell moves to AP Bedroom and starts passing traffic |
| 19:43 | AP Living Room answers ping again, after about 80 seconds |
| 19:44 | The Dell reconnects through AP Living Room and gets `172.16.0.82`. Internet works |

## Cause

AP Living Room most likely stopped passing DHCP requests from guest clients to the gateway. The evidence:

- Before the restart, every logged attempt by the Dell went through this AP, and none got an address.
- The gateway's *Allow DHCP* rule for guests stayed at 5 hits, with the last hit about 8 hours earlier, while the Dell was trying. Other counters on the page were going up.
- After the restart, that rule went to 7 hits and the Dell got an address through the same AP.

This was not confirmed with a packet capture. The Dell was not tested on AP Bedroom before the restart, and no support file was saved.

The AP is a U6 Lite with firmware 6.7.63. It had been running for more than 15 days.

## Ruled out

| Suspect | Why |
|---|---|
| The Dell | A phone failed too, and the Dell worked after the AP restart without changes to its settings |
| Overlapping subnets | Default is `10.0.0.0/10`, Guest is `172.16.0.0/24` |
| DHCP pool full | 1 of 249 addresses in use |
| WiFi name on the wrong network | Kalarepa-Guest is assigned to Guest (VLAN 2) |
| VLAN blocked on the AP's port | Arthas port 8 allows all tagged VLANs |
| Firewall or NAT | Guest DHCP and DNS are allowed, and NAT covers Guest |
| A settings change that day | None seen in the audit log |

The UniFi Network update at 03:31 is not a clear suspect: guest WiFi worked for hours after it.

## If it happens again

1. Before restarting, save a support file from the AP and test the device next to AP Bedroom. Both were missed this time.
2. Restart the AP as described in the [runbook](README.md#5-restart-the-ap).
3. Add the date, AP uptime and firmware version here, to show whether there is a pattern.

| Date | AP | Uptime | Firmware | Fixed by |
|---|---|---|---|---|
| 2026-12-31 | AP Living Room | 15 days 16 hours | 6.7.63 | Restart |

## Open items

- Test the phone on Kalarepa-Guest again.
- Unrelated to this incident: the UniFi log had about 8,300 *Threat Detected and Blocked* events in one month. The recent ones came from devices inside the network. They were not investigated.
