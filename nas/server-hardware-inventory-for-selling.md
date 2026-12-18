# Server hardware inventory for selling

Generated from live, read-only host collection. Models and capacities are system-reported; inspect the actual hardware before advertising it. Serial numbers, MAC addresses, IP addresses, UUIDs and asset tags are intentionally omitted.

**Coverage:** 2 of 9 selected hosts returned usable hardware data. Failed hosts are listed below and must be retried. A VM section describes virtual resources, not independently sellable physical parts.

| Inventory host | Status | Type | Privileged scan | Collected UTC |
| --- | --- | --- | --- | --- |
| crashplan.localdomain.bnowakowski.pl | failed | — | no | — |
| proxmox-backup-server.localdomain.bnowakowski.pl | failed | — | no | — |
| proxmox2-old.localdomain.bnowakowski.pl | failed | — | no | — |
| proxmox3.localdomain.bnowakowski.pl | failed | — | no | — |
| proxmox4.localdomain.bnowakowski.pl | failed | — | no | — |
| proxmox5.localdomain.bnowakowski.pl | failed | — | no | — |
| transmission.localdomain.bnowakowski.pl | failed | — | no | — |
| localhost | collected | none | yes | 2026-12-18T19:28:47+00:00 |
| aeonus.localdomain.bnowakowski.pl | collected | none | yes | 2026-12-18T19:28:51+00:00 |

## crashplan.localdomain.bnowakowski.pl

**Collection failed:** no usable hardware record was returned for this host. Retry when it is reachable.

## proxmox-backup-server.localdomain.bnowakowski.pl

**Collection failed:** no usable hardware record was returned for this host. Retry when it is reachable.

## proxmox2-old.localdomain.bnowakowski.pl

**Collection failed:** no usable hardware record was returned for this host. Retry when it is reachable.

## proxmox3.localdomain.bnowakowski.pl

**Collection failed:** no usable hardware record was returned for this host. Retry when it is reachable.

## proxmox4.localdomain.bnowakowski.pl

**Collection failed:** no usable hardware record was returned for this host. Retry when it is reachable.

## proxmox5.localdomain.bnowakowski.pl

**Collection failed:** no usable hardware record was returned for this host. Retry when it is reachable.

## transmission.localdomain.bnowakowski.pl

**Collection failed:** no usable hardware record was returned for this host. Retry when it is reachable.

## localhost

**Type:** Physical or virtualization not detected; **collected:** 2026-12-18T19:28:47+00:00; **privileged scan:** yes.

### System and processor

| Component | Reported detail |
| --- | --- |
| System | ASUS System Product Name |
| Motherboard | ASUSTeK COMPUTER INC. Pro WS X570-ACE Rev X.0x |
| CPU | AMD Ryzen 5 PRO 4655G with Radeon Graphics |
| CPU topology | 1 socket(s), 6 cores/socket, 2 threads/core |
| BIOS | American Megatrends Inc. 5002; date 01/13/2025 |
| Chassis | Default string; Desktop |
| Power supply | Not reported |

### Memory

| Slot | Capacity | Type | Part number | Configured speed | Width |
| --- | --- | --- | --- | --- | --- |
| DIMM_A1 | 32 GB | DDR4 | 18ASF4G72AZ-3G2F1 | 3200 MT/s | 64 bits data / 72 bits total |
| DIMM_A2 | 32 GB | DDR4 | 18ASF4G72AZ-3G2F1 | 3200 MT/s | 64 bits data / 72 bits total |
| DIMM_B1 | 32 GB | DDR4 | 18ASF4G72AZ-3G2F1 | 3200 MT/s | 64 bits data / 72 bits total |
| DIMM_B2 | 32 GB | DDR4 | 18ASF4G72AZ-3G2F1 | 3200 MT/s | 64 bits data / 72 bits total |

SPD modules (independent module readout):

| EEPROM | Manufacturer | Part number | Size | Type | Speed | Ranks | Bus width |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0-0050 | Micron Technology | 18ASF4G72AZ-3G2F1 | 32768 MB | UDIMM | 3200 MT/s (PC4-25600) | 2 | 64 bits + 8 bits |
| 0-0051 | Micron Technology | 18ASF4G72AZ-3G2F1 | 32768 MB | UDIMM | 3200 MT/s (PC4-25600) | 2 | 64 bits + 8 bits |
| 0-0052 | Micron Technology | 18ASF4G72AZ-3G2F1 | 32768 MB | UDIMM | 3200 MT/s (PC4-25600) | 2 | 64 bits + 8 bits |
| 0-0053 | Micron Technology | 18ASF4G72AZ-3G2F1 | 32768 MB | UDIMM | 3200 MT/s (PC4-25600) | 2 | 64 bits + 8 bits |

EDAC: mc0 131072 MiB.

### PCI devices and controllers

| PCI address | Device | Subsystem | Driver |
| --- | --- | --- | --- |
| 0000:00:00.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne Root Complex [1022:1630] | ASUSTeK Computer Inc. Renoir/Cezanne Root Complex [1043:87e1] | — |
| 0000:00:00.2 | IOMMU [0806]: Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne IOMMU [1022:1631] | ASUSTeK Computer Inc. Renoir/Cezanne IOMMU [1043:87e1] | — |
| 0000:00:01.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir PCIe Dummy Host Bridge [1022:1632] | — | — |
| 0000:00:01.1 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Renoir PCIe GPP Bridge [1022:1633] | ASUSTeK Computer Inc. Renoir PCIe GPP Bridge [1043:87e1] | pcieport |
| 0000:00:01.2 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne PCIe GPP Bridge [1022:1634] | ASUSTeK Computer Inc. Renoir/Cezanne PCIe GPP Bridge [1043:87e1] | pcieport |
| 0000:00:01.3 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Renoir PCIe GPP Bridge [1022:1633] | ASUSTeK Computer Inc. Renoir PCIe GPP Bridge [1043:87e1] | pcieport |
| 0000:00:02.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir PCIe Dummy Host Bridge [1022:1632] | — | — |
| 0000:00:08.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir PCIe Dummy Host Bridge [1022:1632] | — | — |
| 0000:00:08.1 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Renoir Internal PCIe GPP Bridge to Bus [1022:1635] | ASUSTeK Computer Inc. Renoir Internal PCIe GPP Bridge to Bus [1043:87e1] | pcieport |
| 0000:00:08.2 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Renoir Internal PCIe GPP Bridge to Bus [1022:1635] | ASUSTeK Computer Inc. Renoir Internal PCIe GPP Bridge to Bus [1043:87e1] | pcieport |
| 0000:00:14.0 | SMBus [0c05]: Advanced Micro Devices, Inc. [AMD] FCH SMBus Controller [1022:790b] (rev 51) | ASUSTeK Computer Inc. FCH SMBus Controller [1043:87e1] | piix4_smbus |
| 0000:00:14.3 | ISA bridge [0601]: Advanced Micro Devices, Inc. [AMD] FCH LPC Bridge [1022:790e] (rev 51) | ASUSTeK Computer Inc. FCH LPC Bridge [1043:87e1] | — |
| 0000:00:18.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 0 [1022:1448] | — | — |
| 0000:00:18.1 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 1 [1022:1449] | — | — |
| 0000:00:18.2 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 2 [1022:144a] | — | — |
| 0000:00:18.3 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 3 [1022:144b] | — | k10temp |
| 0000:00:18.4 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 4 [1022:144c] | — | — |
| 0000:00:18.5 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 5 [1022:144d] | — | — |
| 0000:00:18.6 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 6 [1022:144e] | — | — |
| 0000:00:18.7 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 7 [1022:144f] | — | — |
| 0000:01:00.0 | PCI bridge [0604]: PLX Technology, Inc. PEX 8724 24-Lane, 6-Port PCI Express Gen 3 (8 GT/s) Switch, 19 x 19mm FCBGA [10b5:8724] (rev ca) | PLX Technology, Inc. PEX 8724 24-Lane, 6-Port PCI Express Gen 3 (8 GT/s) Switch, 19 x 19mm FCBGA [10b5:8724] | pcieport |
| 0000:02:00.0 | PCI bridge [0604]: PLX Technology, Inc. PEX 8724 24-Lane, 6-Port PCI Express Gen 3 (8 GT/s) Switch, 19 x 19mm FCBGA [10b5:8724] (rev ca) | PLX Technology, Inc. PEX 8724 24-Lane, 6-Port PCI Express Gen 3 (8 GT/s) Switch, 19 x 19mm FCBGA [10b5:8724] | pcieport |
| 0000:02:08.0 | PCI bridge [0604]: PLX Technology, Inc. PEX 8724 24-Lane, 6-Port PCI Express Gen 3 (8 GT/s) Switch, 19 x 19mm FCBGA [10b5:8724] (rev ca) | PLX Technology, Inc. PEX 8724 24-Lane, 6-Port PCI Express Gen 3 (8 GT/s) Switch, 19 x 19mm FCBGA [10b5:8724] | pcieport |
| 0000:02:09.0 | PCI bridge [0604]: PLX Technology, Inc. PEX 8724 24-Lane, 6-Port PCI Express Gen 3 (8 GT/s) Switch, 19 x 19mm FCBGA [10b5:8724] (rev ca) | PLX Technology, Inc. PEX 8724 24-Lane, 6-Port PCI Express Gen 3 (8 GT/s) Switch, 19 x 19mm FCBGA [10b5:8724] | pcieport |
| 0000:03:00.0 | Serial Attached SCSI controller [0107]: Broadcom / LSI SAS3008 PCI-Express Fusion-MPT SAS-3 [1000:0097] (rev 02) | Broadcom / LSI SAS 9300-16i [1000:3130] | mpt3sas |
| 0000:05:00.0 | Serial Attached SCSI controller [0107]: Broadcom / LSI SAS3008 PCI-Express Fusion-MPT SAS-3 [1000:0097] (rev 02) | Broadcom / LSI SAS 9300-16i [1000:3130] | mpt3sas |
| 0000:06:00.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Matisse Switch Upstream [1022:57ad] | — | pcieport |
| 0000:07:00.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Matisse PCIe GPP Bridge [1022:57a3] | ASUSTeK Computer Inc. Matisse PCIe GPP Bridge [1043:87e1] | pcieport |
| 0000:07:02.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Matisse PCIe GPP Bridge [1022:57a3] | ASUSTeK Computer Inc. Matisse PCIe GPP Bridge [1043:87e1] | pcieport |
| 0000:07:03.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Matisse PCIe GPP Bridge [1022:57a3] | ASUSTeK Computer Inc. Matisse PCIe GPP Bridge [1043:87e1] | pcieport |
| 0000:07:04.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Matisse PCIe GPP Bridge [1022:57a3] | ASUSTeK Computer Inc. Matisse PCIe GPP Bridge [1043:87e1] | pcieport |
| 0000:07:08.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Matisse PCIe GPP Bridge [1022:57a4] | ASUSTeK Computer Inc. Matisse PCIe GPP Bridge [1043:87e1] | pcieport |
| 0000:07:09.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Matisse PCIe GPP Bridge [1022:57a4] | ASUSTeK Computer Inc. Matisse PCIe GPP Bridge [1043:87e1] | pcieport |
| 0000:07:0a.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Matisse PCIe GPP Bridge [1022:57a4] | ASUSTeK Computer Inc. Matisse PCIe GPP Bridge [1043:87e1] | pcieport |
| 0000:08:00.0 | VGA compatible controller [0300]: NVIDIA Corporation GK208B [GeForce GT 710] [10de:128b] (rev a1) | ZOTAC International (MCO) Ltd. GK208B [GeForce GT 710] [19da:7326] | — |
| 0000:08:00.1 | Audio device [0403]: NVIDIA Corporation GK208 HDMI/DP Audio Controller [10de:0e0f] (rev a1) | ZOTAC International (MCO) Ltd. GK208 HDMI/DP Audio Controller [19da:7326] | snd_hda_intel |
| 0000:09:00.0 | Ethernet controller [0200]: Intel Corporation I211 Gigabit Network Connection [8086:1539] (rev 03) | ASUSTeK Computer Inc. I211 Gigabit Network Connection [1043:85f0] | igb |
| 0000:0a:00.0 | Unassigned class [ff00]: Realtek Semiconductor Co., Ltd. Realtek RealManage BMC [10ec:816e] (rev 1a) | Realtek Semiconductor Co., Ltd. Realtek RealManage BMC [10ec:8168] | — |
| 0000:0a:00.1 | Ethernet controller [0200]: Realtek Semiconductor Co., Ltd. RTL8111/8168/8411 PCI Express Gigabit Ethernet Controller [10ec:8168] (rev 1a) | ASUSTeK Computer Inc. RTL8111/8168/8211/8411 PCI Express Gigabit Ethernet Controller [1043:8783] | r8169 |
| 0000:0a:00.2 | Serial controller [0700]: Realtek Semiconductor Co., Ltd. RTL8111xP UART #1 [10ec:816a] (rev 1a) | Realtek Semiconductor Co., Ltd. RTL8111xP UART [10ec:8168] | serial |
| 0000:0a:00.4 | USB controller [0c03]: Realtek Semiconductor Co., Ltd. RTL811x EHCI host controller [10ec:816d] (rev 1a) | Realtek Semiconductor Co., Ltd. RTL811x EHCI host controller [10ec:8168] | ehci-pci |
| 0000:0a:00.7 | IPMI Interface [0c07]: Realtek Semiconductor Co., Ltd. RTL8111xP IPMI interface [10ec:816c] (rev 1a) | Realtek Semiconductor Co., Ltd. RTL8111xP IPMI interface [10ec:8168] | — |
| 0000:0b:00.0 | VGA compatible controller [0300]: NVIDIA Corporation GT218 [NVS 300] [10de:10d8] (rev a2) | NVIDIA Corporation GT218 [NVS 300] [10de:0863] | — |
| 0000:0b:00.1 | Audio device [0403]: NVIDIA Corporation High Definition Audio Controller [10de:0be3] (rev a1) | NVIDIA Corporation High Definition Audio Controller [10de:0863] | snd_hda_intel |
| 0000:0c:00.0 | Non-Essential Instrumentation [1300]: Advanced Micro Devices, Inc. [AMD] Starship/Matisse Reserved SPP [1022:1485] | ASUSTeK Computer Inc. Starship/Matisse Reserved SPP [1043:87e1] | — |
| 0000:0c:00.1 | USB controller [0c03]: Advanced Micro Devices, Inc. [AMD] Matisse USB 3.0 Host Controller [1022:149c] | ASUSTeK Computer Inc. Matisse USB 3.0 Host Controller [1043:87e1] | xhci_hcd |
| 0000:0c:00.3 | USB controller [0c03]: Advanced Micro Devices, Inc. [AMD] Matisse USB 3.0 Host Controller [1022:149c] | Advanced Micro Devices, Inc. [AMD] Matisse USB 3.0 Host Controller [1022:148c] | xhci_hcd |
| 0000:0d:00.0 | SATA controller [0106]: Advanced Micro Devices, Inc. [AMD] FCH SATA Controller [AHCI mode] [1022:7901] (rev 51) | Advanced Micro Devices, Inc. [AMD] FCH SATA Controller [AHCI mode] [1022:7901] | ahci |
| 0000:0e:00.0 | SATA controller [0106]: Advanced Micro Devices, Inc. [AMD] FCH SATA Controller [AHCI mode] [1022:7901] (rev 51) | Advanced Micro Devices, Inc. [AMD] FCH SATA Controller [AHCI mode] [1022:7901] | ahci |
| 0000:0f:00.0 | Ethernet controller [0200]: Aquantia Corp. AQC100 10G Ethernet MAC controller [AQtion] [1d6a:00b1] (rev 02) | ASUSTeK Computer Inc. AQtion AQC100 NBase-T/IEEE 802.3an Ethernet Controller [Atlantic 10G] (XG-C100F 10GbE SFP+ Ethernet Adapter) [1043:874a] | atlantic |
| 0000:10:00.0 | Non-Essential Instrumentation [1300]: Advanced Micro Devices, Inc. [AMD] Zeppelin/Raven/Raven2 PCIe Dummy Function [1022:145a] (rev d9) | ASUSTeK Computer Inc. Zeppelin/Raven/Raven2 PCIe Dummy Function [1043:87e1] | — |
| 0000:10:00.1 | Audio device [0403]: Advanced Micro Devices, Inc. [AMD/ATI] Renoir Radeon High Definition Audio Controller [1002:1637] | ASUSTeK Computer Inc. Renoir Radeon High Definition Audio Controller [1043:87e1] | snd_hda_intel |
| 0000:10:00.2 | Encryption controller [1080]: Advanced Micro Devices, Inc. [AMD] Family 17h (Models 10h-1fh) Platform Security Processor [1022:15df] | ASUSTeK Computer Inc. Family 17h (Models 10h-1fh) Platform Security Processor [1043:87e1] | ccp |
| 0000:10:00.3 | USB controller [0c03]: Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne USB 3.1 [1022:1639] | ASUSTeK Computer Inc. Renoir/Cezanne USB 3.1 [1043:87e1] | xhci_hcd |
| 0000:10:00.4 | USB controller [0c03]: Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne USB 3.1 [1022:1639] | ASUSTeK Computer Inc. Renoir/Cezanne USB 3.1 [1043:87e1] | xhci_hcd |
| 0000:10:00.6 | Audio device [0403]: Advanced Micro Devices, Inc. [AMD] Family 17h/19h HD Audio Controller [1022:15e3] | ASUSTeK Computer Inc. Family 17h/19h/1ah HD Audio Controller [1043:8733] | snd_hda_intel |
| 0000:11:00.0 | SATA controller [0106]: Advanced Micro Devices, Inc. [AMD] FCH SATA Controller [AHCI mode] [1022:7901] (rev 81) | ASUSTeK Computer Inc. FCH SATA Controller [AHCI mode] [1043:87e1] | ahci |
| 0000:11:00.1 | SATA controller [0106]: Advanced Micro Devices, Inc. [AMD] FCH SATA Controller [AHCI mode] [1022:7901] (rev 81) | ASUSTeK Computer Inc. FCH SATA Controller [AHCI mode] [1043:87e1] | ahci |

### Physical disks and health

| Device | Model | Vendor | Capacity (bytes) | Bus | SMART / wear / errors |
| --- | --- | --- | --- | --- | --- |
| sda | ST8000VN004-3CP101 | ATA      | 8001563222016 | sas | passed=True; power_on_hours=15618; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0 |
| sdb | TOSHIBA MG04ACA400NY | ATA      | 4000787030016 | sas | passed=True; power_on_hours=38097; reallocated_sector_ct=0; offline_uncorrectable=0 |
| sdc | HGST HDN726040ALE614 | ATA      | 4000787030016 | sas | passed=True; power_on_hours=61307; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0; smartctl_exit_code=64 |
| sdd | HGST HDN726040ALE614 | ATA      | 4000787030016 | sas | passed=True; power_on_hours=65052; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0 |
| sde | ST8000NE001 | ATA      | 8001563222016 | sas | passed=True; power_on_hours=14971; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0 |
| sdf | HGST HDN726040ALE614 | ATA      | 4000787030016 | sas | passed=True; power_on_hours=64789; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0; smartctl_exit_code=64 |
| sdg | ST8000NM012A-2KE131 | ATA      | 8001563222016 | sata | passed=True; power_on_hours=15454; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0 |
| sdh | SSDPR-CX400-256-G2 | ATA      | 256060514304 | sata | passed=True; power_on_hours=13990; reallocated_sector_ct=0; wear_leveling_count=12202148; current_pending_sector=0; offline_uncorrectable=0 |
| sdi | ST8000NM012A-2KE131 | ATA      | 8001563222016 | sata | passed=True; power_on_hours=15182; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0; smartctl_exit_code=32 |
| sdj | Samsung SSD 750 EVO 250GB | ATA      | 250059350016 | sata | passed=True; power_on_hours=45474; reallocated_sector_ct=0; wear_leveling_count=1316 |
| sdk | ST8000NM017B-2TJ103 | ATA      | 8001563222016 | sas | passed=True; power_on_hours=14971; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0 |
| sdl | ST8000NM012A-2KE131 | ATA      | 8001563222016 | sas | passed=True; power_on_hours=8613; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0; smartctl_exit_code=32 |
| sdm | HGST HDN726040ALE614 | ATA      | 4000787030016 | sas | passed=True; power_on_hours=44213; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0; smartctl_exit_code=64 |

Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.

## aeonus.localdomain.bnowakowski.pl

**Type:** Physical or virtualization not detected; **collected:** 2026-12-18T19:28:51+00:00; **privileged scan:** yes.

### System and processor

| Component | Reported detail |
| --- | --- |
| System | Gigabyte Technology Co., Ltd. Z370 HD3P |
| Motherboard | Gigabyte Technology Co., Ltd. Z370 HD3P-CF Default string |
| CPU | Intel(R) Core(TM) i5-8600K CPU @ 3.60GHz |
| CPU topology | 1 socket(s), 6 cores/socket, 1 threads/core |
| BIOS | American Megatrends Inc. F14; date 11/13/2021 |
| Chassis | Default string; Desktop |
| Power supply | To Be Filled By O.E.M. To Be Filled By O.E.M. Unknown |

### Memory

| Slot | Capacity | Type | Part number | Configured speed | Width |
| --- | --- | --- | --- | --- | --- |
| ChannelA-DIMM1 | 16 GB | DDR4 | DDR4 3200 | 3200 MT/s | 64 bits data / 64 bits total |
| ChannelB-DIMM1 | 16 GB | DDR4 | DDR4 3200 | 3200 MT/s | 64 bits data / 64 bits total |

### PCI devices and controllers

| PCI address | Device | Subsystem | Driver |
| --- | --- | --- | --- |
| 0000:00:00.0 | Host bridge [0600]: Intel Corporation 8th Gen Core Processor Host Bridge/DRAM Registers [8086:3ec2] (rev 07) | Gigabyte Technology Co., Ltd Device [1458:5000] | skl_uncore |
| 0000:00:01.0 | PCI bridge [0604]: Intel Corporation 6th-10th Gen Core Processor PCIe Controller (x16) [8086:1901] (rev 07) | Gigabyte Technology Co., Ltd Device [1458:5000] | pcieport |
| 0000:00:08.0 | System peripheral [0880]: Intel Corporation Xeon E3-1200 v5/v6 / E3-1500 v5 / 6th/7th/8th Gen Core Processor Gaussian Mixture Model [8086:1911] | Gigabyte Technology Co., Ltd Device [1458:5000] | — |
| 0000:00:14.0 | USB controller [0c03]: Intel Corporation 200 Series/Z370 Chipset Family USB 3.0 xHCI Controller [8086:a2af] | Gigabyte Technology Co., Ltd Device [1458:5007] | xhci_hcd |
| 0000:00:16.0 | Communication controller [0780]: Intel Corporation 200 Series PCH CSME HECI #1 [8086:a2ba] | Gigabyte Technology Co., Ltd Device [1458:1c3a] | mei_me |
| 0000:00:17.0 | SATA controller [0106]: Intel Corporation 200 Series PCH SATA controller [AHCI mode] [8086:a282] | Gigabyte Technology Co., Ltd Device [1458:b005] | ahci |
| 0000:00:1b.0 | PCI bridge [0604]: Intel Corporation 200 Series PCH PCI Express Root Port #17 [8086:a2e7] (rev f0) | Gigabyte Technology Co., Ltd Device [1458:5001] | pcieport |
| 0000:00:1b.2 | PCI bridge [0604]: Intel Corporation 200 Series PCH PCI Express Root Port #19 [8086:a2e9] (rev f0) | Gigabyte Technology Co., Ltd Device [1458:5001] | pcieport |
| 0000:00:1b.3 | PCI bridge [0604]: Intel Corporation 200 Series PCH PCI Express Root Port #20 [8086:a2ea] (rev f0) | Gigabyte Technology Co., Ltd Device [1458:5001] | pcieport |
| 0000:00:1b.4 | PCI bridge [0604]: Intel Corporation 200 Series PCH PCI Express Root Port #21 [8086:a2eb] (rev f0) | Gigabyte Technology Co., Ltd Device [1458:5001] | pcieport |
| 0000:00:1c.0 | PCI bridge [0604]: Intel Corporation 200 Series PCH PCI Express Root Port #1 [8086:a290] (rev f0) | Gigabyte Technology Co., Ltd Device [1458:5001] | pcieport |
| 0000:00:1c.2 | PCI bridge [0604]: Intel Corporation 200 Series PCH PCI Express Root Port #3 [8086:a292] (rev f0) | Gigabyte Technology Co., Ltd Device [1458:5001] | pcieport |
| 0000:00:1c.3 | PCI bridge [0604]: Intel Corporation 200 Series PCH PCI Express Root Port #4 [8086:a293] (rev f0) | Gigabyte Technology Co., Ltd Device [1458:5001] | pcieport |
| 0000:00:1c.4 | PCI bridge [0604]: Intel Corporation 200 Series PCH PCI Express Root Port #5 [8086:a294] (rev f0) | Gigabyte Technology Co., Ltd Device [1458:5001] | pcieport |
| 0000:00:1c.6 | PCI bridge [0604]: Intel Corporation 200 Series PCH PCI Express Root Port #7 [8086:a296] (rev f0) | Gigabyte Technology Co., Ltd Device [1458:5001] | pcieport |
| 0000:00:1d.0 | PCI bridge [0604]: Intel Corporation 200 Series PCH PCI Express Root Port #9 [8086:a298] (rev f0) | Gigabyte Technology Co., Ltd Device [1458:5001] | pcieport |
| 0000:00:1f.0 | ISA bridge [0601]: Intel Corporation Z370 Chipset LPC/eSPI Controller [8086:a2c9] | Gigabyte Technology Co., Ltd Device [1458:5001] | — |
| 0000:00:1f.2 | Memory controller [0580]: Intel Corporation 200 Series/Z370 Chipset Family Power Management Controller [8086:a2a1] | Gigabyte Technology Co., Ltd Device [1458:5001] | — |
| 0000:00:1f.3 | Audio device [0403]: Intel Corporation 200 Series PCH HD Audio [8086:a2f0] | Gigabyte Technology Co., Ltd Device [1458:a182] | snd_hda_intel |
| 0000:00:1f.4 | SMBus [0c05]: Intel Corporation 200 Series/Z370 Chipset Family SMBus Controller [8086:a2a3] | Gigabyte Technology Co., Ltd Device [1458:5001] | i801_smbus |
| 0000:00:1f.6 | Ethernet controller [0200]: Intel Corporation Ethernet Connection (2) I219-V [8086:15b8] | Gigabyte Technology Co., Ltd Device [1458:e000] | e1000e |
| 0000:01:00.0 | VGA compatible controller [0300]: NVIDIA Corporation AD104 [GeForce RTX 4070] [10de:2786] (rev a1) | ASUSTeK Computer Inc. Device [1043:88ec] | nvidia |
| 0000:01:00.1 | Audio device [0403]: NVIDIA Corporation AD104 High Definition Audio Controller [10de:22bc] (rev a1) | ASUSTeK Computer Inc. Device [1043:88ec] | snd_hda_intel |
| 0000:03:00.0 | PCI bridge [0604]: Integrated Technology Express, Inc. IT8892E PCIe to PCI Bridge [1283:8892] (rev 71) | — | — |
| 0000:0a:00.0 | USB controller [0c03]: ASMedia Technology Inc. ASM2142/ASM3142 USB 3.1 Host Controller [1b21:2142] | Gigabyte Technology Co., Ltd Device [1458:5007] | xhci_hcd |
| 0000:0c:00.0 | Non-Volatile memory controller [0108]: Shenzhen Longsys Electronics Co., Ltd. Lexar NM790 / Patriot Viper VP4300 Lite NVMe SSD (DRAM-less) [1d97:1602] (rev 01) | Shenzhen Longsys Electronics Co., Ltd. Lexar NM790 / Patriot Viper VP4300 Lite NVMe SSD (DRAM-less) [1d97:1602] | nvme |

### Physical disks and health

| Device | Model | Vendor | Capacity (bytes) | Bus | SMART / wear / errors |
| --- | --- | --- | --- | --- | --- |
| sda | ST31000333AS | ATA      | 1000204886016 | sata | SMART unavailable |
| sdb | SAMSUNG SSD PM871 2.5 7mm 128GB | ATA      | 128035676160 | sata | SMART unavailable |
| sdc | SAMSUNG MZ7LN256HCHP-00000 | ATA      | 256060514304 | sata | SMART unavailable |
| nvme0n1 | Lexar SSD NM710 1TB | — | 1000204886016 | nvme | SMART unavailable |

Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.
