# Server hardware inventory for selling

Generated from live, read-only host collection. Models and capacities are system-reported; inspect the actual hardware before advertising it. Serial numbers, MAC addresses, IP addresses, UUIDs and asset tags are intentionally omitted.

**Coverage:** 9 of 9 selected hosts returned usable hardware data. Failed hosts are listed below and must be retried. A VM section describes virtual resources, not independently sellable physical parts.

| Inventory host | Status | Type | Privileged scan | Collected UTC |
| --- | --- | --- | --- | --- |
| crashplan.localdomain.bnowakowski.pl | collected | kvm | yes | 2026-12-18T19:38:53+00:00 |
| proxmox-backup-server.localdomain.bnowakowski.pl | collected | kvm | yes | 2026-12-18T19:38:54+00:00 |
| proxmox2-old.localdomain.bnowakowski.pl | collected | none | yes | 2026-12-18T19:38:55+00:00 |
| proxmox3.localdomain.bnowakowski.pl | collected | none | yes | 2026-12-18T19:38:53+00:00 |
| proxmox4.localdomain.bnowakowski.pl | collected | none | yes | 2026-12-18T19:38:53+00:00 |
| proxmox5.localdomain.bnowakowski.pl | collected | none | yes | 2026-12-18T19:38:54+00:00 |
| transmission.localdomain.bnowakowski.pl | collected | kvm | yes | 2026-12-18T19:38:53+00:00 |
| localhost | collected | none | yes | 2026-12-18T19:39:07+00:00 |
| aeonus.localdomain.bnowakowski.pl | collected | none | yes | 2026-12-18T19:40:51+00:00 |

## crashplan.localdomain.bnowakowski.pl

**Type:** Virtual machine (kvm); **collected:** 2026-12-18T19:38:53+00:00; **privileged scan:** yes.

The system reports virtual hardware. Its CPU, disks and PCI devices may be assigned by a hypervisor; confirm the physical host before selling them.

### System and processor

| Component | Reported detail |
| --- | --- |
| System | QEMU Standard PC (Q35 + ICH9, 2009) |
| Motherboard | — |
| CPU | AMD Ryzen 5 PRO 4650G with Radeon Graphics |
| CPU topology | 1 socket(s), 8 cores/socket, 1 threads/core |
| BIOS | Proxmox distribution of EDK II 4.2026.08-1; date 08/26/2026 |
| Chassis | QEMU; Other |
| Power supply | Not reported |

### Memory

| Slot | Capacity | Type | Part number | Configured speed | Width |
| --- | --- | --- | --- | --- | --- |
| DIMM 0 | 26000 MB | RAM | Not Specified | Unknown | Unknown data / Unknown total |

### PCI devices and controllers

| PCI address | Device | Subsystem | Driver |
| --- | --- | --- | --- |
| 0000:00:00.0 | Host bridge [0600]: Intel Corporation 82G33/G31/P35/P31 Express DRAM Controller [8086:29c0] | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | — |
| 0000:00:01.0 | VGA compatible controller [0300]: Device [1234:1111] (rev 02) | Red Hat, Inc. Device [1af4:1100] | bochs-drm |
| 0000:00:1a.0 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #4 [8086:2937] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1a.1 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #5 [8086:2938] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1a.2 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #6 [8086:2939] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1a.7 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB2 EHCI Controller #2 [8086:293c] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | ehci-pci |
| 0000:00:1b.0 | Audio device [0403]: Intel Corporation 82801I (ICH9 Family) HD Audio Controller [8086:293e] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | snd_hda_intel |
| 0000:00:1c.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. Device [1b36:0000] | pcieport |
| 0000:00:1c.1 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. Device [1b36:0000] | pcieport |
| 0000:00:1c.2 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. Device [1b36:0000] | pcieport |
| 0000:00:1c.3 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. Device [1b36:0000] | pcieport |
| 0000:00:1d.0 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #1 [8086:2934] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1d.1 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #2 [8086:2935] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1d.2 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #3 [8086:2936] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1d.7 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB2 EHCI Controller #1 [8086:293a] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | ehci-pci |
| 0000:00:1e.0 | PCI bridge [0604]: Intel Corporation 82801 PCI Bridge [8086:244e] (rev 92) | — | — |
| 0000:00:1f.0 | ISA bridge [0601]: Intel Corporation 82801IB (ICH9) LPC Interface Controller [8086:2918] (rev 02) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | lpc_ich |
| 0000:00:1f.2 | SATA controller [0106]: Intel Corporation 82801IR/IO/IH (ICH9R/DO/DH) 6 port SATA Controller [AHCI mode] [8086:2922] (rev 02) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | ahci |
| 0000:00:1f.3 | SMBus [0c05]: Intel Corporation 82801I (ICH9 Family) SMBus Controller [8086:2930] (rev 02) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | i801_smbus |
| 0000:05:01.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:05:02.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:05:03.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:05:04.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:06:12.0 | Ethernet controller [0200]: Red Hat, Inc. Virtio network device [1af4:1000] | Red Hat, Inc. Device [1af4:0001] | virtio-pci |
| 0000:07:1c.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:0a:01.0 | SCSI storage controller [0100]: Red Hat, Inc. Virtio SCSI [1af4:1004] | Red Hat, Inc. Device [1af4:0008] | virtio-pci |

### Physical disks and health

| Device | Model | Vendor | Capacity (bytes) | Bus | SMART / wear / errors |
| --- | --- | --- | --- | --- | --- |
| sda | QEMU HARDDISK | QEMU     | 54760833024 | — | SMART unavailable |

Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.

## proxmox-backup-server.localdomain.bnowakowski.pl

**Type:** Virtual machine (kvm); **collected:** 2026-12-18T19:38:54+00:00; **privileged scan:** yes.

The system reports virtual hardware. Its CPU, disks and PCI devices may be assigned by a hypervisor; confirm the physical host before selling them.

### System and processor

| Component | Reported detail |
| --- | --- |
| System | QEMU Standard PC (Q35 + ICH9, 2009) |
| Motherboard | — |
| CPU | AMD Ryzen 5 PRO 2400GE w/ Radeon Vega Graphics |
| CPU topology | 1 socket(s), 4 cores/socket, 1 threads/core |
| BIOS | Proxmox distribution of EDK II 4.2026.08-1; date 08/26/2026 |
| Chassis | QEMU; Other |
| Power supply | Not reported |

### Memory

| Slot | Capacity | Type | Part number | Configured speed | Width |
| --- | --- | --- | --- | --- | --- |
| DIMM 0 | 4048 MB | RAM | Not Specified | Unknown | Unknown data / Unknown total |

### PCI devices and controllers

| PCI address | Device | Subsystem | Driver |
| --- | --- | --- | --- |
| 0000:00:00.0 | Host bridge [0600]: Intel Corporation 82G33/G31/P35/P31 Express DRAM Controller [8086:29c0] | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | — |
| 0000:00:01.0 | VGA compatible controller [0300]: Device [1234:1111] (rev 02) | Red Hat, Inc. Device [1af4:1100] | bochs-drm |
| 0000:00:1a.0 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #4 [8086:2937] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1a.1 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #5 [8086:2938] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1a.2 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #6 [8086:2939] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1a.7 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB2 EHCI Controller #2 [8086:293c] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | ehci-pci |
| 0000:00:1b.0 | Audio device [0403]: Intel Corporation 82801I (ICH9 Family) HD Audio Controller [8086:293e] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | snd_hda_intel |
| 0000:00:1c.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. Device [1b36:0000] | pcieport |
| 0000:00:1c.1 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. Device [1b36:0000] | pcieport |
| 0000:00:1c.2 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. Device [1b36:0000] | pcieport |
| 0000:00:1c.3 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. Device [1b36:0000] | pcieport |
| 0000:00:1d.0 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #1 [8086:2934] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1d.1 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #2 [8086:2935] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1d.2 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #3 [8086:2936] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1d.7 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB2 EHCI Controller #1 [8086:293a] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | ehci-pci |
| 0000:00:1e.0 | PCI bridge [0604]: Intel Corporation 82801 PCI Bridge [8086:244e] (rev 92) | — | — |
| 0000:00:1f.0 | ISA bridge [0601]: Intel Corporation 82801IB (ICH9) LPC Interface Controller [8086:2918] (rev 02) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | lpc_ich |
| 0000:00:1f.2 | SATA controller [0106]: Intel Corporation 82801IR/IO/IH (ICH9R/DO/DH) 6 port SATA Controller [AHCI mode] [8086:2922] (rev 02) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | ahci |
| 0000:00:1f.3 | SMBus [0c05]: Intel Corporation 82801I (ICH9 Family) SMBus Controller [8086:2930] (rev 02) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | i801_smbus |
| 0000:05:01.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:05:02.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:05:03.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:05:04.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:06:03.0 | Unclassified device [00ff]: Red Hat, Inc. Virtio memory balloon [1af4:1002] | Red Hat, Inc. Device [1af4:0005] | virtio-pci |
| 0000:06:12.0 | Ethernet controller [0200]: Red Hat, Inc. Virtio network device [1af4:1000] | Red Hat, Inc. Device [1af4:0001] | virtio-pci |
| 0000:07:1c.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:0a:01.0 | SCSI storage controller [0100]: Red Hat, Inc. Virtio SCSI [1af4:1004] | Red Hat, Inc. Device [1af4:0008] | virtio-pci |

### Physical disks and health

| Device | Model | Vendor | Capacity (bytes) | Bus | SMART / wear / errors |
| --- | --- | --- | --- | --- | --- |
| sda | QEMU HARDDISK | QEMU     | 34359738368 | — | SMART unavailable |

Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.

## proxmox2-old.localdomain.bnowakowski.pl

**Type:** Physical or virtualization not detected; **collected:** 2026-12-18T19:38:55+00:00; **privileged scan:** yes.

### System and processor

| Component | Reported detail |
| --- | --- |
| System | HP HP EliteDesk 705 G4 DM 35W (TAA) |
| Motherboard | HP 83E9 KBC Version 07.D4.00 |
| CPU | AMD Ryzen 5 PRO 2400GE w/ Radeon Vega Graphics |
| CPU topology | 1 socket(s), 4 cores/socket, 2 threads/core |
| BIOS | HP Q26 Ver. 02.24.01; date 09/30/2024 |
| Chassis | HP; Desktop |
| Power supply | Not reported |

### Memory

| Slot | Capacity | Type | Part number | Configured speed | Width |
| --- | --- | --- | --- | --- | --- |
| DIMM3 | 16 GB | DDR4 | HMA82GS6DJR8N-VK | 2667 MT/s | 64 bits data / 64 bits total |
| DIMM1 | 16 GB | DDR4 | HMA82GS6JJR8N-VK | 2667 MT/s | 64 bits data / 64 bits total |

### PCI devices and controllers

| PCI address | Device | Subsystem | Driver |
| --- | --- | --- | --- |
| 0000:00:00.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Root Complex [1022:15d0] | Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Root Complex [1022:15d0] | — |
| 0000:00:00.2 | IOMMU [0806]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 IOMMU [1022:15d1] | Advanced Micro Devices, Inc. [AMD] Raven/Raven2 IOMMU [1022:15d1] | — |
| 0000:00:01.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Family 17h (Models 00h-1fh) PCIe Dummy Host Bridge [1022:1452] | — | — |
| 0000:00:01.2 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 PCIe GPP Bridge [6:0] [1022:15d3] | Advanced Micro Devices, Inc. [AMD] Device [1022:1453] | pcieport |
| 0000:00:01.6 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 PCIe GPP Bridge [6:0] [1022:15d3] | Advanced Micro Devices, Inc. [AMD] Device [1022:1453] | pcieport |
| 0000:00:08.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Family 17h (Models 00h-1fh) PCIe Dummy Host Bridge [1022:1452] | — | — |
| 0000:00:08.1 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Internal PCIe GPP Bridge 0 to Bus A [1022:15db] | Advanced Micro Devices, Inc. [AMD] Device [1022:0000] | pcieport |
| 0000:00:08.2 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Internal PCIe GPP Bridge 0 to Bus B [1022:15dc] | Advanced Micro Devices, Inc. [AMD] Device [1022:0000] | pcieport |
| 0000:00:14.0 | SMBus [0c05]: Advanced Micro Devices, Inc. [AMD] FCH SMBus Controller [1022:790b] (rev 61) | Hewlett-Packard Company Device [103c:83e9] | — |
| 0000:00:14.3 | ISA bridge [0601]: Advanced Micro Devices, Inc. [AMD] FCH LPC Bridge [1022:790e] (rev 51) | Hewlett-Packard Company Device [103c:83e9] | — |
| 0000:00:18.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Device 24: Function 0 [1022:15e8] | — | — |
| 0000:00:18.1 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Device 24: Function 1 [1022:15e9] | — | — |
| 0000:00:18.2 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Device 24: Function 2 [1022:15ea] | — | — |
| 0000:00:18.3 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Device 24: Function 3 [1022:15eb] | — | k10temp |
| 0000:00:18.4 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Device 24: Function 4 [1022:15ec] | — | — |
| 0000:00:18.5 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Device 24: Function 5 [1022:15ed] | — | — |
| 0000:00:18.6 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Device 24: Function 6 [1022:15ee] | — | — |
| 0000:00:18.7 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Raven/Raven2 Device 24: Function 7 [1022:15ef] | — | — |
| 0000:01:00.0 | USB controller [0c03]: Advanced Micro Devices, Inc. [AMD] 300 Series Chipset USB 3.1 xHCI Controller [1022:43bb] (rev 02) | Hewlett-Packard Company Device [103c:83e9] | xhci_hcd |
| 0000:01:00.1 | SATA controller [0106]: Advanced Micro Devices, Inc. [AMD] 300 Series Chipset SATA Controller [1022:43b7] (rev 02) | Hewlett-Packard Company Device [103c:83e9] | ahci |
| 0000:01:00.2 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Device [1022:43b2] (rev 02) | Hewlett-Packard Company Device [103c:83e9] | pcieport |
| 0000:02:00.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] 300 Series Chipset PCIe Port [1022:43b4] (rev 02) | Hewlett-Packard Company Device [103c:83e9] | pcieport |
| 0000:02:01.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] 300 Series Chipset PCIe Port [1022:43b4] (rev 02) | Hewlett-Packard Company Device [103c:83e9] | pcieport |
| 0000:02:04.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] 300 Series Chipset PCIe Port [1022:43b4] (rev 02) | Hewlett-Packard Company Device [103c:83e9] | pcieport |
| 0000:02:05.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] 300 Series Chipset PCIe Port [1022:43b4] (rev 02) | ASMedia Technology Inc. Device [1b21:3306] | pcieport |
| 0000:02:06.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] 300 Series Chipset PCIe Port [1022:43b4] (rev 02) | ASMedia Technology Inc. Device [1b21:3306] | pcieport |
| 0000:02:07.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] 300 Series Chipset PCIe Port [1022:43b4] (rev 02) | ASMedia Technology Inc. Device [1b21:3306] | pcieport |
| 0000:05:00.0 | Ethernet controller [0200]: Realtek Semiconductor Co., Ltd. RTL8111/8168/8211/8411 PCI Express Gigabit Ethernet Controller [10ec:8168] (rev 0e) | Hewlett-Packard Company Device [103c:8464] | r8169 |
| 0000:05:00.1 | Serial controller [0700]: Realtek Semiconductor Co., Ltd. RTL8111xP UART #1 [10ec:816a] (rev 0e) | Hewlett-Packard Company Device [103c:8464] | serial |
| 0000:05:00.2 | Serial controller [0700]: Realtek Semiconductor Co., Ltd. RTL8111xP UART #2 [10ec:816b] (rev 0e) | Hewlett-Packard Company Device [103c:8464] | serial |
| 0000:05:00.3 | IPMI Interface [0c07]: Realtek Semiconductor Co., Ltd. RTL8111xP IPMI interface [10ec:816c] (rev 0e) | Hewlett-Packard Company Device [103c:8464] | — |
| 0000:05:00.4 | USB controller [0c03]: Realtek Semiconductor Co., Ltd. RTL811x EHCI host controller [10ec:816d] (rev 0e) | Hewlett-Packard Company Device [103c:8464] | ehci-pci |
| 0000:06:00.0 | Network controller [0280]: Intel Corporation Wi-Fi 5(802.11ac) Wireless-AC 9x6x [Thunder Peak] [8086:2526] (rev 29) | Intel Corporation Dual Band Wi-Fi 5 Wireless-AC 9260 160MHz 2x2 [8086:0014] | iwlwifi |
| 0000:09:00.0 | Non-Volatile memory controller [0108]: Sandisk Corp WD PC SN5000S M.2 2280 NVMe SSD (DRAM-less) [15b7:5036] | Sandisk Corp WD PC SN5000S M.2 2280 NVMe SSD (DRAM-less) [15b7:5036] | nvme |
| 0000:0a:00.0 | VGA compatible controller [0300]: Advanced Micro Devices, Inc. [AMD/ATI] Raven Ridge [Radeon Vega Series / Radeon Vega Mobile Series] [1002:15dd] (rev d6) | Hewlett-Packard Company Device [103c:83e9] | amdgpu |
| 0000:0a:00.1 | Audio device [0403]: Advanced Micro Devices, Inc. [AMD/ATI] Raven/Raven2/Fenghuang HDMI/DP Audio Controller [1002:15de] | Hewlett-Packard Company Device [103c:83e9] | snd_hda_intel |
| 0000:0a:00.2 | Encryption controller [1080]: Advanced Micro Devices, Inc. [AMD] Family 17h (Models 10h-1fh) Platform Security Processor [1022:15df] | Hewlett-Packard Company Device [103c:83e9] | ccp |
| 0000:0a:00.3 | USB controller [0c03]: Advanced Micro Devices, Inc. [AMD] Raven USB 3.1 [1022:15e0] | Hewlett-Packard Company Device [103c:83e9] | xhci_hcd |
| 0000:0a:00.4 | USB controller [0c03]: Advanced Micro Devices, Inc. [AMD] Raven USB 3.1 [1022:15e1] | Hewlett-Packard Company Device [103c:83e9] | xhci_hcd |
| 0000:0a:00.6 | Audio device [0403]: Advanced Micro Devices, Inc. [AMD] Family 17h/19h/1ah HD Audio Controller [1022:15e3] | Hewlett-Packard Company Device [103c:83e9] | snd_hda_intel |
| 0000:0b:00.0 | SATA controller [0106]: Advanced Micro Devices, Inc. [AMD] FCH SATA Controller [AHCI mode] [1022:7901] (rev 61) | Hewlett-Packard Company Device [103c:83e9] | ahci |

### Physical disks and health

| Device | Model | Vendor | Capacity (bytes) | Bus | SMART / wear / errors |
| --- | --- | --- | --- | --- | --- |
| sda | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdb | VIRTUAL-DISK | IET      | 1073741824 | iscsi | passed=True; smartctl_exit_code=4 |
| sdd | VIRTUAL-DISK | IET      | 1073741824 | iscsi | passed=True; smartctl_exit_code=4 |
| sde | VIRTUAL-DISK | IET      | 10754195456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdf | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdg | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdh | VIRTUAL-DISK | IET      | 12884901888 | iscsi | passed=True; smartctl_exit_code=4 |
| sdi | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdj | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdk | VIRTUAL-DISK | IET      | 1073741824 | iscsi | passed=True; smartctl_exit_code=4 |
| sdl | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdm | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdn | VIRTUAL-DISK | IET      | 1073741824 | iscsi | passed=True; smartctl_exit_code=4 |
| sdo | VIRTUAL-DISK | IET      | 10737418240 | iscsi | passed=True; smartctl_exit_code=4 |
| sdp | VIRTUAL-DISK | IET      | 10737418240 | iscsi | passed=True; smartctl_exit_code=4 |
| sdq | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdr | VIRTUAL-DISK | IET      | 1073741824 | iscsi | passed=True; smartctl_exit_code=4 |
| sds | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdt | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdu | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdv | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdw | VIRTUAL-DISK | IET      | 5385486336 | iscsi | passed=True; smartctl_exit_code=4 |
| sdx | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdy | VIRTUAL-DISK | IET      | 2164260864 | iscsi | passed=True; smartctl_exit_code=4 |
| sdz | VIRTUAL-DISK | IET      | 19327352832 | iscsi | passed=True; smartctl_exit_code=4 |
| nvme0n1 | WD Green SN3000 500GB | — | 500107862016 | nvme | passed=True; power_on_hours=348; percentage_used=4; media_errors=0; critical_warning=0 |

Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.

## proxmox3.localdomain.bnowakowski.pl

**Type:** Physical or virtualization not detected; **collected:** 2026-12-18T19:38:53+00:00; **privileged scan:** yes.

### System and processor

| Component | Reported detail |
| --- | --- |
| System | HP HP EliteDesk 800 G5 Desktop Mini |
| Motherboard | HP 8594 KBC Version 08.09.21 |
| CPU | Intel(R) Core(TM) i7-9700 CPU @ 3.00GHz |
| CPU topology | 1 socket(s), 8 cores/socket, 1 threads/core |
| BIOS | HP R21 Ver. 02.22.00; date 12/31/2024 |
| Chassis | HP; Mini Tower |
| Power supply | NULL High Efficiency Unknown |

### Memory

| Slot | Capacity | Type | Part number | Configured speed | Width |
| --- | --- | --- | --- | --- | --- |
| DIMM1 | 16 GB | DDR4 | BRBN2G416G16C2666 | 2667 MT/s | 64 bits data / 64 bits total |
| DIMM3 | 16 GB | DDR4 | BRBN2G416G16C2666 | 2667 MT/s | 64 bits data / 64 bits total |

### PCI devices and controllers

| PCI address | Device | Subsystem | Driver |
| --- | --- | --- | --- |
| 0000:00:00.0 | Host bridge [0600]: Intel Corporation 8th/9th Gen Core 8-core Desktop Processor Host Bridge/DRAM Registers [Coffee Lake S] [8086:3e30] (rev 0d) | Hewlett-Packard Company Device [103c:8594] | skl_uncore |
| 0000:00:02.0 | VGA compatible controller [0300]: Intel Corporation CoffeeLake-S GT2 [UHD Graphics 630] [8086:3e98] (rev 02) | Hewlett-Packard Company Device [103c:8594] | i915 |
| 0000:00:12.0 | Signal processing controller [1180]: Intel Corporation Cannon Lake PCH Thermal Controller [8086:a379] (rev 10) | Hewlett-Packard Company Device [103c:8594] | intel_pch_thermal |
| 0000:00:14.0 | USB controller [0c03]: Intel Corporation Cannon Lake PCH USB 3.1 xHCI Host Controller [8086:a36d] (rev 10) | Hewlett-Packard Company Device [103c:8594] | xhci_hcd |
| 0000:00:14.2 | RAM memory [0500]: Intel Corporation Cannon Lake PCH Shared SRAM [8086:a36f] (rev 10) | Hewlett-Packard Company Device [103c:8594] | — |
| 0000:00:16.0 | Communication controller [0780]: Intel Corporation Cannon Lake PCH HECI Controller [8086:a360] (rev 10) | Hewlett-Packard Company Device [103c:8594] | mei_me |
| 0000:00:16.3 | Serial controller [0700]: Intel Corporation Cannon Lake PCH Active Management Technology - SOL [8086:a363] (rev 10) | Hewlett-Packard Company Device [103c:8594] | serial |
| 0000:00:17.0 | SATA controller [0106]: Intel Corporation Cannon Lake PCH SATA AHCI Controller [8086:a352] (rev 10) | Hewlett-Packard Company Device [103c:8594] | ahci |
| 0000:00:1b.0 | PCI bridge [0604]: Intel Corporation Cannon Lake PCH PCI Express Root Port #21 [8086:a32c] (rev f0) | Hewlett-Packard Company Device [103c:8594] | pcieport |
| 0000:00:1c.0 | PCI bridge [0604]: Intel Corporation Cannon Lake PCH PCI Express Root Port #8 [8086:a33f] (rev f0) | Hewlett-Packard Company Device [103c:8594] | pcieport |
| 0000:00:1f.0 | ISA bridge [0601]: Intel Corporation Q370 Chipset LPC/eSPI Controller [8086:a306] (rev 10) | Hewlett-Packard Company Device [103c:8594] | — |
| 0000:00:1f.3 | Audio device [0403]: Intel Corporation Cannon Lake PCH cAVS [8086:a348] (rev 10) | Hewlett-Packard Company Device [103c:8594] | snd_hda_intel |
| 0000:00:1f.4 | SMBus [0c05]: Intel Corporation Cannon Lake PCH SMBus Controller [8086:a323] (rev 10) | Hewlett-Packard Company Device [103c:8594] | i801_smbus |
| 0000:00:1f.5 | Serial bus controller [0c80]: Intel Corporation Cannon Lake PCH SPI Controller [8086:a324] (rev 10) | Hewlett-Packard Company Device [103c:8594] | intel-spi |
| 0000:00:1f.6 | Ethernet controller [0200]: Intel Corporation Ethernet Connection (7) I219-LM [8086:15bb] (rev 10) | Hewlett-Packard Company Device [103c:8595] | e1000e |
| 0000:01:00.0 | Non-Volatile memory controller [0108]: Phison Electronics Corporation PS5015-E15 PCIe3 NVMe Controller (DRAM-less) [1987:5015] (rev 01) | Phison Electronics Corporation PS5015-E15 PCIe3 NVMe Controller (DRAM-less) [1987:5015] | nvme |
| 0000:02:00.0 | Network controller [0280]: Intel Corporation Wi-Fi 6 AX200 [8086:2723] (rev 1a) | Intel Corporation Device [8086:0080] | iwlwifi |

### Physical disks and health

| Device | Model | Vendor | Capacity (bytes) | Bus | SMART / wear / errors |
| --- | --- | --- | --- | --- | --- |
| sda | VIRTUAL-DISK | IET      | 1073741824 | iscsi | passed=True; smartctl_exit_code=4 |
| sdb | VIRTUAL-DISK | IET      | 1073741824 | iscsi | passed=True; smartctl_exit_code=4 |
| sdc | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdd | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sde | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdf | VIRTUAL-DISK | IET      | 30064771072 | iscsi | passed=True; smartctl_exit_code=4 |
| sdg | VIRTUAL-DISK | IET      | 1073741824 | iscsi | passed=True; smartctl_exit_code=4 |
| sdh | VIRTUAL-DISK | IET      | 1073741824 | iscsi | passed=True; smartctl_exit_code=4 |
| sdi | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdj | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdk | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdl | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdm | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdn | VIRTUAL-DISK | IET      | 4294967296 | iscsi | passed=True; smartctl_exit_code=4 |
| sdo | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdp | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdq | VIRTUAL-DISK | IET      | 536870912 | iscsi | passed=True; smartctl_exit_code=4 |
| sdr | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sds | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdt | VIRTUAL-DISK | IET      | 10485760 | iscsi | passed=True; smartctl_exit_code=4 |
| sdu | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdv | VIRTUAL-DISK | IET      | 268435456 | iscsi | passed=True; smartctl_exit_code=4 |
| sdw | VIRTUAL-DISK | IET      | 1073741824 | iscsi | passed=True; smartctl_exit_code=4 |
| nvme0n1 | Apacer AS2280P4 512GB | — | 512110190592 | nvme | passed=True; power_on_hours=21497; percentage_used=54; media_errors=0; critical_warning=0 |

Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.

## proxmox4.localdomain.bnowakowski.pl

**Type:** Physical or virtualization not detected; **collected:** 2026-12-18T19:38:53+00:00; **privileged scan:** yes.

### System and processor

| Component | Reported detail |
| --- | --- |
| System | HP HP EliteDesk 805 G6 Desktop Mini PC |
| Motherboard | HP 872C KBC Version 09.A3.00 |
| CPU | AMD Ryzen 5 PRO 4650G with Radeon Graphics |
| CPU topology | 1 socket(s), 6 cores/socket, 2 threads/core |
| BIOS | HP S29 Ver. 02.11.00; date 12/20/2022 |
| Chassis | HP; Mini PC |
| Power supply | High Efficiency Unknown |

### Memory

| Slot | Capacity | Type | Part number | Configured speed | Width |
| --- | --- | --- | --- | --- | --- |
| DIMM1 | 16 GB | DDR4 | GR2666S464L19/16G | 2667 MT/s | 64 bits data / 64 bits total |
| DIMM3 | 16 GB | DDR4 | GR2666S464L19/16G | 2667 MT/s | 64 bits data / 64 bits total |

### PCI devices and controllers

| PCI address | Device | Subsystem | Driver |
| --- | --- | --- | --- |
| 0000:00:00.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne Root Complex [1022:1630] | Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne Root Complex [1022:1630] | — |
| 0000:00:00.2 | IOMMU [0806]: Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne IOMMU [1022:1631] | Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne IOMMU [1022:1631] | — |
| 0000:00:01.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir PCIe Dummy Host Bridge [1022:1632] | — | — |
| 0000:00:02.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir PCIe Dummy Host Bridge [1022:1632] | — | — |
| 0000:00:02.1 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne PCIe GPP Bridge [1022:1634] | Advanced Micro Devices, Inc. [AMD] Device [1022:1453] | pcieport |
| 0000:00:02.2 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne PCIe GPP Bridge [1022:1634] | Advanced Micro Devices, Inc. [AMD] Device [1022:1453] | pcieport |
| 0000:00:08.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir PCIe Dummy Host Bridge [1022:1632] | — | — |
| 0000:00:08.1 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] Renoir Internal PCIe GPP Bridge to Bus [1022:1635] | Advanced Micro Devices, Inc. [AMD] Renoir Internal PCIe GPP Bridge to Bus [1022:1635] | pcieport |
| 0000:00:14.0 | SMBus [0c05]: Advanced Micro Devices, Inc. [AMD] FCH SMBus Controller [1022:790b] (rev 51) | Hewlett-Packard Company Device [103c:872c] | — |
| 0000:00:14.3 | ISA bridge [0601]: Advanced Micro Devices, Inc. [AMD] FCH LPC Bridge [1022:790e] (rev 51) | Hewlett-Packard Company Device [103c:872c] | — |
| 0000:00:18.0 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 0 [1022:1448] | — | — |
| 0000:00:18.1 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 1 [1022:1449] | — | — |
| 0000:00:18.2 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 2 [1022:144a] | — | — |
| 0000:00:18.3 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 3 [1022:144b] | — | k10temp |
| 0000:00:18.4 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 4 [1022:144c] | — | — |
| 0000:00:18.5 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 5 [1022:144d] | — | — |
| 0000:00:18.6 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 6 [1022:144e] | — | — |
| 0000:00:18.7 | Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Renoir Device 24: Function 7 [1022:144f] | — | — |
| 0000:01:00.0 | USB controller [0c03]: Advanced Micro Devices, Inc. [AMD] Device [1022:43ef] | Hewlett-Packard Company Device [103c:872c] | xhci_hcd |
| 0000:01:00.1 | SATA controller [0106]: Advanced Micro Devices, Inc. [AMD] 500 Series Chipset SATA Controller [1022:43eb] | Hewlett-Packard Company Device [103c:872c] | ahci |
| 0000:01:00.2 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] 500 Series Chipset Switch Upstream Port [1022:43e9] | Hewlett-Packard Company Device [103c:872c] | pcieport |
| 0000:02:09.0 | PCI bridge [0604]: Advanced Micro Devices, Inc. [AMD] 500 Series Chipset Switch Downstream Port [1022:43ea] | ASMedia Technology Inc. Device [1b21:3308] | pcieport |
| 0000:03:00.0 | Unassigned class [ff00]: Realtek Semiconductor Co., Ltd. Realtek RealManage BMC [10ec:816e] (rev 1a) | Realtek Semiconductor Co., Ltd. Device [10ec:8168] | — |
| 0000:03:00.1 | Ethernet controller [0200]: Realtek Semiconductor Co., Ltd. RTL8111/8168/8211/8411 PCI Express Gigabit Ethernet Controller [10ec:8168] (rev 29) | Hewlett-Packard Company Device [103c:872c] | r8169 |
| 0000:03:00.2 | Serial controller [0700]: Realtek Semiconductor Co., Ltd. RTL8111xP UART #1 [10ec:816a] (rev 1a) | Realtek Semiconductor Co., Ltd. Device [10ec:8168] | serial |
| 0000:03:00.4 | USB controller [0c03]: Realtek Semiconductor Co., Ltd. RTL811x EHCI host controller [10ec:816d] (rev 1a) | Realtek Semiconductor Co., Ltd. Device [10ec:8168] | ehci-pci |
| 0000:03:00.7 | IPMI Interface [0c07]: Realtek Semiconductor Co., Ltd. RTL8111xP IPMI interface [10ec:816c] (rev 1a) | Realtek Semiconductor Co., Ltd. Device [10ec:8168] | — |
| 0000:04:00.0 | Non-Volatile memory controller [0108]: ADATA Technology Co., Ltd. LEGEND 710 NVMe SSD (DRAM-less) [1cc1:623a] (rev 01) | ADATA Technology Co., Ltd. LEGEND 710 NVMe SSD (DRAM-less) [1cc1:623a] | nvme |
| 0000:05:00.0 | VGA compatible controller [0300]: Advanced Micro Devices, Inc. [AMD/ATI] Renoir [Radeon Vega Series / Radeon Vega Mobile Series] [1002:1636] (rev d9) | Hewlett-Packard Company Device [103c:872c] | — |
| 0000:05:00.1 | Audio device [0403]: Advanced Micro Devices, Inc. [AMD/ATI] Renoir Radeon High Definition Audio Controller [1002:1637] | Hewlett-Packard Company Device [103c:872c] | — |
| 0000:05:00.2 | Encryption controller [1080]: Advanced Micro Devices, Inc. [AMD] Family 17h (Models 10h-1fh) Platform Security Processor [1022:15df] | Hewlett-Packard Company Device [103c:872c] | ccp |
| 0000:05:00.3 | USB controller [0c03]: Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne USB 3.1 [1022:1639] | Hewlett-Packard Company Device [103c:872c] | xhci_hcd |
| 0000:05:00.4 | USB controller [0c03]: Advanced Micro Devices, Inc. [AMD] Renoir/Cezanne USB 3.1 [1022:1639] | Hewlett-Packard Company Device [103c:872c] | xhci_hcd |

### Physical disks and health

| Device | Model | Vendor | Capacity (bytes) | Bus | SMART / wear / errors |
| --- | --- | --- | --- | --- | --- |
| nvme0n1 | ADATA LEGEND 710 | — | 512110190592 | nvme | passed=True; power_on_hours=7133; percentage_used=52; media_errors=0; critical_warning=0 |

Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.

## proxmox5.localdomain.bnowakowski.pl

**Type:** Physical or virtualization not detected; **collected:** 2026-12-18T19:38:54+00:00; **privileged scan:** yes.

### System and processor

| Component | Reported detail |
| --- | --- |
| System | HP HP EliteDesk 800 G6 Desktop Mini PC |
| Motherboard | HP 8711 KBC Version 09.08.26 |
| CPU | Intel(R) Core(TM) i9-10900T CPU @ 1.90GHz |
| CPU topology | 1 socket(s), 10 cores/socket, 2 threads/core |
| BIOS | HP S21 Ver. 02.24.00; date 11/14/2025 |
| Chassis | HP; Mini PC |
| Power supply | NULL High Efficiency Unknown |

### Memory

| Slot | Capacity | Type | Part number | Configured speed | Width |
| --- | --- | --- | --- | --- | --- |
| DIMM1 | 16 GB | DDR4 | HP32D4S2S8ME-16 | 2933 MT/s | 64 bits data / 64 bits total |
| DIMM3 | 16 GB | DDR4 | HP32D4S2S8ME-16 | 2933 MT/s | 64 bits data / 64 bits total |

### PCI devices and controllers

| PCI address | Device | Subsystem | Driver |
| --- | --- | --- | --- |
| 0000:00:00.0 | Host bridge [0600]: Intel Corporation Comet Lake-S 6c Host Bridge/DRAM Controller [8086:9b33] (rev 05) | Hewlett-Packard Company Device [103c:8711] | skl_uncore |
| 0000:00:02.0 | VGA compatible controller [0300]: Intel Corporation CometLake-S GT2 [UHD Graphics 630] [8086:9bc5] (rev 05) | Hewlett-Packard Company Device [103c:8711] | i915 |
| 0000:00:12.0 | Signal processing controller [1180]: Intel Corporation Comet Lake PCH Thermal Controller [8086:06f9] | Hewlett-Packard Company Device [103c:8711] | intel_pch_thermal |
| 0000:00:14.0 | USB controller [0c03]: Intel Corporation Comet Lake USB 3.1 xHCI Host Controller [8086:06ed] | Hewlett-Packard Company Device [103c:8711] | xhci_hcd |
| 0000:00:14.2 | RAM memory [0500]: Intel Corporation Comet Lake PCH Shared SRAM [8086:06ef] | Hewlett-Packard Company Device [103c:8711] | — |
| 0000:00:14.3 | Network controller [0280]: Intel Corporation Comet Lake PCH CNVi WiFi [8086:06f0] | Intel Corporation Device [8086:0070] | iwlwifi |
| 0000:00:16.0 | Communication controller [0780]: Intel Corporation Comet Lake HECI Controller [8086:06e0] | Hewlett-Packard Company Device [103c:8711] | mei_me |
| 0000:00:16.3 | Serial controller [0700]: Intel Corporation Comet Lake Keyboard and Text (KT) Redirection [8086:06e3] | Hewlett-Packard Company Device [103c:8711] | serial |
| 0000:00:17.0 | SATA controller [0106]: Intel Corporation Comet Lake SATA AHCI Controller [8086:06d2] | Hewlett-Packard Company Device [103c:8711] | ahci |
| 0000:00:1b.0 | PCI bridge [0604]: Intel Corporation Comet Lake PCI Express Root Port #21 [8086:06ac] (rev f0) | Hewlett-Packard Company Device [103c:8711] | pcieport |
| 0000:00:1f.0 | ISA bridge [0601]: Intel Corporation Q470 Chipset LPC/eSPI Controller [8086:0687] | Hewlett-Packard Company Device [103c:8711] | — |
| 0000:00:1f.3 | Audio device [0403]: Intel Corporation Comet Lake PCH cAVS [8086:06c8] | Hewlett-Packard Company Device [103c:8711] | snd_hda_intel |
| 0000:00:1f.4 | SMBus [0c05]: Intel Corporation Comet Lake PCH SMBus Controller [8086:06a3] | Hewlett-Packard Company Device [103c:8711] | i801_smbus |
| 0000:00:1f.5 | Serial bus controller [0c80]: Intel Corporation Comet Lake PCH SPI Controller [8086:06a4] | Hewlett-Packard Company Device [103c:8711] | intel-spi |
| 0000:00:1f.6 | Ethernet controller [0200]: Intel Corporation Ethernet Connection (11) I219-LM [8086:0d4c] | Hewlett-Packard Company Device [103c:870f] | e1000e |
| 0000:01:00.0 | Non-Volatile memory controller [0108]: Intel Corporation SSD 660P Series [8086:f1a8] (rev 03) | Intel Corporation Device [8086:390d] | nvme |

### Physical disks and health

| Device | Model | Vendor | Capacity (bytes) | Bus | SMART / wear / errors |
| --- | --- | --- | --- | --- | --- |
| nvme0n1 | INTEL SSDPEKNW512G8H | — | 512110190592 | nvme | passed=True; power_on_hours=11521; percentage_used=15; media_errors=0; critical_warning=0 |

Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.

## transmission.localdomain.bnowakowski.pl

**Type:** Virtual machine (kvm); **collected:** 2026-12-18T19:38:53+00:00; **privileged scan:** yes.

The system reports virtual hardware. Its CPU, disks and PCI devices may be assigned by a hypervisor; confirm the physical host before selling them.

### System and processor

| Component | Reported detail |
| --- | --- |
| System | QEMU Standard PC (Q35 + ICH9, 2009) |
| Motherboard | — |
| CPU | Intel(R) Core(TM) i9-10900T CPU @ 1.90GHz |
| CPU topology | 1 socket(s), 4 cores/socket, 1 threads/core |
| BIOS | Proxmox distribution of EDK II 4.2026.08-1; date 08/26/2026 |
| Chassis | QEMU; Other |
| Power supply | Not reported |

### Memory

| Slot | Capacity | Type | Part number | Configured speed | Width |
| --- | --- | --- | --- | --- | --- |
| DIMM 0 | 8000 MB | RAM | Not Specified | Unknown | Unknown data / Unknown total |

### PCI devices and controllers

| PCI address | Device | Subsystem | Driver |
| --- | --- | --- | --- |
| 0000:00:00.0 | Host bridge [0600]: Intel Corporation 82G33/G31/P35/P31 Express DRAM Controller [8086:29c0] | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | — |
| 0000:00:01.0 | VGA compatible controller [0300]: Device [1234:1111] (rev 02) | Red Hat, Inc. Device [1af4:1100] | bochs-drm |
| 0000:00:1a.0 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #4 [8086:2937] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1a.1 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #5 [8086:2938] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1a.2 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #6 [8086:2939] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1a.7 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB2 EHCI Controller #2 [8086:293c] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | ehci-pci |
| 0000:00:1b.0 | Audio device [0403]: Intel Corporation 82801I (ICH9 Family) HD Audio Controller [8086:293e] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | snd_hda_intel |
| 0000:00:1c.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. QEMU PCIe Root port [1b36:0000] | pcieport |
| 0000:00:1c.1 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. QEMU PCIe Root port [1b36:0000] | pcieport |
| 0000:00:1c.2 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. QEMU PCIe Root port [1b36:0000] | pcieport |
| 0000:00:1c.3 | PCI bridge [0604]: Red Hat, Inc. QEMU PCIe Root port [1b36:000c] | Red Hat, Inc. QEMU PCIe Root port [1b36:0000] | pcieport |
| 0000:00:1d.0 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #1 [8086:2934] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1d.1 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #2 [8086:2935] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1d.2 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB UHCI Controller #3 [8086:2936] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | uhci_hcd |
| 0000:00:1d.7 | USB controller [0c03]: Intel Corporation 82801I (ICH9 Family) USB2 EHCI Controller #1 [8086:293a] (rev 03) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | ehci-pci |
| 0000:00:1e.0 | PCI bridge [0604]: Intel Corporation 82801 PCI Bridge [8086:244e] (rev 92) | — | — |
| 0000:00:1f.0 | ISA bridge [0601]: Intel Corporation 82801IB (ICH9) LPC Interface Controller [8086:2918] (rev 02) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | lpc_ich |
| 0000:00:1f.2 | SATA controller [0106]: Intel Corporation 82801IR/IO/IH (ICH9R/DO/DH) 6 port SATA Controller [AHCI mode] [8086:2922] (rev 02) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | ahci |
| 0000:00:1f.3 | SMBus [0c05]: Intel Corporation 82801I (ICH9 Family) SMBus Controller [8086:2930] (rev 02) | Red Hat, Inc. QEMU Virtual Machine [1af4:1100] | i801_smbus |
| 0000:05:01.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:05:02.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:05:03.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:05:04.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:06:12.0 | Ethernet controller [0200]: Red Hat, Inc. Virtio network device [1af4:1000] | Red Hat, Inc. Virtio network device [1af4:0001] | virtio-pci |
| 0000:07:1c.0 | PCI bridge [0604]: Red Hat, Inc. QEMU PCI-PCI bridge [1b36:0001] | — | — |
| 0000:0a:01.0 | SCSI storage controller [0100]: Red Hat, Inc. Virtio SCSI [1af4:1004] | Red Hat, Inc. Virtio SCSI [1af4:0008] | virtio-pci |

### Physical disks and health

| Device | Model | Vendor | Capacity (bytes) | Bus | SMART / wear / errors |
| --- | --- | --- | --- | --- | --- |
| sda | QEMU HARDDISK | QEMU     | 17179869184 | — | SMART unavailable |

Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.

## localhost

**Type:** Physical or virtualization not detected; **collected:** 2026-12-18T19:39:07+00:00; **privileged scan:** yes.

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
| sdb | TOSHIBA MG04ACA400NY | ATA      | 4000787030016 | sas | passed=True; power_on_hours=38098; reallocated_sector_ct=0; offline_uncorrectable=0 |
| sdc | HGST HDN726040ALE614 | ATA      | 4000787030016 | sas | passed=True; power_on_hours=61307; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0; smartctl_exit_code=64 |
| sdd | HGST HDN726040ALE614 | ATA      | 4000787030016 | sas | passed=True; power_on_hours=65052; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0 |
| sde | ST8000NE001 | ATA      | 8001563222016 | sas | passed=True; power_on_hours=14971; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0 |
| sdf | HGST HDN726040ALE614 | ATA      | 4000787030016 | sas | passed=True; power_on_hours=64790; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0; smartctl_exit_code=64 |
| sdg | ST8000NM012A-2KE131 | ATA      | 8001563222016 | sata | passed=True; power_on_hours=15454; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0 |
| sdh | SSDPR-CX400-256-G2 | ATA      | 256060514304 | sata | passed=True; power_on_hours=13990; reallocated_sector_ct=0; wear_leveling_count=12211829; current_pending_sector=0; offline_uncorrectable=0 |
| sdi | ST8000NM012A-2KE131 | ATA      | 8001563222016 | sata | passed=True; power_on_hours=15183; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0; smartctl_exit_code=32 |
| sdj | Samsung SSD 750 EVO 250GB | ATA      | 250059350016 | sata | passed=True; power_on_hours=45474; reallocated_sector_ct=0; wear_leveling_count=1316 |
| sdk | ST8000NM017B-2TJ103 | ATA      | 8001563222016 | sas | passed=True; power_on_hours=14972; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0 |
| sdl | ST8000NM012A-2KE131 | ATA      | 8001563222016 | sas | passed=True; power_on_hours=8613; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0; smartctl_exit_code=32 |
| sdm | HGST HDN726040ALE614 | ATA      | 4000787030016 | sas | passed=True; power_on_hours=44214; reallocated_sector_ct=0; current_pending_sector=0; offline_uncorrectable=0; smartctl_exit_code=64 |

Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.

## aeonus.localdomain.bnowakowski.pl

**Type:** Physical or virtualization not detected; **collected:** 2026-12-18T19:40:51+00:00; **privileged scan:** yes.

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
| sda | ST31000333AS | ATA      | 1000204886016 | sata | passed=True; power_on_hours=54025; reallocated_sector_ct=91; current_pending_sector=0; offline_uncorrectable=0; smartctl_exit_code=32 |
| sdb | SAMSUNG SSD PM871 2.5 7mm 128GB | ATA      | 128035676160 | sata | passed=False; reallocated_sector_ct=0; wear_leveling_count=2267; smartctl_exit_code=24 |
| sdc | SAMSUNG MZ7LN256HCHP-00000 | ATA      | 256060514304 | sata | passed=True; power_on_hours=35229; reallocated_sector_ct=0; wear_leveling_count=190 |
| nvme0n1 | Lexar SSD NM710 1TB | — | 1000204886016 | nvme | passed=True; power_on_hours=784; percentage_used=0; media_errors=0; critical_warning=0 |

Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.
