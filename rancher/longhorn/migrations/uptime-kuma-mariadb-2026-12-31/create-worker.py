"""Render the temporary migration pod using the deployed image and DB settings."""
import json
import subprocess

namespace = "apps-uptime-kuma"
deployment = json.loads(subprocess.check_output([
    "kubectl", "--kubeconfig=/etc/rancher/k3s/k3s.yaml",
    "--request-timeout=12s", "-n", namespace, "get", "deployment", "uptime-kuma", "-o", "json",
]))
template = deployment["spec"]["template"]["spec"]
container = next(container for container in template["containers"] if container["name"] == "uptime-kuma")
claim = next(volume["persistentVolumeClaim"]["claimName"]
             for volume in template["volumes"] if volume["name"] == "config")
if claim != "uptime-kuma-config-longhorn-rwo" or deployment["spec"]["replicas"] != 0:
    raise SystemExit("Require the expected source PVC and a stopped Kuma deployment")
database_env = [entry for entry in container["env"] if entry["name"].startswith("UPTIME_KUMA_DB_")]
if not any(entry["name"] == "UPTIME_KUMA_DB_TYPE" and entry.get("value") == "mariadb"
           for entry in database_env):
    raise SystemExit("Expected MariaDB on production Kuma")
print(json.dumps({
    "apiVersion": "v1",
    "kind": "Pod",
    "metadata": {"name": "uptime-kuma-db-transfer", "namespace": namespace},
    "spec": {
        "restartPolicy": "Never",
        "automountServiceAccountToken": False,
        "nodeSelector": template["nodeSelector"],
        "securityContext": {
            "runAsUser": 568,
            "runAsGroup": 568,
            "fsGroup": 568,
            "seccompProfile": {"type": "RuntimeDefault"},
        },
        "containers": [{
            "name": "transfer",
            "image": container["image"],
            "workingDir": "/app",
            "command": ["sleep", "10800"],
            "env": database_env,
            "resources": {
                "requests": {"cpu": "100m", "memory": "512Mi"},
                "limits": {"cpu": "1", "memory": "2Gi"},
            },
            "securityContext": {
                "allowPrivilegeEscalation": False,
                "capabilities": {"drop": ["ALL"]},
            },
            "volumeMounts": [
                {"name": "source", "mountPath": "/source", "readOnly": True},
                {"name": "scratch", "mountPath": "/work"},
            ],
        }],
        "volumes": [
            {"name": "source", "persistentVolumeClaim": {"claimName": claim, "readOnly": True}},
            {"name": "scratch", "emptyDir": {"medium": "Memory", "sizeLimit": "1200Mi"}},
        ],
    },
}))
