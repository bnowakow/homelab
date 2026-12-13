#!/usr/bin/env python3
"""Turn per-host hardware JSON into a reviewable Markdown sales inventory."""

import argparse
import json
from pathlib import Path
import re


def cell(value):
    if value is None or value == "":
        return "—"
    return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def table(headers, rows):
    result = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    result.extend("| " + " | ".join(cell(v) for v in row) + " |" for row in rows)
    return "\n".join(result)


def dmi(data, kind):
    return [entry for entry in data.get("dmi", []) if entry.get("kind") == kind]


def detail(data, kind, key, fallback=None):
    return next((entry[key] for entry in dmi(data, kind) if entry.get(key)), fallback or "—")


def report_host(host, data):
    lines = [f"## {host}", ""]
    if data is None:
        return "\n".join(lines + ["**Collection failed:** no usable hardware record was returned for this host. Retry when it is reachable.", ""])
    virtual = data.get("virtualization", "none") != "none"
    lines.append(f"**Type:** {'Virtual machine (' + data['virtualization'] + ')' if virtual else 'Physical or virtualization not detected'}; **collected:** {data.get('collected_at_utc', 'unknown')}; **privileged scan:** {'yes' if data.get('privileged') else 'no'}.")
    if virtual:
        lines.append("\nThe system reports virtual hardware. Its CPU, disks and PCI devices may be assigned by a hypervisor; confirm the physical host before selling them.")
    elif not data.get("dmi_available"):
        lines.append("\nSMBIOS was unavailable. Check motherboard, memory slots and chassis physically before listing.")
    lines += ["", "### System and processor", ""]
    sysfs = data.get("sysfs", {})
    cpu = data.get("cpu", {})
    lines.append(table(["Component", "Reported detail"], [
        ("System", " ".join(str(x) for x in [detail(data, "System Information", "Manufacturer", sysfs.get("sys_vendor")), detail(data, "System Information", "Product Name", sysfs.get("product_name"))] if x != "—")),
        ("Motherboard", " ".join(str(x) for x in [detail(data, "Base Board Information", "Manufacturer", sysfs.get("board_vendor")), detail(data, "Base Board Information", "Product Name", sysfs.get("board_name")), detail(data, "Base Board Information", "Version", sysfs.get("board_version"))] if x != "—")),
        ("CPU", cpu.get("Model name", detail(data, "Processor Information", "Version"))),
        ("CPU topology", f"{cpu.get('Socket(s)', '?')} socket(s), {cpu.get('Core(s) per socket', '?')} cores/socket, {cpu.get('Thread(s) per core', '?')} threads/core"),
        ("BIOS", f"{detail(data, 'BIOS Information', 'Vendor', sysfs.get('bios_vendor'))} {detail(data, 'BIOS Information', 'Version', sysfs.get('bios_version'))}; date {detail(data, 'BIOS Information', 'Release Date', sysfs.get('bios_date'))}"),
        ("Chassis", f"{detail(data, 'Chassis Information', 'Manufacturer', sysfs.get('chassis_vendor'))}; {detail(data, 'Chassis Information', 'Type', sysfs.get('chassis_type'))}"),
        ("Power supply", "; ".join(" ".join(str(entry.get(k, "")) for k in ("Manufacturer", "Model Part Number", "Max Power Capacity") if entry.get(k)) for entry in dmi(data, "System Power Supply")) or "Not reported"),
    ]))
    lines += ["", "### Memory", ""]
    memory = [m for m in dmi(data, "Memory Device") if m.get("Size") and m["Size"] != "No Module Installed"]
    if memory:
        lines.append(table(["Slot", "Capacity", "Type", "Part number", "Configured speed", "Width"], [
            (m.get("Locator"), m.get("Size"), m.get("Type"), m.get("Part Number"), m.get("Configured Memory Speed", m.get("Speed")), f"{m.get('Data Width', '?')} data / {m.get('Total Width', '?')} total") for m in memory
        ]))
    else:
        lines.append("SMBIOS memory slots unavailable.")
    if data.get("spd"):
        lines += ["", "SPD modules (independent module readout):", "", table(["EEPROM", "Manufacturer", "Part number", "Size", "Type", "Speed", "Ranks", "Bus width"], [
            (m.get("EEPROM"), m.get("Module Manufacturer"), m.get("Part Number"), m.get("Size"), m.get("Module Type"), m.get("Maximum module speed"), m.get("Ranks"), f"{m.get('Primary Bus Width', '?')} + {m.get('Bus Width Extension', '?')}") for m in data["spd"]
        ])]
    if data.get("edac"):
        lines += ["", "EDAC: " + ", ".join(f"{name} {value.get('size_mb', '?')} MiB" for name, value in data["edac"].items()) + "."]
    lines += ["", "### PCI devices and controllers", ""]
    pci = data.get("pci", [])
    lines.append(table(["PCI address", "Device", "Subsystem", "Driver"], [(p.get("address"), p.get("description"), p.get("subsystem"), p.get("driver")) for p in pci]) if pci else "No PCI details returned.")
    lines += ["", "### Physical disks and health", ""]
    disks = [disk for disk in data.get("disks", []) if disk.get("type") == "disk" and disk.get("name", "").startswith(("sd", "nvme"))]
    def health(disk):
        smart = disk.get("smart", {})
        if not smart.get("available"):
            return "SMART unavailable"
        return "; ".join(f"{key}={value}" for key, value in smart.items() if key != "available") or "SMART returned no summary"
    lines.append(table(["Device", "Model", "Vendor", "Capacity (bytes)", "Bus", "SMART / wear / errors"], [
        (disk.get("name"), disk.get("model"), disk.get("vendor"), disk.get("size"), disk.get("tran"), health(disk)) for disk in disks
    ]) if disks else "No physical disks returned.")
    lines += ["", "Power supply, cooling, chassis condition, cables, accessories and cosmetic condition need physical inspection when not reported above.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hosts", type=Path, required=True)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    hosts = [line.strip() for line in args.hosts.read_text().splitlines() if line.strip()]
    if not hosts or len(hosts) != len(set(hosts)):
        raise SystemExit("Host manifest is empty or contains duplicates")
    records = []
    for host in hosts:
        path = args.input_dir / (re.sub(r"[^A-Za-z0-9_.-]", "_", host) + ".json")
        if not path.is_file():
            records.append((host, None))
            continue
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            data = None
        if data is not None and (not isinstance(data, dict) or data.get("schema") != 1):
            data = None
        records.append((host, data))
    completed = sum(data is not None for _, data in records)
    content = ["# Server hardware inventory for selling", "", "Generated from live, read-only host collection. Models and capacities are system-reported; inspect the actual hardware before advertising it. Serial numbers, MAC addresses, IP addresses, UUIDs and asset tags are intentionally omitted.", "", f"**Coverage:** {completed} of {len(records)} selected hosts returned usable hardware data. Failed hosts are listed below and must be retried. A VM section describes virtual resources, not independently sellable physical parts.", "", table(["Inventory host", "Status", "Type", "Privileged scan", "Collected UTC"], [(host, "collected" if data is not None else "failed", data.get("virtualization", "unknown") if data is not None else "—", "yes" if data is not None and data.get("privileged") else "no", data.get("collected_at_utc") if data is not None else "—") for host, data in records]), ""]
    content.extend(report_host(host, data) for host, data in records)
    args.output.write_text("\n".join(content).rstrip() + "\n")


if __name__ == "__main__":
    main()
