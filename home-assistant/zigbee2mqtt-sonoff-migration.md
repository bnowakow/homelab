# Zigbee2MQTT migration to the Sonoff Dongle-M (2026-12-30)

The Zigbee network from the `/config/zigbee2mqtt-2` app was moved to a new Zigbee2MQTT app that uses a network-attached Sonoff Dongle-M. The old USB stick had stopped responding (`SRSP - SYS - ping after 6000ms`). The network was cloned from its last backup, so most devices do not need pairing again.

**Status at 19:09 on 2026-12-30:** the new app is running. Of 56 devices, 30 are online, 25 are offline and 1 has to be paired again. See [Open items](#open-items).

This file contains no keys or passwords. The backup files listed below do contain the Zigbee network key.

## What changed for other projects

| | Before | Now |
|---|---|---|
| App slug | `486e6e9b_zigbee2mqtt` | `831d9a8e_zigbee2mqtt` |
| Data folder | `/config/zigbee2mqtt-2` | `/config/zigbee2mqtt-sonoff` |
| Coordinator | USB stick, `/dev/ttyUSB0`, `zstack` | Sonoff Dongle-M, `tcp://10.0.0.235:6638`, `ember` |
| MQTT base topic | `zigbee2mqtt-2` | `zigbee2mqtt-2` (**unchanged**) |
| Coordinator address | `0x00124b0025793439` | `0x00124b0025793439` (cloned) |
| PAN ID / channel | `0x1a61` (6753) / 20 | same |

- MQTT topics, friendly names and device addresses are the same. The base topic was kept because Home Assistant entity IDs and the thermostat automations depend on it. The data folder name and the base topic therefore differ on purpose.
- Anything that starts, stops or monitors the app by slug, or reads its files, must use the new slug and folder.
- Do not start the old app. It would use the same MQTT topics as the new one.
- `home-assistant-watchdog` (on `proxmox2-old`) was stopped during the migration. Repeated errors ended in the same minute: every 5 seconds something published to the device `Coordinator`, which Zigbee2MQTT rejects (`Cannot publish to unsupported device 'Coordinator'`), and to the corridor switch while it was unpaired. The watchdog is the likely source, but its code was not checked. Check this before starting it again.

## The three Zigbee2MQTT apps

Home Assistant allows one copy of an app per repository entry, so the official repository is added three times with different URLs. Removing an entry breaks its app.

| Slug | Repository URL | Data folder | State |
|---|---|---|---|
| `45df7312_zigbee2mqtt` | `https://github.com/zigbee2mqtt/hassio-zigbee2mqtt` | `/config/zigbee2mqtt` | Failing: cannot reach `192.168.0.190:6638`. Not part of this migration, not changed |
| `486e6e9b_zigbee2mqtt` | same, ending in `.git` | `/config/zigbee2mqtt-2` | Retired. Start on boot and watchdog are off |
| `831d9a8e_zigbee2mqtt` | same, ending in `#master` | `/config/zigbee2mqtt-sonoff` | In use |

App options for the new app:

```yaml
data_path: /config/zigbee2mqtt-sonoff
mqtt:
  base_topic: zigbee2mqtt-2
serial:
  port: tcp://10.0.0.235:6638
  baudrate: 115200
  adapter: ember
  rtscts: false
```

## How it was done

Versions: Zigbee2MQTT 2.14.4-1, Dongle-M firmware EmberZNet 9.1.0 (EZSP 19), zigpy-cli 2.0.0, bellows 1.3.1.

1. Installed the third app and left it stopped.
2. Turned off start on boot and watchdog for the old app, and copied its folder to `/config/zigbee2mqtt-2-backup-20261230`.
3. Created the new folder with `configuration.yaml`, `database.db` and `state.json` from the old one, and changed `serial.port` and `serial.adapter`. `coordinator_backup.json` was left out on purpose: the `ember` driver refuses a `zstack` backup.
4. **Unplugged the old stick.** Both sticks now have the same identity and must never be powered together.
5. Checked that the new stick was blank and that its address can be rewritten (it can, repeatedly).
6. Restored the old backup to the new stick from a computer on the network, with no app connected to it:

   ```bash
   zigpy radio --baudrate 115200 ezsp socket://10.0.0.235:6638 \
     restore -c 100000 coordinator_backup.json
   ```

   `-c` raises the frame counter, so devices do not reject messages as old.
7. Read the stick back and compared address, PAN ID, channel and network key with the backup. All matched.
8. Started the new app. The log must say `Adapter network matches config` and `zigbee-herdsman started (resumed)`. `Forming from config` would mean it created a new network instead.

Moving from `zstack` to `ember` is not officially supported by Zigbee2MQTT. References: [Zigbee2MQTT FAQ](https://www.zigbee2mqtt.io/guide/faq/#how-do-i-migrate-from-one-adapter-to-another), [zigpy migration guide](https://github.com/Koenkk/zigbee2mqtt/discussions/26716).

## Problem found: devices join, then leave after a second

**Symptom:** a re-paired device repeats `joined`, `successfully been paired`, `left the network` every few seconds.

**Cause (inferred from the fix):** the restore also copied old per-device link keys. The stick has room for 20, so 20 were stored and 36 were skipped. Pairing a device again makes its stored key wrong.

**Fix:** stop the app, remove the device's entry from the stick's key table, start the app and pair the device again. This fixed `Corridor - Switch - Entrance`. All 20 old keys have now been removed, so this should not affect other devices.

**Next time:** clear the key table before pairing anything again.

While looping, a device is removed from the database and from its groups. Its name survives in `configuration.yaml`, but group membership must be added again.

## Open items

- [ ] Pair `Bedroom - Switch - By the bed: Bartek's side` (`0x54ef4410006411e4`) again. It was in the join loop until the old keys were cleared and has not rejoined since.
- [ ] Add these back to group 4, `Apartment - Switch Groups - Always on - 2`, endpoint 2:
  - `Corridor - Switch - Entrance` (`0x54ef4410005e776b`)
  - `Bedroom - Switch - By the bed: Kasia's side` (`0x54ef4410005e7772`)
- [ ] Bring back the offline devices below.
- [ ] Check the watchdog's messages to `Coordinator`, then start it again.
- [ ] Decide what to do with the failing app `45df7312_zigbee2mqtt`.
- [ ] When the network has been stable for a while, remove the old app and the backup folder.

### Offline at 19:09

**Mains powered (8).** Turn the power off for about 10 seconds first. Pair again only if that does not help.

- `Bedroom - Light - By the bed: Bartek's side` (last seen in May 2025)
- `Bedroom - Light - By the bed: Kasia's side`
- `Kuba - Light - Ceiling`
- `Kuba - Switch - Entrance`
- `Living room - Switch - Entrance Bottom`
- `Wardrobe - Light - Ceiling`
- `Wardrobe - Switch - Middle` (last seen in April 2026)
- `0xa4c1386a755778fd` (EGLO light without a name)

**Battery powered (17).** Trigger the sensor or press its button, and allow a few hours. All five thermostats and several sensors had been silent for months before the migration and probably need new batteries or pairing.

- Thermostats: Bedroom, Kitchen, Kuba, Living room, M&M
- Temperature: Bathroom, Kitchen, Kuba, Laundry, Living room, M&M
- Contact sensors: Corridor entrance door (2), Living room window, M&M window
- `Corridor - Motion sensor - Entrance`, `Ikea Tradfri Controller`

The group `Apartment - Light Groups - All - 2` also shows as offline. It was already empty before the migration. The database also has a leftover entry `0x0000000000000000`, which is not a real device.

## Rollback

Only useful with a working `zstack` stick, because the old one is broken.

1. Stop the new app and turn off its start on boot and watchdog.
2. **Power off the Dongle-M**, or erase its network.
3. Connect the replacement stick and start the old app. Its folder was not changed.

Never plug the old stick in while the Dongle-M is running, unless the old stick has been erased.

## Notes

- Thread/Matter is planned on a separate adapter. The Dongle-M stays Zigbee-only.
- `/config/zigbee2mqtt-2`, its backup copy and `/config/zigbee2mqtt-sonoff` contain the Zigbee network key and MQTT login. Do not commit or share them.
