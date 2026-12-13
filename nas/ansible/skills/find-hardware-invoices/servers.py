"""List physical servers from the private checklist for the Codex prompt."""

import json
from pathlib import Path

checklist = Path("nas/invoices/hardware-invoice-checklist.json")
data = json.loads(checklist.read_text()) if checklist.exists() else {}
hosts = set(data.get("source_inventory", {}).get("physical_machines", []))
for section in ("inventory_checklist", "hardware_parts"):
    for row in data.get(section, []):
        if row.get("machine"):
            hosts.add(row["machine"])

print(", ".join(sorted(hosts)) or "all physical servers in the inventory")
