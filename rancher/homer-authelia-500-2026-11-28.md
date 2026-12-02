# Homer 500 / Authelia outage — 2026-11-28

## Findings

- Kubernetes API `/readyz` and etcd checks passed. Both nodes were `Ready`; `proxmox2-old` was cordoned.
- Homer returned HTTP 500 because Traefik could not reach Authelia at `10.43.74.31:9091` (`no route to host`).
- `apps-authelia` had no pods or Service endpoints. Its Deployment was set to `0` replicas.
- Fleet-managed config in `fleet/apps/authelia/values.yaml` specifies `replicas: 1`.
- Fleet bundle `authelia` showed `1/1`; GitRepo was `68/69 NotReady` because Piwigo's ReplicaSet timed out.
- Cause of the live replica mismatch is not yet established. Do not treat the bundle's ready status as proof Authelia is running.

## Recovery

On `proxmox3`, inspect the Deployment field managers and bundle state:

```bash
sudo k3s kubectl -n apps-authelia get deploy authelia -o jsonpath='{range .metadata.managedFields[*]}{.manager}{"\\t"}{.operation}{"\\t"}{.time}{"\\n"}{end}'
sudo k3s kubectl -n fleet-local get bundle authelia -o yaml
```

If the bundle is current and desired config still specifies one replica, restore Authelia and confirm it becomes ready:

```bash
sudo k3s kubectl -n apps-authelia scale deploy/authelia --replicas=1
sudo k3s kubectl -n apps-authelia rollout status deploy/authelia --timeout=180s
sudo k3s kubectl -n apps-authelia get pods,endpoints
```

Then retry Homer. If the replica count returns to zero, inspect Fleet reconciliation and the field-manager output before further changes.
