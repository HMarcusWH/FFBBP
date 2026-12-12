"""Diagnostic only. Preserve every original exact replay verdict."""
import argparse
import hashlib
import json
import math
import sysconfig
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
from fractions import Fraction

sys.dont_write_bytecode = True
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
BASE = Path(__file__).resolve().parents[1]
ROOT = BASE / 'source'
sys.path.insert(0, str(ROOT))
import numpy as np
import scipy
from scripts import e7_s8_e_study as study
from scripts.e7_e3g_d18_independent_numeric import compute
from ffbbp_research_reference import p1p2_r80_oracle_b as oracle

PIN = '003bfec5ce666f38cdf83fd4d9ef79ab015198248f677cbdf4112a628ed6a091'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check(value, why):
    if not value:
        raise ValueError(why)


def ordered(x):
    bits = struct.unpack('>Q', struct.pack('>d', x))[0]
    return (1 << 64) - bits if bits >> 63 else bits + (1 << 63)


def delta(rows):
    vals = []
    for path, old, new in rows:
        check(math.isfinite(old) and math.isfinite(new), 'nonfinite')
        vals.append((abs(old-new), abs(ordered(old)-ordered(new)), path, old, new))
    largest = max(vals)
    return dict(compared=len(vals), changed=sum(a != 0 for a, *_ in vals),
                max_abs=largest[0], max_ulp=max(v[1] for v in vals),
                max_abs_path=largest[2], old=largest[3], regenerated=largest[4])


def s8e():
    parent = ROOT/'evidence/e7_s8_e_frozen_joint_selection'
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder)
        for stage in (study.snapshot, study.generate, study.infer, study.score):
            stage(out)
        hashes = {k: [sha((d/k).read_bytes()) for d in (parent,out)] for k in study.FILES}
        key = study.FILES[3]
        predictions = [read(d/key)['predictions'] for d in (parent,out)]
        check(len(predictions[0]) == len(predictions[1]) == 56, 'prediction support')
        families, post, field = [], [], []
        decision_diff, changed = [], []
        for a,b in zip(*predictions):
            case = a['case_id']
            if a != b:
                changed.append(case)
            check(case == b['case_id'], 'changed case order')
            x,y = a['result'].copy(), b['result'].copy()
            if x['decision'] != y['decision']:
                decision_diff.append(case)
            for name,rows in [('family_log_evidence',families),('family_posterior_conditional_on_model',post)]:
                left,right = x.pop(name),y.pop(name)
                check(left.keys() == right.keys(), 'family keys')
                rows.extend((case+'/'+k,v,right[k]) for k,v in left.items())
            f='physical_field_class_probability_conditional_on_assumed_law'
            field.append((case,x.pop(f),y.pop(f)))
            check(x == y, 'other prediction metadata changed')
        scores = [read(d/study.FILES[6]) for d in (parent,out)]
        for idx,d in enumerate((parent,out)):
            check(read(d/study.FILES[4])['inference_sha256'] ==
                  scores[idx].pop('frozen_inference_sha256') == hashes[key][idx], 'seal')
        regimes = [r.pop('regimes') for r in scores]
        check(scores[0] == scores[1] and regimes[0].keys()==regimes[1].keys(), 'score metadata')
        summary=[]
        for regime, a in regimes[0].items():
            b=regimes[1][regime]
            check(a.keys()==b.keys(),'regime fields')
            summary.extend((regime+'/'+k,v,b[k]) for k,v in a.items())
        return {'sha256_frozen_then_local':hashes, 'changed_files':[k for k,(a,b) in hashes.items() if a!=b],
                'changed_predictions':changed,'decision_changes':decision_diff,
                'abstentions':sum(x['result']['decision'].startswith('ABSTAIN_') for x in predictions[1]),
                'families_log_evidence':delta(families),'family_posterior':delta(post),
                'field_class':delta(field),'descriptive_metrics':delta(summary),
                'own_seals_valid':True,'exact_pass':all(a==b for a,b in hashes.values())}


def d18():
    folder=ROOT/'evidence/e7_e3g_d18_research'
    frozen=read(folder/'D18_INDEPENDENT_GAUSS_JACOBI.json')
    local=compute(ROOT)
    match=local==frozen
    a,b=[d.pop('quadrature_order_results') for d in (frozen,local)]
    check(a.keys()==b.keys() and local==frozen,'D18 metadata')
    cert=read(folder/'D18_FINAL_MATHEMATICAL_CERTIFICATE.json')
    lo,hi=[Fraction(cert['complete_initial_pair_then_extinct_density_'+k+'_exact']) for k in ('lower','upper')]
    return {'exact_pass':match,'orders':delta([(k,v,b[k]) for k,v in a.items()]),
            'both_inside_rational_bounds':all(lo < Fraction.from_float(v) < hi for table in (a,b) for v in table.values()),
            'decision':local['decision'],'decision_changed':False}


def numerical_tilt(params, row, m, P, b):
    """Run the numerical assertions independently of the exact R83 digest verdict."""
    from ffbbp_research_reference import p1p2_r83_interval_count as calc
    report=calc.integrate(**params,N=32768 if params['count']==5 else 16384,max_normalized_width=1e-5)
    zmean=report['normalized_t_mean']['approx_mid']
    zvar=report['normalized_t_variance']['approx_mid']
    h=P@b/math.sqrt(params['variance'])
    mean=float(np.max(np.abs(m+h*zmean-np.asarray(row['posterior_mean']))))
    cov=float(np.max(np.abs(P+np.outer(h,h)*(zvar-1.)-np.asarray(row['posterior_covariance']))))
    return dict(mean_max_abs=mean,covariance_max_abs=cov,tolerance=1e-6,
                inside_numerical_tolerance=mean<1e-6 and cov<1e-6)


def backend():
    info={'python_compiler':platform.python_compiler(),'platform':sysconfig.get_platform(),
          'thread_requests':{k:os.environ[k] for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS')},
          'requested_core':os.environ.get('OPENBLAS_CORETYPE')}
    try:
        from threadpoolctl import threadpool_info
        info['loaded_libraries']=[{k:v for k,v in lib.items() if k!='filepath'}
                                  for lib in threadpool_info()]
    except ImportError:
        info['loaded_libraries']=None
    return info


def r83():
    cases=ROOT/'research_cases'
    fixtures=read(cases/'R83_SCALAR_COUNT_CERTIFICATION_FIXTURES.json')['fixtures']
    means,variances,mus,vs,rows=[],[],[],[],[]
    for data in fixtures:
        raw=(cases/data['source_case_file']).read_bytes()
        check(sha(raw)==data['source_case_sha256'],'source case hash')
        case=json.loads(raw)
        out=oracle.solve(case)
        row,=[r for r in out['components'] if r['id']==data['selected_component_id']]
        current=sha(json.dumps(row,sort_keys=True,separators=(',',':')).encode())
        ref=data['selected_component_sha256']
        k=data['fixture_id']
        params=data['params']
        c=case['c']
        check(c['exposure']==params['exposure'] and c['count']==params['count']
              and row['paired_report_origins']==data['paired'],'control mismatch')
        m=np.asarray(row['gaussian_base_mean'])
        P=np.asarray(row['gaussian_base_covariance'])
        b=np.zeros(len(m))
        b[1],b[2],b[-1]=c['field_gain'],c['nuisance_gain'],c['operator_gain']
        mus.append((k,params['mu'],float(b@m)))
        vs.append((k,params['variance'],float(b@P@b)))
        for j,i in enumerate((0,1,2,3,4,-1)):
            key=k+'/'+out['common_coordinates'][j]
            means.append((key,data['ref_b_selected_common_mean'][j],row['posterior_mean'][i]))
            variances.append((key,data['ref_b_selected_common_variances'][j],row['posterior_covariance'][i][i]))
        rows.append(dict(fixture=k, frozen_component=ref, regenerated_component=current,
                         same=current==ref, release=out['programme_release'],
                         regenerated_row=row, numerical_check=numerical_tilt(params,row,m,P,b)))
    return {'components':rows,
            'numerical_tilt_pass':all(x['numerical_check']['inside_numerical_tolerance'] for x in rows),
            'exact_pass':all(r['same'] for r in rows),
            'matching_source_cases':len(rows),'posterior_means':delta(means),'posterior_variances':delta(variances),
            'base_projection_mean':delta(mus),'base_projection_variance':delta(vs),
            'full_reference_component_bytes_available_in_fixture':False,
            'historical_tilt_tests_reach_moment_assertions':False if not any(r['same'] for r in rows) else None}


def collect():
    manifest=(BASE/'records/programme_r93.json').read_bytes()
    check(sha(manifest)==PIN,'R93 map')
    mapping=json.loads(manifest)
    from scripts.advance_programme import CHANGES, check_changes
    check_changes(BASE, mapping)
    altered={}
    for path, expected in mapping.items():
        if path in CHANGES:
            altered[path]=sha((ROOT/path).read_bytes())
        else:
            check(sha((ROOT/path).read_bytes())==expected,'changed historical source '+path)
    return dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
                machine=platform.machine(),environment=backend(),r93_paths_verified=len(mapping)-len(altered),excluded_candidate_modules=altered,S8E=s8e(),D18=d18(),R83=r83())


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--second', help='optional second Python interpreter')
    p.add_argument('--single',action='store_true')
    args=p.parse_args()
    if args.single:
        print(json.dumps(collect(),allow_nan=False))
    else:
        results=[collect()]
        if args.second:
            results.append(json.loads(subprocess.check_output([args.second,'-B',__file__,'--single'])))
        print(json.dumps({'diagnostic_only':True,'acceptance_changed':False,'r93_map_sha256':PIN,
                          'measurements':results},indent=2,sort_keys=True,allow_nan=False))
