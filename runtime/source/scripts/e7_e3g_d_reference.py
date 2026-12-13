#!/usr/bin/env python3
"""Generate/replay FFBBP E7/E3G-D frozen scoped mathematical research outputs.
This is NOT a physical experiment or an externally preregistered study.
"""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_d_quantile_temporal import (
    first_epoch_source_quantile_audit,ideal_two_epoch_coarsened_TV_bound)
from ffbbp.e7_e3g_d_gaussian_interval import fixed_world_selected_janossy_interval

DEST=R/'evidence/e7_e3g_d_research'
BASE=R/'evidence/e7_e3g_c_count_bounds'
SOURCES=(
  'ffbbp/e7_e3g_d_quantile_temporal.py',
  'ffbbp/e7_e3g_d_gaussian_interval.py',
  'scripts/e7_e3g_d_reference.py',
  'tests/test_e7_e3g_d_quantile_temporal.py',
  'tests/test_e7_e3g_d_gaussian_interval.py',
)

def encoding(x):return (json.dumps(x,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
def sha(x):return hashlib.sha256(x).hexdigest()

def generate():
    selected=json.loads((BASE/'SCENARIO_TWO_Q3.json').read_text())
    m=GaussianGroupBridgeModel.from_dict(selected['model'])
    p=SelectedGaussianProfile.from_dict(selected['profile'])
    schedule=({'A':'SCHEDULED','B':'SCHEDULED'},)*2
    results={}
    for q in (1,2,3):
        r=first_epoch_source_quantile_audit(m,p,q)
        results[f'QUANTILES_T1_Q{q}.json']=encoding(r)
        v=ideal_two_epoch_coarsened_TV_bound(m,p,q,schedule)
        results[f'COARSENED_LAW_T2_Q{q}.json']=encoding(v)
    for q in (2,3):
        test=json.loads((BASE/f'SCENARIO_JANOSSY_TWO_Q{q}.json').read_text())
        e=SelectedGaussianEpoch.from_dict(test['epoch'])
        row=transition_row(m,None,q)
        for n in (0,1,2):
            w=next(w for w,p0 in row if len(w[0][2])==n)
            r=fixed_world_selected_janossy_interval(m,p,e,w)
            r['world_digest_from_original_source_transition_row']=sha(encoding(w))
            r['world_entities']=n
            r['state_extraction']='first original Phase B T1 source transition_row item at cardinality n'
            results[f'JANOSSY_FIXED_G_T1_Q{q}_N{n}.json']=encoding(r)
    return results

def freeze():
    DEST.mkdir(parents=True,exist_ok=True)
    stage=generate()
    for name,b in stage.items(): (DEST/name).write_bytes(b)
    source_hashes={x:sha((R/x).read_bytes()) for x in SOURCES}
    protocol={
      'schema':'FFBBP_E7_E3G_D_SCOPED_LOCAL_FREEZE_V1','claim':'SOFT_ONLY',
      'source_patch_parent_SHA256':'b6d9e194ebaa570e09a990ca19b84b6d79ef651ca5fbe6044d1c5943ce1a1bf8',
      'immutable_complete_dev39_parent_SHA256':'8893ef0247070eef44c9e8a1a4713c540e821d1ceb43b07623244c52a1d022bf',
      'phase_D_delta_scientific_sources':source_hashes,
      'phase_D_stages':{n:sha(b) for n,b in stage.items()},
      'staged_file_count':len(stage),
      'not_qualified':['full inherited 1216 test suite not provided by Phase C source patch/wheel',
        'complete Phase C parent archive not re-extracted',
        'T2 q3 two-entity executable posterior enumeration','T2 posterior denominator',
        'general Beta survivor betaincinv accuracy','full source floating Gaussian/Poisson integration',
        'physical calibration, source authenticity, risk or actor attribution'],
      'local_freeze_not_independent_preregistration':True,
      'unconditional_abstention':True,
    }
    (DEST/'FROZEN_LOCAL_PROTOCOL.json').write_bytes(encoding(protocol))
    print('FROZEN',len(stage),'files, proof source hashes',len(SOURCES),'SOFT_ONLY')

def replay():
    proto=json.loads((DEST/'FROZEN_LOCAL_PROTOCOL.json').read_text())
    if proto['schema']!='FFBBP_E7_E3G_D_SCOPED_LOCAL_FREEZE_V1':raise RuntimeError('invalid protocol')
    for n,h in proto['phase_D_delta_scientific_sources'].items():
        if sha((R/n).read_bytes())!=h:raise RuntimeError('SOURCE DRIFT: '+n)
    staged=generate()
    if set(staged)!=set(proto['phase_D_stages']):raise RuntimeError('stage shape drift')
    for n,b in staged.items():
        if b!=(DEST/n).read_bytes():raise RuntimeError('STAGE BYTE DRIFT: '+n)
        if sha(b)!=proto['phase_D_stages'][n]:raise RuntimeError('STAGE DIGEST DRIFT: '+n)
    print('REPLAY PASS',len(staged),'source-bound, byte-identical local numerical/mathematical stages; SOFT_ONLY')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',choices=('freeze','replay'),required=True)
    action=parser.parse_args().stage
    (freeze if action=='freeze' else replay)()
