#!/usr/bin/env python3
"""Add the maintenance taint toleration to Longhorn's global setting safely."""
import argparse, datetime, json, os, subprocess
from pathlib import Path

NODE = "proxmox2-old"
SETTING = "taint-toleration"
TARGET = "maintenance=storage-repair:NoSchedule"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--kubeconfig", default="/etc/rancher/k3s/k3s.yaml")
    args = ap.parse_args()
    k = ["kubectl", "--kubeconfig=" + args.kubeconfig, "--request-timeout=20s"]
    def get(*parts):
        p = subprocess.run(k + list(parts) + ["-o", "json"], capture_output=True, text=True, timeout=30)
        if p.returncode: raise RuntimeError(p.stderr.strip())
        return json.loads(p.stdout)
    node = get("get", "node", NODE)
    if not node["spec"].get("unschedulable"):
        raise RuntimeError("node must remain cordoned")
    if not any(t.get("key") == "maintenance" and t.get("value") == "storage-repair"
               and t.get("effect") == "NoSchedule" for t in node["spec"].get("taints", [])):
        raise RuntimeError("maintenance taint is missing")
    ln = get("-n", "longhorn-system", "get", "nodes.longhorn.io", NODE)
    if ln["spec"].get("allowScheduling", True):
        raise RuntimeError("Longhorn node allowScheduling must be false")
    bundle = get("-n", "fleet-local", "get", "bundle", "longhorn")
    if not bundle.get("spec", {}).get("paused", False):
        raise RuntimeError("Fleet Longhorn Bundle must remain paused")
    s = get("-n", "longhorn-system", "get", "settings.longhorn.io", SETTING)
    old = s.get("value", "")
    values = [x for x in old.split(";") if x]
    new = old if TARGET in values else ";".join(values + [TARGET])
    print(json.dumps({"setting": SETTING, "old": old, "requested": new,
                      "node": NODE, "diskScheduling": ln["spec"].get("allowScheduling"),
                      "fleetPaused": bundle["spec"].get("paused")}, indent=2))
    if not args.execute:
        print("Dry run. No changes made.")
        return
    if not args.yes:
        raise RuntimeError("Use --execute --yes for explicit confirmation")
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    d = Path("/var/tmp") / ("allow-longhorn-instance-manager-maintenance-" + stamp)
    d.mkdir(mode=0o700)
    (d / "setting-before.json").write_text(json.dumps(s, indent=2) + "\n")
    patch = [{"op": "test", "path": "/metadata/resourceVersion", "value": s["metadata"]["resourceVersion"]},
             {"op": "replace", "path": "/value", "value": new}]
    (d / "setting-patch.json").write_text(json.dumps(patch, indent=2) + "\n")
    with (d / "actions.jsonl").open("w") as f:
        f.write(json.dumps({"time": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                            "event": "setting_patch_requested", "old": old, "requested": new}) + "\n")
        p = subprocess.run(k + ["-n", "longhorn-system", "patch", "settings.longhorn.io", SETTING,
                                 "--type=json", "-p", json.dumps(patch), "-o", "json"],
                           capture_output=True, text=True, timeout=30)
        if p.returncode: raise RuntimeError(p.stderr.strip())
        live = json.loads(p.stdout)
        (d / "setting-after.json").write_text(json.dumps(live, indent=2) + "\n")
        f.write(json.dumps({"time": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                            "event": "setting_patch_confirmed", "confirmed": live.get("value")}) + "\n")
    print("Confirmed setting change; backup/action log:", d)
    print("Node remains cordoned; no pods were restarted or uncordoned.")

if __name__ == "__main__":
    try: main()
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as e:
        print("error:", e, file=__import__("sys").stderr); raise SystemExit(2)
