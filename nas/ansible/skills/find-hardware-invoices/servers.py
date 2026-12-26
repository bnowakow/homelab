"""Discover servers and audit the interactive Codex invoice workflow."""

import argparse
from datetime import datetime
import json
import logging
import os
from pathlib import Path
import re
import subprocess
import tempfile

root = Path("nas/invoices")
checklist = root / "hardware-invoice-checklist.json"


def read_inventory():
    data = json.loads(checklist.read_text()) if checklist.exists() else {}
    hosts = set(data.get("source_inventory", {}).get("physical_machines", []))
    for section in ("inventory_checklist", "hardware_parts"):
        hosts.update(row["machine"] for row in data.get(section, []) if row.get("machine"))
    return data, sorted(hosts)


def audit(stage, summarize=False):
    data, hosts = read_inventory()
    queries = data.get("run_summary", {}).get("query_count_by_server", {})
    for host in hosts:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", host) or host == "localhost":
            raise ValueError("Invalid or unresolved inventory hostname")
        folder = root / host
        if folder.is_symlink():
            raise ValueError("Unexpected server directory symlink")
        files = sorted(path.name for path in folder.glob("*.pdf") if path.is_file())
        orders = [row for row in data.get("purchase_confirmations", []) if row["machine"] == host]
        logging.info("%s host=%s last_reported_queries=%s confirmations=%d pdfs=%d",
                     stage, host, queries.get(host, "unknown"), len(orders), len(files))
        if not files:
            logging.warning("%s host=%s no local PDFs", stage, host)
        if summarize:
            folder.mkdir(mode=0o700, exist_ok=True)
            lines = [f"# Dokumenty zakupu — {host}", "", "## Lokalne pliki PDF", ""]
            lines.extend([f"- {name}" for name in files] or ["Brak lokalnych plików PDF."])
            lines.extend(["", "## Potwierdzenia zakupu w poczcie", ""])
            for row in orders:
                mail = row.get("mail_locator", {})
                lines.append(f"- {row['hardware']} — {mail.get('date_or_received_local', '')} "
                             f"{mail.get('sender', '')} — {mail.get('subject', '')}")
            for run in data.get("followup_runs", []):
                receipt = run.get("server_results", {}).get(host, {}).get("receipt_evidence")
                if receipt:
                    mail = receipt.get("mail_locator", {})
                    lines.append(f"- Paragon lub odsyłacz do paragonu — {mail.get('received_local', '')} "
                                 f"{mail.get('subject', '')}")
            with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False) as tmp:
                tmp.write("\n".join(lines) + "\n")
            os.replace(tmp.name, folder / "stan-dokumentow.md")
    logging.info("%s checklist=%s resale_pdf=%s resale_docx=%s", stage, checklist.exists(),
                 (root / "sprzedaz-serwerow.pdf").is_file(),
                 (root / "sprzedaz-serwerow.docx").is_file())
    return ", ".join(hosts) or "all physical servers in the inventory"


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--run", metavar="REQUEST")
    mode.add_argument("--summarize", action="store_true")
    args = parser.parse_args()
    if args.run is None and not args.summarize:
        print(", ".join(read_inventory()[1]) or "all physical servers in the inventory")
        return 0

    os.umask(0o077)
    logs = root / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    logs.chmod(0o700)
    log = logs / datetime.now().strftime("hardware-%Y%m%d-%H%M%S-%f.log")
    logging.basicConfig(filename=log, level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    print(f"Log: {log}", flush=True)
    try:
        if args.summarize:
            audit("snapshot", summarize=True)
            return 0
        hosts = audit("before")
        prompt = (
            "Read and follow nas/ansible/skills/find-hardware-invoices/SKILL.md. "
            f"Default scope: {hosts} plus any additional physical servers in the inventory. "
            "Save invoices and alternative purchase evidence. Research used prices online and "
            "generate the private Polish resale guide in both PDF and editable DOCX even if Mail is unavailable. "
            "Refresh the existing BookStack report as specified in the skill after full validation. "
            "Run the NAS upload step and report its verification status separately. "
            f"Append timestamped progress and failure reasons per server to {log}. "
            f"Report results per server. {args.run}"
        )
        logging.info("Starting Codex")
        try:
            # Never the default xhigh effort from ~/.codex/config.toml.
            effort = os.environ.get("CODEX_EFFORT", "low")
            if effort not in ("low", "medium", "high"):
                effort = "low"
            result = subprocess.run(["codex", "-c", f"model_reasoning_effort={effort}", "--search", prompt])
            logging.info("Codex exit=%d", result.returncode)
        finally:
            audit("after", summarize=True)
        return result.returncode
    except (Exception, KeyboardInterrupt):
        logging.exception("Workflow interrupted or failed")
        raise


if __name__ == "__main__":
    raise SystemExit(main())
