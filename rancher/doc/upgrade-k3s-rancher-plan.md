# k3s + Rancher Upgrade Script

## Summary
Create `upgrade-k3s-rancher.sh` as a root-only, confirmation-gated upgrade script for the current k3s server node, cert-manager, and Rancher. It uses live version discovery, shows the SUSE/GitHub source URLs and selected versions, creates a pre-upgrade snapshot when possible, then proceeds only after explicit confirmation.

Current source facts found during planning:
- Latest Rancher matrix: [Rancher Manager v2.14.1](https://www.suse.com/suse-rancher/support-matrix/all-supported-versions/rancher-v2-14-1/)
- Rancher `v2.14.1` certifies k3s up to Kubernetes `v1.35`.
- Latest matching k3s stable release found: `v1.35.4+k3s1`.
- Latest cert-manager stable release found: `v1.20.2`.

## Key Implementation
- Add strict Bash setup:
  - `set -Eeuo pipefail`
  - exit unless `EUID == 0`
  - timestamped log file under `"$script_dir/logs"`
  - dependency checks for `curl`, `helm`, `kubectl`, `systemctl`, `cp`, `chmod`, `hostname`, and parsing tools.
- Reuse from `helm-upgrade-apps.sh`:
  - `kubeconfig_path="/etc/rancher/k3s/k3s.yaml"`
  - `script_dir`, `log_dir`, `log_file`
  - compact `require_cmd` and logging helpers.
- Use `export KUBECONFIG="$kubeconfig_path"` and also pass `--kubeconfig "$kubeconfig_path"` to Helm/kubectl commands where practical.
- Keep the script terminal-based. Do not copy the `dialog` UI from `helm-upgrade-apps.sh`.

## Upgrade Flow
- Discover live versions:
  - Resolve latest Rancher support matrix page from SUSE.
  - Parse Rancher version and supported k3s Kubernetes minor from the matrix.
  - Query GitHub releases for `k3s-io/k3s`, filter to stable tags matching the supported minor, exclude RC/prerelease tags, choose highest patch.
  - Query GitHub releases for `cert-manager/cert-manager`, exclude RC/prerelease tags, choose highest stable tag.
  - If discovery fails, exit before making changes.
- Print and log:
  - Rancher version and clickable support matrix URL.
  - supported k3s minor.
  - selected k3s tag.
  - selected cert-manager tag.
  - current installed k3s, cert-manager, and Rancher versions when detectable.
- Pre-upgrade version check:
  - compare installed `k3s --version` with the selected k3s release.
  - compare installed cert-manager Helm `app_version` with the selected cert-manager release.
  - compare installed Rancher Helm `app_version` with the selected Rancher version.
  - exit without snapshot, confirmation, or upgrade commands when all installed versions already match the selected targets.
- Safety checkpoint:
  - show `kubectl get nodes` and relevant pod status for `cert-manager` and `cattle-system` if reachable.
  - run `k3s etcd-snapshot save --name "pre-rancher-upgrade-<timestamp>"` when available.
  - if snapshot is unavailable or fails, ask whether to continue.
  - require typed confirmation before any upgrade command runs.
- Upgrade k3s current node only:
  - URL-encode `+` in the selected k3s tag for `INSTALL_K3S_VERSION`.
  - run `curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION="<encoded-tag>" sh -s - server`.
  - preserve existing node configuration and permissions in `/etc/rancher/k3s`.
  - rely on the installer to restart k3s.
  - wait until `kubectl get nodes` succeeds.
- Helm repos:
  - add `rancher-stable` only if missing.
  - add `jetstack` only if missing.
  - run `helm repo update`.
- cert-manager:
  - when `fleet/infrastructure/cert-manager/fleet.yaml` exists, update its chart version, apply through Fleet preserving GitRepo labels/targets, and wait for matching applied/desired BundleDeployment IDs and Ready status.
  - use standalone `helm upgrade --install` only when that Fleet configuration is absent.
  - let the Fleet chart manage enabled CRDs; the standalone Helm fallback retains the explicit CRD apply.
  - show `kubectl get pods --namespace cert-manager`.
- Rancher:
  - use `helm upgrade --install rancher rancher-stable/rancher --namespace cattle-system --create-namespace --version "${rancher_version#v}"`.
  - preserve settings from `install.sh`:
    - `hostname=$(hostname).tailscale.bnowakowski.pl`
    - `bootstrapPassword=admin`
    - `ingress.tls.source=letsEncrypt`
    - `letsEncrypt.email=dobrowolski.nowakowski@gmail.com`
  - run rollout/status checks.
  - print final setup URL with bootstrap secret.
- Finish with `"$script_dir/rancher_add_cluster_repos.sh"`.
- Final verification:
  - run `k3s --version` and require the reported version to match the selected k3s release.
  - run `helm list --namespace cert-manager --filter '^cert-manager$'` and require the Helm `app_version` to match the selected cert-manager release.
  - run `helm list --namespace cattle-system --filter '^rancher$'` and require the Helm `app_version` to match the selected Rancher version.
  - fail the script if any installed version differs from the selected upgrade target.

## Improvements Included
- `helm upgrade --install` for Rancher and cert-manager.
- idempotent Helm repo setup.
- live version discovery with fail-closed behavior.
- pre-upgrade snapshot when possible.
- no-op exit when k3s, cert-manager, and Rancher are already at the selected target versions.
- current version/status display before changes.
- all risky commands logged and printed.
- timestamped run log.
- preserve node-specific k3s configuration managed outside the upgrade script.
- current-node-only upgrade for v1, no SSH multi-node automation.

## Test Plan
- `bash -n upgrade-k3s-rancher.sh`.
- Run as non-root and verify immediate exit.
- Run discovery path and confirm:
  - Rancher support URL resolves.
  - k3s supported minor parses correctly.
  - selected k3s release is stable and matches the supported minor.
  - selected cert-manager release is stable.
- Run on target host and stop at confirmation prompt to verify displayed URLs/versions.
- Run on an already-current target host and verify the script exits before snapshot and upgrade commands.
- Full acceptance:
  - snapshot step either succeeds or requires explicit override.
  - k3s restarts cleanly.
  - `kubectl get nodes` succeeds.
  - cert-manager pods are visible/healthy.
  - Rancher rollout succeeds.
  - final version checks confirm k3s, cert-manager, and Rancher match the selected upgrade targets.
  - dashboard setup URL is printed.
  - `rancher_add_cluster_repos.sh` completes.

## Assumptions
- The script upgrades only the current k3s server node.
- `/etc/rancher/k3s/k3s.yaml` remains the kubeconfig.
- Latest means highest stable/non-RC compatible version.
- Network access to SUSE, GitHub, get.k3s.io, and Helm repos is required.
- If live lookup fails, the script exits instead of falling back to stale pinned versions.

## cert-manager Fleet synchronization — 2026-10-25

The upgrade script updates `fleet/infrastructure/cert-manager/fleet.yaml` and
applies its bundle through Fleet, preserving existing GitRepo labels and target
restrictions. It checks that no unrelated bundle belongs to the CLI prune scope.
It waits for every cert-manager BundleDeployment to have the requested version,
matching desired/applied deployment IDs, and Ready=True. Failed apply/readiness
checks stop the script; they are not reported as successful synchronization.

Already-current/no-newer-version paths also synchronize Fleet to the installed
cert-manager version and validate health. This repairs stale Fleet desired state
even when Helm itself does not need an upgrade, and avoids downgrading an
installed version that is newer than the selected target. Future Fleet-managed
upgrades use one deployment path through Fleet; they do not perform a competing
direct Helm upgrade. Standalone Helm remains the fallback without that manifest.

Health checks wait for a startup API hook only when it exists, tolerate its
success-deletion race, and perform a bounded-retry server-side Certificate dry
run to exercise the cert-manager API/webhook without persisting a Certificate.
The manually synchronized initial state is v1.21.3; no commit/push is performed
by the upgrade script.

## Discovery safeguards (22 December 2026)

`upgrade-k3s-rancher.sh` selects the newest exact version shared by the stable
Helm chart index and SUSE's published Rancher matrix links. It never constructs
a matrix URL for a chart version absent from SUSE's links. If the newest chart
and matrix differ, the script shows both versions and asks before using an
older verified match. A match older than installed Rancher stops discovery
before upgrade planning or release recovery.

Metadata requests have a 10-second connection timeout, a 30-second request
timeout, and up to two transient-error retries with a 65-second retry budget.
HTTP 4xx errors stop without another prompt or cached-page substitution; HTTP
404 explicitly identifies a missing page. Transient failures retain explicit
approval for cached data or another bounded request.

Run the isolated discovery and transport fixtures without cluster access:

```sh
bash tests/upgrade-k3s-rancher-discovery.sh
```
