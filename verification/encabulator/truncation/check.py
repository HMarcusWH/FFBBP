"""Reproduce the RE3 Atlas audit of positive mass omitted by FFBBP summaries."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from time import perf_counter

RE3 = 'aeeec0fb397c9024d988d3e2b786302a06c00d27'
FILES = {
    'v3/__init__.py': '61bed927a5d82dcc2eaccf0cef676f2b3baa982aee258bf29acfd73730881245',
    'v3/atlas/__init__.py': '60b03dceaa11417c0b05bbb87724dc0d0096216ad5d9726659e5153b9ba65515',
    'v3/atlas/audit.py': 'd94107a13180420dd78ed34bde6c9610e7529cf7c2e2662cadfe6ea05d92d5ee',
    'v3/atlas/canonical.py': '82966e0ff5f2abb1c10a1357117bf05f9249af2f3a509c4a1b258c146fb14ebf',
    'v3/atlas/sealed.py': '73bc828b8bc244b4ec9b54a22da202e2648d5ffecc21f700ed29c14158dcaf67',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def population(c):
    records = []

    def record(case, variant, report, reference):
        require(math.isfinite(report) and 0 <= report <= 1, 'invalid reported mass')
        # Record booleans for a platform-independent RE3 receipt. Magnitudes
        # are checked separately against the independent tails below.
        records.append(dict(id=case+'-'+variant, case=case, reported_positive=report > 0,
                            expected_positive=reference > 0,
                            agrees=math.isclose(report, reference, rel_tol=1e-12)))

    for kind in c.POINTS + c.CLUSTERS:
        full = c.conditional(kind, None)
        limited = c.conditional(kind, 1)
        require(len(full.hypotheses) == 2 and len(limited.hypotheses) == 1, 'fixture drift')
        omitted = min(h.weight for h in full.hypotheses)
        require(0 < omitted < 1e-14, 'lost the positive branch in the control')
        record(kind, 'full', c.local_loss(full), 0.)
        record(kind, 'limited', c.local_loss(limited), omitted)

    for name, rate in [('zero', 0.), ('tiny', c.TINY)]:
        pgf = c.count_pgf(c.extent(rate, 0.), sensor_ids=('A',), max_count=0)
        record('compound', name, pgf['unrepresented_tail'], -math.expm1(2*math.expm1(-rate)))
        for kind in ('finite', 'gaussian'):
            model = c.point_model(kind, birth=rate)
            joint = c.JointFilter(model, c.InferenceConfig(engine='finite'))
            summary = joint.run([c.Scan(0, .5, 'A', 'inactive', (), active=False)])
            tail = -math.expm1(-rate)
            reported = joint.particles[0].filter.summary()['cardinality_unrepresented_tail']
            record(kind+'-count', name, reported, tail)
            record(kind+'-mixture', name, summary['tracking']['cardinality_tail'], tail)
    return records


def run(args):
    for name, expected in FILES.items():
        require(sha256((args.re3/name).read_bytes()).hexdigest() == expected, 'tool changed: '+name)
    sys.path[:0] = [str(args.source), str(args.re3), str(args.tests)]
    import ffbbp
    import test_truncation as controls
    from v3.atlas import audit
    require(Path(ffbbp.__file__).resolve().is_relative_to(args.source), 'foreign runtime')
    require(Path(audit.__file__).resolve().is_relative_to(args.re3), 'foreign RE3')
    require(Path(controls.__file__).resolve().is_relative_to(args.tests), 'foreign controls')
    start = perf_counter()
    records = population(controls)
    after_population = perf_counter()
    result = audit.audit(records, key=lambda x: [x['case'], x['reported_positive']],
                         decision=lambda x: x['expected_positive'], examples=len(records)//2)
    after_atlas = perf_counter()
    receipt = dict(re3=RE3, records=records, audit=result)
    data = (json.dumps(receipt, sort_keys=True, indent=2)+'\n').encode()
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out/'results.json').write_bytes(data)
    if args.expect == 'corrected':
        require(all(r['agrees'] for r in records), 'reported and reference masses differ')
        require(result['colliding_groups'] == 0, 'corrected projection collides')
    else:
        require(result['status'] == 'FALSIFIED_SUFFICIENCY', 'original failure not reproduced')
    expected = Path(__file__).with_name(args.expect+'.json')
    require(data == expected.read_bytes(), 'receipt drift')
    print(json.dumps(dict(profile=args.expect, result_sha256=sha256(data).hexdigest(),
                          population_seconds=after_population-start,
                          atlas_seconds=after_atlas-after_population), sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('re3', 'source', 'out'):
        parser.add_argument('--'+name, type=lambda s: Path(s).resolve(), required=True)
    parser.add_argument('--tests', type=lambda s: Path(s).resolve(),
                        default=Path(__file__).resolve().parents[2]/'maintenance'/'tests')
    parser.add_argument('--expect', choices=['original', 'corrected'], default='corrected')
    run(parser.parse_args())
