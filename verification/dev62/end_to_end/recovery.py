"""Cross-check a 4-epoch / 3-slot run, failed inputs, and a late correction."""
from pathlib import Path
import dataclasses
import json
import math
import subprocess
import tempfile
from ffbbp.multisensor_group import ExactGroupFieldFilter, FiniteGroupFieldModel, PhysicalEpoch
from ffbbp.common import Refusal, digest

root = Path.cwd()
read = lambda p: json.loads(p.read_bytes())


def run(*args, code=0):
    proc = subprocess.run(['ffbbp', *args], capture_output=True, timeout=120)
    assert proc.returncode == code, (args, proc.stderr[:180])
    return json.loads(proc.stdout if not code else proc.stderr)


def compare(a, b):
    assert set(a) == set(b)
    assert abs(math.fsum(a.values()) - 1) < 1e-12 and abs(math.fsum(b.values()) - 1) < 1e-12
    delta = max((abs(a[k] - b[k]) for k in a))
    assert delta < 1e-12
    return delta


with tempfile.TemporaryDirectory() as work:
    base = Path(work) / 'demo'
    run('epoch-demo', '--epochs', '4', '--entities', '3', '--out', base)
    m = FiniteGroupFieldModel.from_dict(read(base / 'model.json'))
    epochs = [PhysicalEpoch.from_dict(r) for r in read(base / 'epochs.json')]
    a = ExactGroupFieldFilter(m)
    a.run(epochs, algorithm='A')
    assert a.result()['log_evidence'] == read(base / 'posterior.json')['log_evidence']
    first = a.result()
    assert a.update(epochs[-1]) == 1 and a.result() == first
    b = ExactGroupFieldFilter(m)
    b.run(epochs, algorithm='B')
    report = dict(
        epochs=4, entities=3, states=len(a.posterior),
        original_max_diff=compare(a.posterior, b.posterior), update_retry_unchanged=True
    )
    op = epochs[0].opportunities[0]
    replacement = dataclasses.replace(
        op, status='ACTIVE', marks=(1, 1, 0), revision=1,
        source_sha256=digest(['test-only', op.source_id, op.event_id, 1])
    )
    change = dict(source_id=op.source_id, event_id=op.event_id, replacement=replacement)
    try:
        a.correct(**change, lag=2)
    except Refusal as e:
        assert 'exceeds admitted replay lag' in str(e) and a.result() == first
        report['out_of_window_refusal_unchanged'] = True
    else:
        raise AssertionError('lag violation accepted')
    assert a.correct(**change, lag=3) and (not a.correct(**change, lag=3))
    replaced = [
        dataclasses.replace(epochs[0], opportunities=(replacement,) + epochs[0].opportunities[1:]),
        *epochs[1:]
    ]
    c = ExactGroupFieldFilter(m)
    c.run(replaced, algorithm='B')
    assert a.result()['input_digest'] == c.result()['input_digest'] != first['input_digest']
    assert a.generation == 1 and len(a.revisions) == 1
    assert abs(a.log_evidence - c.log_evidence) < 1e-12
    report.update(
        corrected_max_diff=compare(a.posterior, c.posterior), correction_generation=a.generation,
        correction_retry_unchanged=True
    )
    saved = {p.name: p.read_bytes() for p in base.iterdir()}
    refuse = run('epoch-demo', '--epochs', '1', '--out', base, code=2)
    assert refuse['status'] == 'REFUSED' and {p.name: p.read_bytes() for p in base.iterdir()} == saved
    report['nonempty_directory_preserved'] = True
    broken = read(base / 'epochs.json')
    broken[-1]['opportunities'].pop()
    p = Path(work) / 'incomplete.json'
    p.write_text(json.dumps(broken))
    bad = Path(work) / 'invalid'
    refuse = run(
        'epoch-infer', '--epochs-json', p, '--model', base / 'model.json', '--out', bad, code=2
    )
    assert refuse['status'] == 'REFUSED' and (not bad.exists())
    report['missing_sensor_refusal'] = refuse['reason']
    print(report)
    (root / 'records/recovery.json').write_text(json.dumps(report, indent=2) + '\n')
