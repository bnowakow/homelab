# CloudCasa PENDING investigation handoff — 3 December 2026

## Objective and current findings

Investigate why CloudCasa reports **Cluster status: PENDING** and establish the
root cause before choosing a corrective action.

CloudCasa defines PENDING as a previously active cluster whose agent has lost
its connection. This describes the symptom, not the underlying cause.
See [CloudCasa cluster status documentation](https://docs.cloudcasa.io/help/clusters.html).

**Root cause remains unconfirmed.** A candidate is a mismatch between the live
`kube-system` namespace UID and the UID registered in CloudCasa after a cluster
rebuild. The repository's [bootstrap instructions](../ansible/README.md)
explicitly require updating that registration. No live UID comparison has been
performed, so do not treat this hypothesis as a finding.

The [Fleet source](../fleet/infrastructure/cloudcasa/fleet.yaml) specifies:

- Namespace: `cloudcasa-io`
- Deployment to inspect: `cloudcasa-kubeagent-manager`
- Helm chart: `cloudcasa`, version `3.4.7`
- Agent image tag: `3.1.0-production.48`

These are repository settings, not verified live versions.

## Access limitations and attempted diagnostics

The previous Codex session could not open Kubernetes/SSH network sockets or
read pod logs. All three commands below were subsequently attempted with
`sudo -n`; each failed before reaching Kubernetes because the session sets
the **no new privileges** flag. Sudo also reported `/etc/sudo.conf` mapped to
UID 65534 rather than root in that environment. This is a session access
failure, not evidence that the actual host's sudo configuration is broken.

No live namespace UID, pod status or agent logs were retrieved. No cluster
configuration changes, restarts or reinstallations were performed. The user
intends to rerun Codex with working host sudo access.

## Next diagnostic commands

Run on the Kubernetes host with authorized sudo access:

```sh
sudo k3s kubectl get namespace kube-system \
  -o jsonpath='{.metadata.uid}{"\n"}'

sudo k3s kubectl -n cloudcasa-io get deployments,pods -o wide

sudo k3s kubectl -n cloudcasa-io logs \
  deployment/cloudcasa-kubeagent-manager \
  --all-containers=true --since=2h --tail=250
```

If multiple manager pods exist, inspect each and its previous container logs
where available. Inspect pod descriptions and namespace events for scheduling,
image-pull, readiness and restart failures. Redact credentials before sharing
or saving logs in Git.

Compare the live namespace UID with CloudCasa's registered **Kube System UID**
under Clusters > Overview. Check logs for registration/authentication rejection,
crashes, DNS/TLS errors and outbound connectivity failures. CloudCasa requires
an outbound control connection to `agent.cloudcasa.io:443`; test from the agent's
network context when possible, since host connectivity alone is insufficient.
See [network requirements](https://docs.cloudcasa.io/help/reference-network.html).

Do not delete or recreate `kube-system` or the CloudCasa namespace. Establish
the cause before restarting or reinstalling the agent. Do not start backups,
restores or PVC migrations merely to test registration. Record the evidence,
any corrective action and verification that the portal returns to ACTIVE.
