#!/usr/bin/env python3
"""Freeze/replay source-pinned E7↔E3/G Phase D2 bounded ideal-model math.

All tests and outputs are local mathematical/source checks. Never treated as
external preregistration, physical calibration, complete IEEE754 error or
actual q>1 T2 interacting filter evaluation.
"""
from __future__ import annotations
import argparse,hashlib,json,sys
from fractions import Fraction as F
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R));sys.path.insert(0,str(R/'scripts'))
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile
from ffbbp.e7_e3g_d2_population_moments import (
 certified_first_two_epoch_moments,moment_weighted_two_epoch_TV,denominator_guard_posterior_envelope)
from verify_e7_e3g_d2_moments_independent import evaluate

DEST=R/'evidence/e7_e3g_d2_research'
BASE=R/'evidence/e7_e3g_c_count_bounds'
PARENT_PROTOCOL=R/'evidence/e7_e3g_d_research/FROZEN_LOCAL_PROTOCOL.json'
ADDED=(
 'ffbbp/e7_e3g_d2_population_moments.py',
 'scripts/e7_e3g_d2_reference.py',
 'scripts/verify_e7_e3g_d2_moments_independent.py',
 'tests/test_e7_e3g_d2_population_moments.py',
 'docs/E7_E3G_D2_POPULATION_MOMENT_AND_DENOMINATOR_THEOREMS.md',
)

def enc(x):return (json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()

def _input():
    raw=(BASE/'SCENARIO_TWO_Q3.json').read_bytes()
    scenario=json.loads(raw)
    return scenario,GaussianGroupBridgeModel.from_dict(scenario['model']),SelectedGaussianProfile.from_dict(scenario['profile'])

def generate():
    scenario,m,p=_input()
    output={}
    output['MOMENTS_B016_B017_TWO_EPOCH.json']=enc(certified_first_two_epoch_moments(m,p))
    both=({'A':'SCHEDULED','B':'SCHEDULED'},)*2
    for q in (1,2,3):
        output[f'T2_COARSENED_TV_Q{q}.json']=enc(moment_weighted_two_epoch_TV(m,p,q,both))
    absent=({'A':'UNAVAILABLE','B':'UNAVAILABLE'},)*2
    output['T2_COARSENED_TV_Q3_ALL_UNAVAILABLE.json']=enc(moment_weighted_two_epoch_TV(m,p,3,absent))
    benchmark=moment_weighted_two_epoch_TV(m,p,3,both)
    output['T2_POSTERIOR_DENOMINATOR_REFUSAL.json']=enc(denominator_guard_posterior_envelope(
        tv_upper=F(benchmark['two_epoch_TV_upper_exact']),
        base_event_interval=(F(1,5),F(1,5)),
        base_event_and_claim_interval=(F(1,10),F(1,10)),
        observation_type='DISCRETE_G_AND_EP_MU_CATEGORIES_T2',
        evidence_assumption='ASSUMED_NOT_AUDITED_SOURCE_MASS'))
    output['CONDITIONAL_POSTERIOR_THEOREM_TOY_ONLY.json']=enc(denominator_guard_posterior_envelope(
        tv_upper=F(1,20),base_event_interval=(F(9,10),F(9,10)),
        base_event_and_claim_interval=(F(1,2),F(1,2)),
        observation_type='DISCRETE_G_AND_EP_MU_CATEGORIES_T2',
        evidence_assumption='ASSUMED_NOT_AUDITED_SOURCE_MASS'))
    independent=evaluate(scenario)
    independent['scenario_sha256']=sha((BASE/'SCENARIO_TWO_Q3.json').read_bytes())
    output['INDEPENDENT_100_DIGIT_POPULATION_REDERIVATION.json']=enc(independent)
    # Independence is algorithmic, not physical, and does not prove exact exp bounds.
    outmom=json.loads(output['MOMENTS_B016_B017_TWO_EPOCH.json'])
    # 65 displayed digits > 48-grid enclosure; source-equation high precision
    # must be *inside* the rational bounds for the first moment.
    numeric=F(independent['E_N1_highprecision'])
    assert F(outmom['E_N1_lower_exact'])<=numeric<=F(outmom['E_N1_upper_exact'])
    assert F(independent['E_N2_envelope_highprecision'])<=F(outmom['E_N2_upper_exact'])
    return output

def _verify_D1_unchanged():
    parent=json.loads(PARENT_PROTOCOL.read_text())
    if parent['schema']!='FFBBP_E7_E3G_D_SCOPED_LOCAL_FREEZE_V1':raise RuntimeError('D1 parent protocol scope mismatch')
    for fn,h in parent['phase_D_delta_scientific_sources'].items():
        if sha((R/fn).read_bytes())!=h:raise RuntimeError('D1 FROZEN SOURCE ALTERED: '+fn)
    for fn,h in parent['phase_D_stages'].items():
        if sha((R/'evidence/e7_e3g_d_research'/fn).read_bytes())!=h:raise RuntimeError('D1 FROZEN EVIDENCE ALTERED: '+fn)
    return parent

def freeze():
    prior=_verify_D1_unchanged()
    result=generate()
    DEST.mkdir(parents=True,exist_ok=True)
    for name,b in result.items(): (DEST/name).write_bytes(b)
    proto={
      'schema':'FFBBP_E7_E3G_D2_SCOPED_LOCAL_MATHEMATICAL_FREEZE_V1',
      'claim':'SOFT_ONLY','decision':'ABSTAIN',
      'phase_D1_source_patch_sha256':prior['source_patch_parent_SHA256'],
      'phase_C_original_dev39_complete_archive_SHA256':prior['immutable_complete_dev39_parent_SHA256'],
      'phase_D2_added_source_sha256':{path:sha((R/path).read_bytes()) for path in ADDED},
      'phase_D2_frozen_reference_sha256':{name:sha(b) for name,b in result.items()},
      'old_D1_scientific_source_hashes_verified':len(prior['phase_D_delta_scientific_sources']),
      'old_D1_frozen_stage_hashes_verified':len(prior['phase_D_stages']),
      'staged_output_count':len(result),
      'input_scenario_sha256':sha((BASE/'SCENARIO_TWO_Q3.json').read_bytes()),
      'not_qualified':[
       'source q>1 two-entity T2 filtering runtime still refuses',
       'actual source IEEE754 population/transitions/Gaussian math and survivor betaincinv not certified',
       'coarsened TV cannot be applied to Gaussian pointwise Janossy densities',
       'no independently source-verified Q(event) lower bound or conditional posterior',
       'no physical sensor, reporting, clock, mechanism/actor or field validation',
       'not a complete post2.dev40 build or full 1216 inherited regression run',
      ],
      'local SHA freeze not third party timestamp':True,
    }
    (DEST/'D2_FROZEN_LOCAL_PROTOCOL.json').write_bytes(enc(proto))
    print('D2 LOCAL FREEZE',len(result),'plus protocol, D1 inherited bytes verified, SOFT_ONLY')

def replay():
    prior=_verify_D1_unchanged()
    proto=json.loads((DEST/'D2_FROZEN_LOCAL_PROTOCOL.json').read_bytes())
    if proto['schema']!='FFBBP_E7_E3G_D2_SCOPED_LOCAL_MATHEMATICAL_FREEZE_V1':raise RuntimeError('D2 protocol mismatch')
    for name,h in proto['phase_D2_added_source_sha256'].items():
        if sha((R/name).read_bytes())!=h:raise RuntimeError('D2 source change: '+name)
    result=generate()
    if set(result)!=set(proto['phase_D2_frozen_reference_sha256']):raise RuntimeError('new/missing stages')
    for name,b in result.items():
        if b!=(DEST/name).read_bytes():raise RuntimeError('D2 numeric/research stage drift: '+name)
        if sha(b)!=proto['phase_D2_frozen_reference_sha256'][name]:raise RuntimeError('D2 SHA drift: '+name)
    print('D2 REPLAY BYTE-IDENTICAL',len(result),'source-separated conditional mathematical references. SOFT_ONLY')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stage',required=True,choices=('freeze','replay'))
    (freeze if p.parse_args().stage=='freeze' else replay)()
