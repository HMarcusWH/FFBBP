"""Generate small inputs from FFBBP's public synthetic test generators only."""
import json
import runpy
import sys
from pathlib import Path
import ffbbp

stage = Path(sys.argv[1]).resolve()
directory = Path(sys.argv[2]).resolve()
directory.mkdir()
assert Path(ffbbp.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
sys.path.append(str(stage))
from scripts.e7_s8_c_synthetic_generator import synthetic_case
from scripts.e7_s8_b_synthetic_generator import all_unavailable_records, build_synthetic_signed


def emit(name, data):
    (directory / (name + '.json')).write_text(json.dumps(data, allow_nan=False))


case = synthetic_case('FOCUSED_INDEPENDENT_COMPLETE', 'INDEPENDENT_COMPLETE')[0]
for k in ('records', 'signed_source', 'source_trust', 'signed_witness', 'witness_trust'):
    emit(k, case[k])
obs = all_unavailable_records()
trust, source = build_synthetic_signed(
    obs, run_id='S8D_CLI', n=1200, correct_numerator=4, missing_style='drop_failures'
)
emit('observations', obs)
emit('signed', source)
emit('trust', trust)
j = runpy.run_path(str(stage / 'tests/test_e7_s8_e_joint_observation.py'))
emit('profiles', [j['GOOD']] * 2)
emit('observed', j['records'](2, ('M', 1)))
from scripts import e7_e3g_a_study as a
model = a.demo_model(max_live=1, max_ever_born=1)
paths = a.paths()
epochs, p = a.selected_observation(model, paths['ONE_ENTITY_WORLD'], 'CORRELATED_SELECTED', 20)
spec = dict(
    schema='FFBBP_E7_E3G_A_CONDITIONAL_INPUT_V1', research_claim='SOFT_ONLY', model=model.to_dict(),
    profile=p.to_dict(), world_paths=paths, epochs=[e.to_dict() for e in epochs]
)
emit('selected', spec)
from scripts.verify_e7_e3g_a_independent import evaluate
oracle = evaluate(json.loads((directory / 'selected.json').read_bytes()))
emit('independent', {k: float(v) for k, v in oracle['evidence'].items()})
a = json.loads((stage / 'examples/e3_gaussian/out_of_sequence_arrivals.json').read_bytes())
assert len(a) > 1
emit('part1', a[:len(a) // 2])
emit('part2', a[len(a) // 2:])
