"""Diagnostic comparisons kept strictly separate from the inherited test outcomes."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compatibility as suite
sys.path.pop(0)

# A diagnostic drift alarm for these fixed-scale examples. This is neither a
# proof of rounding error nor a replacement for the historical exact tests.
ALARM = 64 * sys.float_info.epsilon
TILT = 1e-6
DIAGNOSTIC_PIN='f8ecaee2d810fe18daceb0859d54189a83829e3db5423b093fa3649be563d5fa'
FIXTURES=suite.SOURCE/'research_cases/R83_SCALAR_COUNT_CERTIFICATION_FIXTURES.json'
PIN='7b674084b4c8cc0fc85e7b38b0a75bbe972187071afc9f70e9c74082f8be9bec'


def digest(row):
    return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(',',':'),
                                     allow_nan=False).encode()).hexdigest()


def small(value, limit, *, strict=False):
    if type(value) not in (int,float) or not math.isfinite(value) or value<0:
        return False
    return value<limit if strict else value<=limit


def drift(section, expected):
    return all(section[k]['compared']==size and small(section[k]['max_abs'],ALARM)
               for k,size in expected.items())


def original_rows(path, fixtures):
    """Only original rows that reproduce the archived digests can extend coverage."""
    if path is None:
        return {}
    suite.regular(path)
    suite.require(path.stat().st_size<=8*1024*1024,'oversized original row bundle')
    def unique(pairs):
        suite.require(len(dict(pairs))==len(pairs),'duplicate JSON key')
        return dict(pairs)
    rows=json.loads(path.read_bytes(),object_pairs_hook=unique)
    suite.require(set(rows)=={f['fixture_id'] for f in fixtures},'wrong original row set')
    for f in fixtures:
        row=rows[f['fixture_id']]
        suite.require(digest(row)==f['selected_component_sha256'],'original component digest')
    return rows


def compare_full(a,b):
    if type(a)!=type(b):
        return False
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(compare_full(a[k],b[k]) for k in a)
    if isinstance(a,list):
        return len(a)==len(b) and all(compare_full(x,y) for x,y in zip(a,b))
    if type(a) is float:
        return small(abs(a-b),ALARM)
    return a==b


def evaluate(measured, originals=None):
    """Evaluate the out-of-band screen on a freshly measured or stored observation."""
    suite.checked(FIXTURES,PIN)
    fixtures=json.loads(FIXTURES.read_bytes())['fixtures']
    full=original_rows(originals,fixtures)
    d,s,r=[measured[name] for name in ('D18','S8E','R83')]
    errors=[]
    if (d['orders']['compared']!=3 or not small(d['orders']['max_ulp'],1)
        or d['both_inside_rational_bounds'] is not True or d['decision_changed'] is not False
        or d['decision']!='ABSTAIN_DIAGNOSTIC_ONLY'):
        errors.append('D18 rational enclosure, adjacent binary64 or decision')
    hashes=s['sha256_frozen_then_local']
    changed={k for k,(a,b) in hashes.items() if a!=b}
    permitted={'SEALED_INFERENCE.json','INFERENCE_SEAL.json','FROZEN_DESCRIPTIVE_SCORE.json'}
    if (len(hashes)!=7 or changed!=set(s['changed_files']) or not changed<=permitted
        or s['abstentions']!=56 or s['decision_changes']!=[] or s['own_seals_valid'] is not True
        or not drift(s,{'families_log_evidence':392,'family_posterior':392,
                        'field_class':56,'descriptive_metrics':16})):
        errors.append('S8E fixed evidence, decisions, seals or numerical drift')
    if not drift(r,{'posterior_means':48,'posterior_variances':48,
                    'base_projection_mean':8,'base_projection_variance':8}):
        errors.append('R83 retained coordinates')
    rows=r['components']
    suite.require(len(rows)==r['matching_source_cases']==8,'expected eight regenerations')
    matches=0
    for f,row in zip(fixtures,rows,strict=True):
        name=f['fixture_id']
        value=row['regenerated_row']
        suite.require(name==row['fixture'] and row['frozen_component']==f['selected_component_sha256']
                      and digest(value)==row['regenerated_component']
                      and value['id']==f['selected_component_id']
                      and value['paired_report_origins'] is f['paired'],'R83 row binding')
        exact=row['frozen_component']==row['regenerated_component']
        suite.require(row['same'] is exact,'inconsistent R83 digest verdict')
        matches+=exact
        check=row['numerical_check']
        if (row['release']!='DENY_FULL_RELEASE' or check['tolerance']!=TILT
            or check['inside_numerical_tolerance'] is not True
            or not all(small(check[k],TILT,strict=True)
                       for k in ('mean_max_abs','covariance_max_abs'))):
            errors.append(name+' tilt comparison or authority')
        if full and not compare_full(full[name],value):
            errors.append(name+' original full row')
    suite.require(r['exact_pass'] is (matches==8) and s['exact_pass'] is (not changed),
                  'inconsistent exact identity flags')
    return {
        'scope':'Diagnostic only. Does not confer an inherited pass or change acceptance.',
        'profile':{k:measured[k] for k in ('python','numpy','scipy','machine')},
        'observations_sha256':digest(measured),'screen_passed':not errors,'alerts':errors,
        'acceptance_changed':False,'release_authorized':False,
        'post_hoc_abs_alarm':ALARM,'r83_strict_moment_limit':TILT,
        'd18_max_ulp':d['orders']['max_ulp'],'d18_inside_bounds':d['both_inside_rational_bounds'],
        's8e_changed_predictions':s['changed_predictions'],'s8e_abstentions':s['abstentions'],
        's8e_max_log_error':s['families_log_evidence']['max_abs'],
        's8e_max_probability_error':s['family_posterior']['max_abs'],
        'r83_max_retained_mean_error':r['posterior_means']['max_abs'],
        'r83_max_retained_variance_error':r['posterior_variances']['max_abs'],
        'r83_max_tilt_mean_error':max(x['numerical_check']['mean_max_abs'] for x in rows),
        'r83_max_tilt_covariance_error':max(x['numerical_check']['covariance_max_abs'] for x in rows),
        'r83_original_full_rows_provided':len(full),
        'uncompared_original_full_rows':0 if full else 8-matches,
        'exact_observations':{'d18':d['exact_pass'],'s8e':s['exact_pass'],
                              'r83_component_hash_matches':matches}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--originals',type=Path,help='optional map of all eight original component rows')
    args=parser.parse_args()
    suite.frozen_source()
    diagnostic=HERE.parent/'portability.py'
    suite.checked(diagnostic,DIAGNOSTIC_PIN)
    data=subprocess.check_output([sys.executable,'-I','-B',str(diagnostic),'--single'])
    result=evaluate(json.loads(data),args.originals)
    print(json.dumps(result,sort_keys=True,allow_nan=False,indent=2))
    return 0 if result['screen_passed'] else 1


if __name__=='__main__':
    sys.exit(main())
