"""Offline chart regression checks; never applies resources or reads secrets."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CACHE = Path.home() / '.cache/helm/repository'
HASHES = {
    '22.3.2': '7fc8a704dd82e71effa3f235b9e0cc8cd6ade80fdfa86c29e852656a4a772547',
    '23.0.1': 'f0ba187749910cd2abe3f21b4c8f455de427af76a5f10d8bf1c88c5b6cdc9112',
}


def require(condition, message):
    if not condition:
        raise SystemExit('FAIL: ' + message)


def render(version, overlay=None):
    chart = CACHE / f'piwigo-{version}.tgz'
    require(hashlib.sha256(chart.read_bytes()).hexdigest() == HASHES[version],
            f'{version} chart checksum changed; review before testing')
    command = ['helm', 'template', 'piwigo', str(chart),
               '--namespace', 'apps-piwigo-upgrade-test', '--kube-version', '1.36.4',
               '--skip-schema-validation', '-f', str(ROOT / 'fleet/apps/piwigo/values.yaml')]
    with tempfile.TemporaryDirectory(prefix='piwigo-render-') as directory:
        if overlay:
            path = Path(directory) / 'overlay.json'
            path.write_text(json.dumps(overlay))
            command += ['-f', str(path)]
        return subprocess.check_output(command, text=True)


def claims(manifest):
    return set(re.findall(r'^\s+claimName: (\S+)\s*$', manifest, re.M))


baseline = render('22.3.2')
require(claims(baseline) == {'piwigo-original-copy-longhorn-crypto',
                            'piwigo-config-longhorn-crypto',
                            'piwigo-gallery-longhorn-crypto'}, 'baseline claims changed')
require('687181819d6e3f04124a21aec1aeef1d8a5d6a924c0d8e8f0cf66b8f0ce15a7c' in baseline,
        'baseline database digest changed')
print('PASS: baseline recovered claims and database digest')

direct = render('23.0.1')
require('piwigo-mariadb-data' in claims(direct)
        and 'piwigo-original-copy-longhorn-crypto' not in claims(direct),
        'expected direct-upgrade regression was not reproduced')
require('piwigo-mariadb/g' in direct, 'expected obsolete hostname rewrite missing')
print('PASS: unsafe direct-upgrade storage/hostname regression reproduced')

candidate = render('23.0.1', {
    'dependencies': {'mariadb': {'persistence': {'data': {
        'enabled': True, 'type': 'pvc', 'existingClaim': 'piwigo-upgrade-test-db'}}}},
    'persistence': {
        'config': {'existingClaim': 'piwigo-upgrade-test-config'},
        'gallery': {'existingClaim': 'piwigo-upgrade-test-gallery'}},
    'configmap': {'custom-init': {'data': {'95-recovery-database-host.sh': ''}}},
    'ingress': {'main': {'enabled': False}},
})
require(claims(candidate) == {'piwigo-upgrade-test-db', 'piwigo-upgrade-test-config',
                              'piwigo-upgrade-test-gallery'}, 'candidate claim isolation failed')
require(not re.search(r'^kind: (PersistentVolumeClaim|Ingress)\s*$', candidate, re.M),
        'candidate creates PVC or ingress')
require('piwigo-mariadb/g' not in candidate, 'obsolete hostname rewrite remains')
require('mariadb:11.8.6@' in candidate and 'name: piwigo-mariadb-main' in candidate,
        'target database image/service changed')
print('PASS: isolated candidate claims, service, image and hostname-hook checks')
print('NOT TESTED: schemas, runtime SQL restore, application behavior, rollback, live compatibility')
