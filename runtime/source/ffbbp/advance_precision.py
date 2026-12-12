"""Fresh, fixed-input verification of the private three-scan B16 numerical successor."""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
from ._resources import data_file
import subprocess
import sys
import tempfile
import zipfile

ARCHIVE = data_file('frozen/FFBBP_B16_JANOSSY_MPFR256_LOCAL_VERIFIED_2026-10-11.zip')
# Historical parent identifier in the archived precision and adaptive records.
ARCHIVE_HASH = '0f46ae9b08073e5535bf4a41900e77d911fb2bc3cba6d314da7d4151557fb751'
# The distributed ZIP omits the compiled executable. Its hash survives in the original manifest.
SOURCE_ARCHIVE_HASH = '25dba316c4edeab395cb4d6bacf27468539c95b06da96d8432c2ae0bef1ce391'
ARCHIVED_BINARY_SHA256 = 'a1fa12ad3a09b969b7fc750dd813c2bc67bb77c4e5a544d3ac02004b4765da1e'
MODEL = '7004149342c03dd395ed30a35775576553ff9c091c1f0fedb90e610e9a9aa885'
PREFIX = 'FFBBP_B16_JANOSSY_MPFR256/'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sources():
    data = ARCHIVE.read_bytes()
    require(sha(data) == SOURCE_ARCHIVE_HASH, 'B16 source archive digest mismatch')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        files = {k[len(PREFIX):]: archive.read(k) for k in archive.namelist() if k.startswith(PREFIX)}
    manifest = json.loads(files['results/verification_manifest.json'])
    require(manifest['model_sha256'] == MODEL, 'wrong model digest')
    require('src/mpfr_b16' not in files, 'unexpected B16 executable')
    require(manifest['source_sha256'].pop('src/mpfr_b16') == ARCHIVED_BINARY_SHA256,
            'B16 historical binary digest mismatch')
    for path, digest in manifest['source_sha256'].items():
        require(sha(files[path]) == digest, 'B16 member hash mismatch')
    return files


def _stage(base, files):
    # Stage only source files. No prior executable, output, or success flag.
    for name, data in files.items():
        if name.startswith(('tests/','src/','baseline/')) and name.endswith(('.py','.cpp','.h')):
            f = base/name
            f.parent.mkdir(exist_ok=True, parents=True)
            f.write_bytes(data)
    (base/'results').mkdir()


def _run(base, *cmd):
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    job = subprocess.run(cmd, check=True, capture_output=True, cwd=base, env=env,
                         timeout=900, text=True)
    return job.stdout


_DECIMAL = """
from ffbbp_v198b.model import example
from ffbbp_v198b.continuous_numerical import GaussianAR1
from b16.directed_certificate import certificate
m = example(T=3, observations=((-0.2,), (0.4,), (-0.1,)))
p = GaussianAR1(.1, .8, .35, .05, .7)
r = certificate(m, p, n=18, max_leaves=12000, workers=2)
print(json.dumps(r, allow_nan=False))
"""


def _baseline(base, script):
    init = "import sys, json\nsys.path.insert(0,'baseline')\n"
    return json.loads(_run(base,sys.executable,'-I','-B','-c',init+script))


def replay_decimal():
    files = sources()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        _stage(base, files)
        return _baseline(base, _DECIMAL)


def _mpfr_version():
    import ctypes
    lib = ctypes.CDLL('libmpfr.so.6')
    lib.mpfr_get_version.restype = ctypes.c_char_p
    return lib.mpfr_get_version().decode('ascii')


def replay_mpfr():
    files = sources()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        _stage(base, files)
        exe = base/'src/mpfr_b16'
        compiler = _run(base, 'g++','--version').splitlines()[0]
        _run(base, 'g++','-std=c++17','-O2','-Wall','-Wextra','src/mpfr_b16.cpp',
             '-o',str(exe),'-Wl,-l:libmpfr.so.6')
        def check(name):
            return _run(base,sys.executable,'-I','-B','tests/'+name+'.py').strip()
        symbolic = check('janossy_symbolic_proof')
        bridge = check('verify_frozen_bridge')
        fingerprint = json.loads(_run(base, str(exe),'--fingerprint'))
        require(fingerprint == json.loads(files['results/frozen_fingerprint.json']), 'fingerprint mismatch')
        spot = _run(base, str(exe), '--spotcheck')
        (base/'results/spotcheck_mpfr.json').write_text(spot)
        oracle = check('verify_mpfr_spotchecks')
        value = _run(base, str(exe), '18')
        (base/'results/mpfr_256_n18_final.json').write_text(value)
        (base/'results/mpfr_256_n18_final.exit').write_text('0\n')
        (base/'results/decimal_corrected_n18.json').write_bytes(files['results/decimal_corrected_n18.json'])
        gate = check('verify_acceptance')
        return dict(numerical=json.loads(value), compiler=compiler, mpfr_runtime=_mpfr_version(), compiled_sha256=sha(exe.read_bytes()),
                    symbolic=symbolic, bridge=bridge, high_precision=oracle,
                    archived_decimal_comparison=gate, fingerprint=fingerprint,
                    fresh_compilation=True, archived_binary_executed=False)

CONTRACT = '4127fb7cf06207245f4640dc2c7015d762b8b193adacb8e44ce62135e11a3cf2'
B15 = 'b7915531a1f3cc0246d6386abeec191c1ec024c2ff46db9f90a3e624edf44cb9'

# The old 63-value check omitted gamma_detection, despite the C++ fingerprint
# containing it. Compare all fields, including both omitted response values.
_INPUTS = """
from ffbbp_v198b.model import example
import numpy as np
from scipy.special import ndtr, ndtri
m = example(T=3, observations=((-0.2,), (0.4,), (-0.1,)))
fields = ('births','survival','detection','transition','response','offset',
          'observation_variance','gamma_birth','gamma_survival','gamma_detection',
          'gamma_motion','observations','clutter_rate','clutter_mean','clutter_variance','clip_scale')
# Same 19 endpoints as axis_cells(18). The cell integrations are checked
# separately in the full replay and need not be repeated in every unit test.
sigma = 3**.5
edges = (sigma*ndtri(np.linspace(ndtr(-8./sigma), ndtr(8./sigma),19))).tolist()
edges[0], edges[-1] = -8., 8.
print(json.dumps(dict(model=m.digest(), values={f:getattr(m,f) for f in fields},edges=edges)))
"""


def check_inputs(contract, fingerprint, files):
    import re
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        _stage(base, files)
        inputs = _baseline(base, _INPUTS)
    require(contract['model_digest'] == inputs['model'] == MODEL, 'model binding mismatch')
    values = inputs['values']
    require(contract['observations'] == values['observations'], 'observations changed')
    prior = contract['gaussian_ar1_prior']
    values['prior'] = [prior[k] for k in ('mean','variance','ar','drift','process_variance')]
    require(set(fingerprint) == set(values), 'fingerprint fields')
    edges = re.findall(r'"(-?0x[^"]+)"',files['src/frozen_axes.h'].decode())
    require(len(edges)==19 and all(float.fromhex(x) < float.fromhex(y) for x,y in zip(edges, edges[1:])),
            'incorrect axis geometry')
    require(float.fromhex(edges[0])==-8. and float.fromhex(edges[-1])==8., 'incorrect Gaussian cutoff')
    def compare(expected, actual):
        if type(expected) is list:
            require(type(actual) is list and len(expected)==len(actual), 'fingerprint length')
            return sum(compare(a,b) for a,b in zip(expected, actual))
        require(type(expected) is float and type(actual) is str
                and expected.hex()==float.fromhex(actual).hex(), 'binary64 fingerprint mismatch')
        return 1
    count = sum(compare(v, fingerprint[k]) for k,v in values.items())
    count += compare(inputs['edges'],edges)
    require(count==65, 'incomplete fingerprint')
    return count


def check_bounds(contract, result):
    from fractions import Fraction
    require(type(result['axis_cells']) is int and result['axis_cells']==18
            and type(result['leaves']) is int and result['leaves']==18**3
            and result['leaves']<=contract['precommitted_budget_leaves'], 'incorrect leaf count')
    def interval(vals):
        require(type(vals) is list and len(vals)==2 and all(type(v) is str for v in vals),
                'invalid evidence interval shape')
        lo, hi = map(Fraction, vals)
        require(lo < hi, 'invalid endpoint order')
        return lo, hi
    pairs = result['field_mean_intervals']
    widths = result['field_mean_widths']
    require(type(pairs) is list and type(widths) is list and len(pairs)==len(widths)==3,
            'exactly three posterior means required')
    rows = [interval(result['evidence_interval'])]+list(map(interval,pairs))
    require(rows[0][0]>0, 'denominator must be positive')
    limits = [contract['evidence_interval_width_max']]+[contract['each_posterior_field_mean_interval_width_max']]*3
    for (lo,hi),limit,reported in zip(rows,limits,[result['evidence_width']]+widths):
        require(hi-lo<=Fraction(limit), 'frozen width exceeded')
        require(type(reported) is str and abs(hi-lo-Fraction(reported))<Fraction(1,10**43),
                'inconsistent reported width')
    return rows


def _pinned(path, pin):
    raw = Path(path).read_bytes()
    require(sha(raw)==pin, 'historical input mismatch')
    return json.loads(raw)


def audit(records, decimal, mpfr, *, fresh=False):
    from fractions import Fraction
    files = sources()
    contract = _pinned(Path(records)/'precision_contract.json', CONTRACT)
    historical = _pinned(Path(records)/'precision_b15.json', B15)
    require(historical['frozen_contract_sha256']==CONTRACT and historical['frozen_model_digest']==MODEL,
            'historical recheck does not bind this contract')
    count = check_inputs(contract, mpfr['fingerprint'], files)
    require(mpfr['fresh_compilation'] is True and mpfr['archived_binary_executed'] is False,
            'compiled source replay required')
    # Enclose source provenance separately from the numerical acceptance criteria.
    import re
    compiler = mpfr.get('compiler')
    version = mpfr.get('mpfr_runtime')
    compiled = mpfr.get('compiled_sha256')
    require(isinstance(compiler, str) and compiler.startswith('g++ ') and '\n' not in compiler
            and isinstance(version, str) and re.fullmatch(r'\d+\.\d+\.\d+(?:[-+].*)?', version)
            and isinstance(compiled,str) and re.fullmatch('[a-f0-9]{64}',compiled)
            and compiled != '0'*64, 'invalid compiler or MPFR provenance')
    binary_matches = compiled == ARCHIVED_BINARY_SHA256
    if not fresh:
        require(binary_matches and compiler == 'g++ (Debian 14.2.0-19) 14.2.0'
                and version == '4.2.2', 'saved toolchain or binary differs')
    for key, name in [('symbolic','exact_symbolic_janossy'),('bridge','frozen_input_bits'),
                      ('high_precision','independent_high_precision'),('archived_decimal_comparison','acceptance_final')]:
        require(mpfr[key] == files['results/gate_'+name+'.log'].decode().strip(), 'gate drift '+key)
    numeric = mpfr['numerical']
    m = check_bounds(contract,numeric)
    d = check_bounds(contract,decimal)
    def stable(row):
        return {k:v for k,v in row.items() if k != 'runtime_seconds'}
    for live, previous in [(numeric, 'mpfr_256_n18_final'), (decimal, 'decimal_corrected_n18')]:
        archived = json.loads(files['results/'+previous+'.json'])
        require(stable(live)==stable(archived), 'replay differs from archived result for '+previous)
    for i, ((a,b),(c,d1)) in enumerate(zip(m,d)):
        require(a<=d1 and c<=b and max(abs(a-c),abs(b-d1)) < Fraction(1,10**(15 if i else 17)),
                'endpoint parity')
    require(decimal['model_digest']==MODEL and decimal['numeric_targets_within_enclosure'] is True,
            'Decimal input/claim mismatch')
    return dict(schema='PRIVATE_B16_TWO_BACKEND_REPLAY_V2', contract_sha256=CONTRACT,
                verification_mode='FRESH_TWO_BACKENDS' if fresh else 'SAVED_RECORDS',
                compiler=compiler, mpfr_runtime=version, compiled_sha256=compiled,
                binary_matches_archive=binary_matches,
                b15_recheck_sha256=B15, b15_historical_decision=historical['precision_disposition'],
                b15_evidence_width=historical['evidence_interval_width'], b16_archive_sha256=ARCHIVE_HASH,
                model_digest=MODEL, binary64_parameter_and_edge_checks=count,
                symbolic_checks=5, high_precision_spot_checks=13,
                conditional_runtime_parity=conditional_crosscheck(files),
                frozen_limits=dict(evidence_width=contract['evidence_interval_width_max'],
                                   each_mean_width=contract['each_posterior_field_mean_interval_width_max'],
                                   leaves=contract['precommitted_budget_leaves']),
                b16_routes=['MPFR_256', 'DECIMAL_48'], per_route_leaves=numeric['leaves'],
                b16_mpfr_evidence_width=numeric['evidence_width'],
                b16_mpfr_mean_widths=numeric['field_mean_widths'],
                b16_decimal_evidence_width=decimal['evidence_width'],
                b16_decimal_mean_widths=decimal['field_mean_widths'],
                matches_archived_numerical_fields=True,
                b16_disposition='CONDITIONAL_FINITE_WIDTHS_WITHIN_LIMITS',
                formal_implementation_proof=False, independent_peer_review=False,
                scientific_validation=False, transfers_to_other_models=False,
                programme_release='DENY_FULL_RELEASE')


def conditional_crosscheck(files):
    """Eight seeded synthetic paths, preserving the original pointwise test limits."""
    source = str(Path(__file__).resolve().parents[1])
    script = 'sys.path.append('+repr(source)+')\n'+"""
import math
import numpy as np
from ffbbp_v198b.model import example
from ffbbp_v198b.continuous_numerical import GaussianAR1
from ffbbp_v198b.reference_a import conditional
from ffbbp.b16_bridge import from_frozen
from ffbbp import Budget
from ffbbp.reference import likelihood_a,likelihood_b
from ffbbp.pmbm import PMBM

m = example(T=3, observations=((-0.2,),(.4,),(-.1,)))
model,scans,bridge=from_frozen(m,GaussianAR1(.1,.8,.35,.05,.7))
errs = []
for seed in range(8):
    f=np.random.default_rng(seed).normal(size=3)*2
    b=Budget(max_hypotheses=None,history_lag=None)
    a=likelihood_a(model,scans,f[:,None],b)['log_evidence']
    alt=likelihood_b(model,scans,f[:,None],b)['log_evidence']
    p=PMBM(model,b)
    for scan,z in zip(scans,f):
        p.update(scan,[z])
    old=conditional(m,tuple(f))['full']
    if (not math.isclose(math.exp(a),old,rel_tol=3e-12,abs_tol=1e-15)
            or not abs(a-alt)<=1e-11 or not abs(a-p.log_evidence)<=1e-11
            or model.field_prior['drift']!=[.05]):
        raise ValueError('B16 pointwise conditional correspondence')
    errs.append([abs(math.exp(a)-old),abs(a-alt),abs(a-p.log_evidence)])
print(json.dumps(dict(model=m.digest(),seeds=list(range(8)),
                      max_abs_likelihood=max(v[0] for v in errs),
                      max_abs_log_against_b=max(v[1] for v in errs),
                      max_abs_log_against_pmbm=max(v[2] for v in errs),
                      conditional_points_only=True)))
"""
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        _stage(base,files)
        result=_baseline(base,script)
        require(result['model']==MODEL, 'pointwise model drift')
        return result
