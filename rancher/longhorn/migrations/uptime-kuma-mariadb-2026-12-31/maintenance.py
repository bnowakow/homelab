"""Save, quiesce, and restore the live application replica and schedule states."""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
BASELINE = HERE / "restoration.json"
KUBE = ["kubectl", "--kubeconfig=/etc/rancher/k3s/k3s.yaml", "--request-timeout=12s"]
KUMA = "apps-uptime-kuma"
FLEET = {"cattle-fleet-system", "cattle-fleet-local-system"}
# Retried every ~10s by k3s version skew; mounts no application claims. See README.
# Extra Rancher copies crash-looped on proxmox2-old and stalled its disk; restore by hand last.
HELD = {("cattle-system", "rancher"), ("apps-youtubedl-material", "youtubedl-material")}
LOOPING_JOBS = {("kube-system", "helm-install-traefik-crd")}


def log(message):
    line = f"{datetime.datetime.now().astimezone().isoformat(timespec='seconds')} {message}"
    print(line, flush=True)
    with (HERE / "actions.log").open("a") as output:
        output.write(line + "\n")


def kube(*args):
    return subprocess.check_output(KUBE + list(args), timeout=28, text=True)


def inventory(types):
    return json.loads(kube("get", types, "-A", "-o", "json"))["items"]


def application(row):
    ns, name = row["namespace"], row["name"]
    return (
        (ns.startswith("apps-") and ns != "apps-adguard-home")
        or ns in FLEET | {"cloudcasa-io", "cattle-capi-system", "cattle-turtles-system"}
        or (ns, name) in {
            ("cattle-system", "rancher"),
            ("cattle-system", "system-upgrade-controller"),
            ("longhorn-system", "longhorn-ui"),
            ("kube-system", "metrics-server"),
        }
    )


def baseline():
    workloads, cronjobs = [], []
    for item in inventory("deployments,statefulsets,cronjobs"):
        metadata = item["metadata"]
        row = {key: metadata[key] for key in ("namespace", "name", "uid")}
        row["kind"] = item["kind"].lower()
        if row["kind"] == "cronjob":
            row["value"] = item["spec"].get("suspend", False)
            cronjobs.append(row)
        else:
            row["value"] = item["spec"].get("replicas", 1)
            workloads.append(row)
    if inventory("horizontalpodautoscalers"):
        raise RuntimeError("Review active autoscalers before shutdown")
    with BASELINE.open("x") as output:
        json.dump({"workloads": workloads, "cronjobs": cronjobs}, output, indent=2)
    log(f"Saved restoration baseline for {len(workloads)} workloads and {len(cronjobs)} schedules")


def get(row):
    return json.loads(kube("-n", row["namespace"], "get", row["kind"], row["name"], "-o", "json"))


def patch(row, value):
    field = "suspend" if row["kind"] == "cronjob" else "replicas"
    obj = get(row)
    if obj["metadata"]["uid"] != row["uid"]:
        raise RuntimeError("UID changed: " + row["name"])
    current = obj["spec"].get(field, False if field == "suspend" else 1)
    if current == value:
        return
    operation = [
        {"op": "test", "path": "/metadata/resourceVersion", "value": obj["metadata"]["resourceVersion"]},
        {"op": "add", "path": "/spec/" + field, "value": value},
    ]
    kube("-n", row["namespace"], "patch", row["kind"], row["name"], "--type=json", "-p", json.dumps(operation))
    log(f"{row['namespace']}/{row['kind']}/{row['name']} {field} {current} -> {value}")


def database(row):
    return any(part in row["name"] for part in ("mariadb", "postgres", "mongodb", "mysql", "redis", "valkey"))


def verify_stopped(rows, *, check_pods=False):
    for attempt in range(60):
        live = {(item["metadata"]["namespace"], item["metadata"]["name"]): item
                for item in inventory("deployments,statefulsets")}
        pending = []
        for row in rows:
            obj = live[(row["namespace"], row["name"])]
            if obj["spec"].get("replicas", 1) != 0 or obj.get("status", {}).get("replicas", 0) != 0:
                pending.append(row["name"])
        if not pending and check_pods:
            kept = {"apps-adguard-home"}
            pending = [
                p["metadata"]["name"] for p in inventory("pods")
                if p["metadata"]["namespace"].startswith("apps-")
                and p["metadata"]["namespace"] not in kept
                and p.get("status", {}).get("phase") not in {"Succeeded", "Failed"}
            ]
        if not pending:
            return
        time.sleep(3)
    raise RuntimeError("Workloads still present: " + ", ".join(pending))


def stop(rows, cronjobs):
    for row in cronjobs:
        patch(row, True)
    active = [
        j["metadata"]["name"] for j in inventory("jobs")
        if j.get("status", {}).get("active")
        and (j["metadata"]["namespace"], j["metadata"]["name"]) not in LOOPING_JOBS
    ]
    if active:
        raise RuntimeError("Active jobs must finish before shutdown: " + ", ".join(active))
    controllers = [row for row in rows if row["namespace"] in FLEET]
    for row in sorted(controllers, key=lambda row: row["name"] != "fleet-agent"):
        patch(row, 0)
    verify_stopped(controllers)
    frontends = [row for row in rows if row not in controllers and not database(row)]
    for row in frontends:
        patch(row, 0)
    verify_stopped(frontends)
    for row in rows:
        if database(row):
            patch(row, 0)
    verify_stopped(rows, check_pods=True)
    log("Verified application shutdown. AdGuard, admission and Kubernetes/Longhorn infrastructure retained.")


def host_health():
    probe = "cat /proc/pressure/io; k3s kubectl --request-timeout=6s get --raw=/readyz"
    for host in ("proxmox3", "proxmox2-old"):
        output = subprocess.check_output(
            ["ssh", "-F", "/dev/null", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
             *host_keys(host), "root@" + host, probe], timeout=15, text=True
        )
        samples = {line.split()[0]: float(line.split()[1].split("=")[1])
                   for line in output.splitlines() if line.startswith(("some ", "full "))}
        if samples.get("some", 100) > 10 or samples.get("full", 100) > 2:
            raise RuntimeError(f"{host}: high I/O pressure {samples}")
        if not output.rstrip().endswith("ok"):
            raise RuntimeError(f"{host}: API readiness unconfirmed")


def host_keys(host):
    if host == "proxmox3":
        return ["-o", "UserKnownHostsFile=" + os.environ["KUMA_PROXMOX3_HOST_KEYS"],
                "-o", "HostKeyAlgorithms=ssh-ed25519"]
    return []


def rollout(row):
    subprocess.run(KUBE + ["-n", row["namespace"], "rollout", "status",
                          row["kind"] + "/" + row["name"], "--timeout=80s"], check=True, timeout=90)


def restore(rows, cronjobs):
    order = sorted(rows, key=lambda row: (
        3 if row["namespace"] in FLEET else
        0 if database(row) else 1 if row["namespace"] in {"apps-authelia", "cattle-system"} else 2,
        row["name"] == "fleet-agent",
    ))
    errors = []
    for row in order:
        if not row["value"] or (row["namespace"], row["name"]) in HELD:
            continue
        try:
            for attempt in range(30):
                try:
                    host_health()
                    break
                except (RuntimeError, subprocess.SubprocessError):
                    if attempt == 29:
                        log("RESTORE STOPPED: host stayed unhealthy before " + row["name"])
                        raise SystemExit(4)
                    time.sleep(10)
            current = get(row)
            if current["spec"].get("replicas") != row["value"]:
                patch(row, row["value"])
                rollout(row)
                time.sleep(2)
        except (RuntimeError, subprocess.SubprocessError) as error:
            log(f"Restore needs verification for {row['namespace']}/{row['name']}: {error}")
            errors.append(row["name"])
    for row in cronjobs:
        patch(row, row["value"])
    if errors:
        raise RuntimeError("Restore requires follow-up: " + ", ".join(errors))
    log("Restored saved replicas, Fleet controllers and schedule states")


def main():
    command = sys.argv[1]
    if command == "baseline":
        baseline()
        return
    plan = json.loads(BASELINE.read_text())
    rows = [row for row in plan["workloads"] if application(row)]
    if command == "stop":
        stop(rows, plan["cronjobs"])
    elif command == "restore":
        restore(rows, plan["cronjobs"])
    elif command == "health":
        host_health()
    elif command in {"database", "kuma"}:
        name = "uptime-kuma-mariadb-main" if command == "database" else "uptime-kuma"
        row = next(row for row in rows if row["namespace"] == KUMA and row["name"] == name)
        patch(row, row["value"] if len(sys.argv) < 3 else int(sys.argv[2]))
        if len(sys.argv) < 3:
            rollout(row)
    else:
        raise SystemExit("Unknown maintenance command")


if __name__ == "__main__":
    main()
