"""Small independent two-slot, two-site calculation from M3/M4 using 60 decimal digits.

Uses the demo JSON, without importing FFBBP. Sum unnormalized path masses.
Compare the program's aggregate summaries via on-disk files.
"""
from pathlib import Path
from decimal import Decimal as D, getcontext
from itertools import product
from math import factorial
from functools import lru_cache
import copy
import hashlib
import json
import subprocess
import sys

getcontext().prec = 60
folder = Path(sys.argv[1]).resolve()
model = folder / 'epoch/model.json'
m = json.loads(model.read_bytes(), parse_float=D)
original = json.loads((folder / 'epoch/epochs.json').read_bytes())
sensors = {s['source_id']: s for s in m['sensors']}
assert m['state_count'] == 2 and len(m['entity_ids']) == 2
states = [
    (f, x, y, z)
    for f, x, y, z in product((0, 1), (-1, 0, 1), (-1, 0, 1), (False, True))
    if not z or min(x, y) >= 0
]
assert len(states) == 26


def tilt(p, r):
    a = p * r.exp()
    return a / (1 - p + a)


def field(i, f):
    return sum((a * b for a, b in zip(m['response_weights'][i], m['field_values'][f])))


@lru_cache(None)
def transition(src, dst):
    f, x, y, joined = dst
    old = (-1, -1) if src is None else src[1:3]
    paired = src is not None and src[3]
    q = m['field_initial'][f] if src is None else m['field_transition'][src[0]][f]
    for i, site in enumerate([x, y]):
        r = field(i, f)
        if old[i] == -1:
            live = tilt(m['birth_probability'][i], r * m['birth_field_gain'])
            move = m['birth_state']
        else:
            live = tilt(m['survival_probability'][i], r * m['survival_field_gain'])
            w = []
            for t in (0, 1):
                gain = (2 * t - 1) * r * m['motion_field_gain']
                if paired and old[1 - i] == t:
                    gain += m['group_motion_coupling']
                w.append(m['motion_transition'][old[i]][t] * gain.exp())
            move = [a / sum(w) for a in w]
        q *= 1 - live if site == -1 else live * move[site]
    if min(x, y) >= 0:
        # M3 counts previously absent pairs as separate.
        log_odds = (1 if paired else -1) * m['group_inertia'] + int(x == y) * m['group_same_state']
        q *= D(1) / (1 + (-log_odds if joined else log_odds).exp())
    return q


@lru_cache(None)
def likelihood(f, x, y, sid, n0, n1):
    p = sensors[sid]
    r0, r1 = (p['clutter_rate'] * v for v in p['clutter_mix'])
    # Convolve the clutter count table with each live slot in turn.
    probs = {
        (u, v): (-(r0 + r1)).exp() * r0 ** u * r1 ** v / (factorial(u) * factorial(v))
        for u in range(n0 + 1) for v in range(n1 + 1)
    }
    for i, t in enumerate([x, y]):
        if t < 0:
            continue
        detect = p['detection_by_state'][t]
        one = tilt(p['mark_one_by_state'][t], p['field_gain'] * field(i, f))
        probs = {
            (u, v): a * (1 - detect) + detect * (
                (1 - one) * probs.get((u - 1, v), 0) + one * probs.get((u, v - 1), 0)
            )
            for (u, v), a in probs.items()
        }
    return probs[n0, n1]


def oracle(seq):
    prior = {None: D(1)}
    for epoch in seq:
        joint = {}
        for dst in states:
            weight = sum((p * transition(s, dst) for s, p in prior.items()))
            for op in epoch['opportunities']:
                if op['status'] == 'INACTIVE':
                    continue
                assert op['status'] == 'ACTIVE'
                weight *= likelihood(
                    *dst[:3], op['source_id'], op['marks'].count(0), op['marks'].count(1)
                )
            joint[dst] = weight
        prior = joint
    evidence = sum(joint.values())

    def mass(pred):
        return sum((v for s, v in joint.items() if pred(*s))) / evidence
    both = mass(lambda f, x, y, g: min(x, y) >= 0)
    shared = mass(lambda f, x, y, g: g)
    return dict(
        log_evidence=evidence.ln(), p_both_exist=both, p_exist_and_cogroup=shared,
        p_cogroup_given_both_exist=shared / both, a=mass(lambda f, x, y, g: x >= 0),
        b=mass(lambda f, x, y, g: y >= 0), field_zero=mass(lambda f, x, y, g: f == 0)
    )


def compare(seq, post):
    expected = oracle(seq)
    actual = {
        **post['pairwise_group'][0], **post['entity_existence'], 'log_evidence': post['log_evidence'],
        'field_zero': post['field_posterior']['0']
    }
    errors = {k: abs(x - D.from_float(actual[k])) for k, x in expected.items()}
    assert post['posterior_states'] == 26 and max(errors.values()) < D('1e-12'), errors
    return dict(
        expected={k: str(v) for k, v in expected.items()},
        max_absolute_difference=float(max(errors.values()))
    )


def check():
    result = {}
    for s in [None] + states:
        assert abs(sum((transition(s, t) for t in states)) - 1) < D('1e-55')
    for label, status, marks in [
        ('recorded', 'ACTIVE', [0]), ('empty', 'ACTIVE', []), ('off', 'INACTIVE', []),
        ('repeated', 'ACTIVE', [0, 0, 1])
    ]:
        seq = copy.deepcopy(original)
        if label != 'recorded':
            op = next((c for c in seq[-1]['opportunities'] if c['source_id'] == 'camera_b'))
            record = dict(camera='camera_b', event='B1', status=status, marks=marks)
            raw = json.dumps(record, sort_keys=True, separators=(',', ':')).encode()
            op.update(status=status, marks=marks, source_sha256=hashlib.sha256(raw).hexdigest())
        inp = folder / (label + '-oracle-input.json')
        inp.write_text(json.dumps(seq))
        for method in ('A', 'B'):
            dst = folder / (label + '-oracle-' + method)
            subprocess.run(
                ['ffbbp', 'epoch-infer', '--model', model, '--epochs-json', inp,
                 '--algorithm', method, '--out', dst],
                stdout=subprocess.DEVNULL, check=True
            )
            result[label + '-' + method] = compare(
                seq, json.loads((dst / 'posterior.json').read_text())
            )
    print(
        'Maximum absolute difference', max((x['max_absolute_difference'] for x in result.values())),
        flush=True
    )
    (folder.parent / 'records/independent.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    check()
