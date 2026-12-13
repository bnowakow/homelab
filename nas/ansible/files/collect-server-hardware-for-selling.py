#!/usr/bin/env python3
"""Read-only Linux hardware inventory. Deliberately omit serials and network IDs."""

import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
from datetime import datetime, timezone


def command(argv, timeout=30):
    if not shutil.which(argv[0]):
        return None, ""
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
        return result.returncode, result.stdout
    except (OSError, subprocess.TimeoutExpired):
        return None, ""


def dmi_sections(text):
    # Keep product specifications only. Raw SMBIOS contains serials, UUIDs and asset tags.
    allowed = {
        "BIOS Information": {"Vendor", "Version", "Release Date"},
        "System Information": {"Manufacturer", "Product Name", "Version"},
        "Base Board Information": {"Manufacturer", "Product Name", "Version"},
        "Chassis Information": {"Manufacturer", "Type", "Version"},
        "Processor Information": {"Socket Designation", "Manufacturer", "Version", "Core Count", "Thread Count", "Max Speed", "Current Speed"},
        "Physical Memory Array": {"Location", "Use", "Error Correction Type", "Maximum Capacity", "Number Of Devices"},
        "Memory Device": {"Size", "Form Factor", "Locator", "Bank Locator", "Type", "Type Detail", "Speed", "Configured Memory Speed", "Manufacturer", "Part Number", "Rank", "Total Width", "Data Width"},
        "System Power Supply": {"Name", "Manufacturer", "Model Part Number", "Max Power Capacity", "Status"},
    }
    sections = []
    current = None
    for line in text.splitlines():
        if line.startswith("Handle "):
            current = None
        elif line and not line.startswith((" ", "\t", "#")):
            current = {"kind": line} if line in allowed else None
            if current is not None:
                sections.append(current)
        elif current is not None:
            match = re.match(r"^\s+([^:]+):\s*(.*)$", line)
            if match and match.group(1).strip() in allowed[current["kind"]]:
                current[match.group(1).strip()] = match.group(2).strip()
    return sections


def spd_modules(text):
    modules = []
    current = None
    for line in text.splitlines():
        if line.startswith("Decoding EEPROM: "):
            current = {"EEPROM": line.partition(": ")[2].rsplit("/", 1)[-1]}
            modules.append(current)
        elif current is not None:
            match = re.match(r"^(.+?)\s{2,}(.+)$", line)
            if match and match.group(1).strip() in {
                "Module Type", "Maximum module speed", "Size", "Ranks",
                "Primary Bus Width", "Bus Width Extension", "Module Nominal Voltage",
                "Module Manufacturer", "DRAM Manufacturer", "Manufacturing Date", "Part Number",
            }:
                current[match.group(1).strip()] = match.group(2).strip()
    return modules


def pci_devices(text):
    devices = []
    current = None
    for line in text.splitlines():
        match = re.match(r"^([0-9a-fA-F:.]+)\s+(.+)$", line)
        if match:
            current = {"address": match.group(1), "description": match.group(2)}
            devices.append(current)
        elif current is not None:
            for prefix, key in (("Subsystem:", "subsystem"), ("Kernel driver in use:", "driver")):
                if line.strip().startswith(prefix):
                    current[key] = line.strip().removeprefix(prefix).strip()
    return devices


def smart_summary(device):
    rc, output = command(["smartctl", "-j", "-a", device], timeout=20)
    if not output:
        return {"available": False}
    try:
        data = json.loads(output)
    except json.JSONDecodeError:
        return {"available": False}
    has_readout = any(key in data for key in ("smart_status", "power_on_time", "ata_smart_attributes", "nvme_smart_health_information_log"))
    if not has_readout:
        return {"available": False}
    summary = {"available": True}
    if "passed" in data.get("smart_status", {}):
        summary["passed"] = data["smart_status"]["passed"]
    hours = data.get("power_on_time", {}).get("hours")
    if hours is not None:
        summary["power_on_hours"] = hours
    nvme = data.get("nvme_smart_health_information_log", {})
    for source, target in (("percentage_used", "percentage_used"),
                           ("media_errors", "media_errors"),
                           ("critical_warning", "critical_warning")):
        if source in nvme:
            summary[target] = nvme[source]
    for entry in data.get("ata_smart_attributes", {}).get("table", []):
        name = entry.get("name", "").lower()
        if name in {"reallocated_sector_ct", "current_pending_sector", "offline_uncorrectable", "wear_leveling_count"}:
            summary[name] = entry.get("raw", {}).get("value")
    if rc not in (0, None):
        summary["smartctl_exit_code"] = rc
    return summary


def main():
    dmi_rc, dmi_text = command(["dmidecode", "-t", "0", "-t", "1", "-t", "2", "-t", "3",
                                "-t", "4", "-t", "16", "-t", "17", "-t", "39"])
    _, cpu_text = command(["lscpu"])
    cpu = {}
    for line in cpu_text.splitlines():
        key, sep, value = line.partition(":")
        if sep and key.strip() in {"Model name", "Socket(s)", "Core(s) per socket", "Thread(s) per core"}:
            cpu[key.strip()] = value.strip()
    _, spd_text = command(["decode-dimms"], timeout=30)
    _, pci_text = command(["lspci", "-D", "-nnk"])
    _, disk_text = command(["lsblk", "-J", "-b", "-d", "-o",
                             "NAME,TYPE,SIZE,MODEL,VENDOR,TRAN,ROTA,RM"])
    try:
        disks = json.loads(disk_text).get("blockdevices", [])
    except (ValueError, TypeError):
        disks = []
    for disk in disks:
        if disk.get("type") == "disk" and disk.get("name", "").startswith(("sd", "nvme")):
            disk["smart"] = smart_summary("/dev/" + disk["name"])
    _, virt = command(["systemd-detect-virt"])
    sysfs = {}
    for field in ("sys_vendor", "product_name", "board_vendor", "board_name", "board_version",
                  "chassis_vendor", "chassis_type", "bios_vendor", "bios_version", "bios_date"):
        try:
            sysfs[field] = (Path("/sys/class/dmi/id") / field).read_text().strip()
        except OSError:
            pass
    edac = {}
    for mc in Path("/sys/devices/system/edac/mc").glob("mc*"):
        try:
            edac[mc.name] = {"size_mb": (mc / "size_mb").read_text().strip()}
        except OSError:
            pass
    output = {
        "schema": 1,
        "collected_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hostname": socket.gethostname(),
        "virtualization": virt.strip() or "none",
        "privileged": os.geteuid() == 0,
        "dmi_available": dmi_rc == 0,
        "dmi": dmi_sections(dmi_text) if dmi_rc == 0 else [],
        "sysfs": sysfs,
        "cpu": cpu,
        "edac": edac,
        "spd": spd_modules(spd_text),
        "pci": pci_devices(pci_text),
        "disks": disks,
    }
    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()
