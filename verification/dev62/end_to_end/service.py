"""Private synthetic end-to-end integration of the installed FFBBP HTTP and batch programs."""
from contextlib import contextmanager, closing
from pathlib import Path
import dataclasses
import http.client
import json
import os
import re
import secrets
import sqlite3
import subprocess
import tempfile
import time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from ffbbp.api import token_digest
from ffbbp.observations import load_jsonl, write_jsonl
from ffbbp.security import CustodyKeys, b64, source_signature, verify_signed
from ffbbp.store import EventStore
from ffbbp.runtime import LocalRuntime
from ffbbp.cli import load_model
from ffbbp.field import InferenceConfig

root = Path.cwd()
runs = root / 'final'
model = root / 'stage/examples/gaussian_field_model.json'
scans = load_jsonl(runs / 'scans.jsonl')
assert len(scans) == 5
os.umask(0o077)


def json_value(data):
    return json.loads(json.dumps(data, allow_nan=False))


def request(port, path, role=None, body=None):
    headers = {'Content-Type': 'application/json'}
    if role:
        headers['Authorization'] = 'Bearer ' + tokens[role]
    with closing(http.client.HTTPConnection('127.0.0.1', port, timeout=60)) as c:
        c.request(
            'GET' if body is None else 'POST', '/v1/' + path,
            None if body is None else json.dumps(body, allow_nan=False), headers
        )
        r = c.getresponse()
        data = json.loads(r.read())
        if r.status != 200:
            raise RuntimeError((path, r.status, str(data.get('reason', ''))[:150]))
        return data



@contextmanager
def serve():
    """Only connect to the loopback port assigned to this child process."""
    with tempfile.TemporaryFile('w+b') as log:
        p = subprocess.Popen(
            ['ffbbp', 'serve', '--host', '127.0.0.1', '--port', '0', '--database', 'server.sqlite',
             '--keys', 'local.key', '--auth-config', 'auth.json', '--model', model, '--particles', '6'],
            stdout=log, stderr=log
        )
        try:
            deadline = time.monotonic() + 35
            while time.monotonic() < deadline:
                msg = os.pread(log.fileno(), 10000, 0).decode(errors='replace')
                if p.poll() is not None:
                    raise RuntimeError('local service failed to start ' + msg[-400:])
                m = re.search('http://127\\.0\\.0\\.1:(\\d+)', msg)
                if m:
                    port = int(m[1])
                    if request(port, 'health') == {
                        'status': 'UP', 'mode': 'PRIVATE_RESEARCH_SOFT_ONLY'
                    }:
                        break
                time.sleep(0.1)
            else:
                raise TimeoutError('no local service')
            yield port
        finally:
            if p.poll() is None:
                p.terminate()
            try:
                p.wait(12)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
                raise


def put(scan):
    return request(
        port, 'scans', 'ingestor',
        {'scan': scan.to_dict(), 'signature': source_signature(scan, origin)}
    )


def latest():
    return verify_signed(request(port, 'result', 'auditor'), public)


def analyze(phase, expected, items):
    """Align seed and hypothesis budget with the service before comparing batch output."""
    answer = verify_signed(request(port, 'analyze', 'analyst', {}), public)
    assert latest() == answer
    assert answer['execution_kind'] == expected, (phase, answer['execution_kind'])
    assert answer['decision']['status'] == 'SOFT_ONLY'
    assert request(port, 'audit', 'auditor')['head'] == answer['head']
    stream = Path(phase + '.jsonl')
    write_jsonl(stream, items)
    subprocess.run(
        ['ffbbp', 'infer', '--model', model, '--observations', stream, '--particles', '6',
         '--seed', '0', '--hypotheses', '48', '--out', phase],
        check=True, capture_output=True, timeout=120
    )

    def read(name):
        return json.loads((Path(phase) / (name + '.json')).read_bytes())

    a, b = (answer['result'], read('posterior'))
    assert answer['run_identity'] == read('run')['run_identity'], phase
    assert answer['decision'] == read('decision')
    for key in ('model_digest', 'input_digest', 'status', 'log_evidence', 'field', 'assurance'):
        assert a[key] == b[key], (phase, key)
    for key in ('cardinality_pmf', 'expected_live_count'):
        assert a[key] == b['tracking'][key], (phase, key)
    row = dict(
        phase=phase, operation=expected, seq=answer['head']['seq'], scans=len(items),
        matched_batch=True, verified_receipt=True, log_evidence=a['log_evidence'],
        decision=answer['decision']['status']
    )
    report['steps'].append(row)
    print(row, flush=True)
    return answer


with tempfile.TemporaryDirectory() as work:
    os.chdir(work)
    origin = Ed25519PrivateKey.generate()
    tokens = {r: secrets.token_urlsafe(32) for r in ('analyst', 'ingestor', 'auditor')}
    config = {
        'credentials': {token_digest(v): {'role': k, 'sources': [scans[0].source_id]} for k, v in tokens.items()},
        'source_public_keys': {scans[0].source_id: b64(origin.public_key().public_bytes_raw())}
    }
    Path('auth.json').write_text(json.dumps(config))
    k = json.loads(subprocess.check_output(['ffbbp', 'keys', '--out', 'local.key']))
    keys = CustodyKeys.load('local.key')
    public = bytes.fromhex(k['public_key_hex'])
    assert public == keys.public_bytes() and Path('local.key').stat().st_mode & 0o777 == 0o600
    report = {
        'commands': ['keys', 'serve'], 'listener': 'loopback', 'steps': [], 'seed': 0,
        'max_hypotheses': 48, 'particles': 6
    }
    with serve() as port:
        for item in scans[:2]:
            assert put(item)['status'] == 'ADMITTED'
        first = analyze('initial', 'FULL_REPLAY', scans[:2])
        assert put(scans[1]) == {'status': 'DUPLICATE', 'seq': 2}
        assert request(port, 'audit', 'auditor')['head'] == first['head']
        report['duplicate_kept_head'] = True
    with serve() as port:
        assert latest() == first
        report['restart_preserved_receipt'] = True
        for item in scans[2:]:
            assert put(item)['status'] == 'ADMITTED'
        full = analyze('appended', 'APPEND_RESUME', scans)
        changed = list(scans)
        changed[0] = dataclasses.replace(scans[0], revision=1, marks=((0.73,),))
        assert put(changed[0])['status'] == 'REPLAY_REQUIRED'
        final = analyze('corrected', 'FULL_REPLAY', changed)
        assert final['result']['log_evidence'] != full['result']['log_evidence']
        assert put(changed[0]) == {'status': 'DUPLICATE', 'seq': 6}
        assert latest() == final
        metrics = request(port, 'metrics', 'auditor')
        assert metrics['head_seq'] == 6
        audit = request(port, 'audit', 'auditor')
        assert audit['status'] == 'PASS' and audit['head'] == final['head'] and audit['replay_available']
        report['audit'] = audit['status']
    with closing(EventStore('server.sqlite', keys)) as store:
        assert store.verify(final['head'])['status'] == 'PASS'
        with closing(sqlite3.connect('snapshot.sqlite')) as copy:
            store.db.backup(copy)
    with closing(EventStore('snapshot.sqlite', keys)) as store:
        assert store.verify(final['head'])['replay_available']
        assert store.scans() == changed
        assert verify_signed(store.load_checkpoint('latest-receipt'), public) == final
        rt = LocalRuntime(load_model(model), store, InferenceConfig(particles=6))
        post = json_value(rt.restore().result())
        batch = json.loads(Path('corrected/posterior.json').read_bytes())
        assert post == batch, [(k, k in batch) for k, v in post.items() if v != batch.get(k)]
        report['snapshot_posterior_matches_clean_batch'] = True
    print('restored', flush=True)
    (root / 'records/service.json').write_text(json.dumps(report, indent=2) + '\n')
