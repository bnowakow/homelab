# Aeonus NVMe recovery and ZFS expansion

## Current status

On 2026-11-30, GNU ddrescue 1.30 cloned the entire failing 256 GB Patriot NVMe to the new 500 GB WD NVMe. The pass ran from 11:34:22 to 12:00:25 local time (Europe/Warsaw), taking 26 minutes and 3 seconds. The mapfile reports **finished, 100% rescued**, with zero untried, non-trimmed, non-scraped, or bad-sector bytes.

The WD partition and ZFS pool have been expanded and verified from the Samsung SATA Ubuntu installation. The pool was exported cleanly. Booting Proxmox from the WD and checking its VMs and services remain pending.

| Role | Drive | Serial | Device during recovery | Bytes |
|---|---|---|---|---:|
| Failing source | Patriot M.2 P300 256 GB | BF5507290E3E00408055 | `/dev/nvme0n1` | 256,060,514,304 |
| Clone | WD Green SN3000 500 GB | 26241N401717 | `/dev/nvme1n1` | 500,107,862,016 |

Both drives reported 512-byte logical sectors. The running Ubuntu environment and `/home/sup` were on the Samsung PM871 SATA SSD during recovery. This document and the mapfile were saved under that home directory. If the clone boots into a different installation, retrieve them from the SATA installation.

## Recovery record

The operator ran the following whole-disk copy in a host terminal. These commands are included as a record of the completed recovery.

```bash
sudo ddrescue -f -n /dev/nvme0n1 /dev/nvme1n1 /home/sup/patriot-to-wd.map
ddrescuelog -t /home/sup/patriot-to-wd.map
```

The mapfile is `/home/sup/patriot-to-wd.map`. During the run, the ddrescue terminal showed live progress and the mapfile was polled with `ddrescuelog -t`. The copy initially reached roughly 300 MB/s, then slowed to roughly 110 MB/s. Keep the mapfile as the recovery record. A new ddrescue run against the WD after resizing could overwrite the resized layout.

[GNU ddrescue manual](https://www.gnu.org/software/ddrescue/manual/ddrescue_manual.html)

## Source layout observed before cloning

| GPT partition | Start sector | Size | Type and contents |
|---|---:|---:|---|
| 1 | 34 | 1,031,168 bytes | BIOS boot partition |
| 2 | 2,048 | 1,073,741,824 bytes | FAT EFI System Partition |
| 3 | 2,099,200 | 254,985,707,008 bytes | ZFS member labeled `rpool` |

Partition 3 was the last partition on the source disk and is the sole member of `rpool`.

## Expansion record

With the Patriot disconnected and Ubuntu running from the Samsung PM871 SATA SSD, the WD was verified as `/dev/nvme0n1`, serial `26241N401717`. The recovery system needed `zfsutils-linux`, which was installed there. The cloned pool had last been accessed by another system, so it was imported by its numeric ID (`12631385953665900937`) with `-f`, initially read-only and with datasets unmounted. The pool and its sole member were ONLINE, and the expected dataset names were listed. The pool was exported before changing the partition table.

The pre-resize GPT backup is `/home/sup/aeonus-wd-before-grow.gpt` on the SATA installation. The secondary GPT was moved to the end of the WD, and partition 3 was grown after the dry run confirmed that its start sector would stay at `2099200`. The kernel reported the new partition size of `499033054720` bytes (499.0 GB), and GPT verification reported zero unallocated sectors.

The pool was imported with datasets unmounted and expanded using `zpool online -e rpool /dev/nvme0n1p3`. After expansion, `zpool list` reported 464 GiB total, 166 GiB allocated, and 298 GiB free. `zfs list` reported 284 GiB available to the root dataset. `zpool status` reported ONLINE with zero read, write, or checksum errors and no known data errors. The pool was then exported cleanly.

## Boot verification

1. Keep the Patriot disconnected and boot Proxmox from the WD.
2. Run `zpool status rpool` and `zpool list rpool`. Verify that the pool is ONLINE and reports 464 GiB.
3. Confirm that the expected datasets, VMs, and services are available.

[GPT fdisk manual](https://manpages.debian.org/bookworm/gdisk/sgdisk.8.en.html) · [OpenZFS pool expansion](https://openzfs.github.io/openzfs-docs/man/8/zpool-online.8.html)
