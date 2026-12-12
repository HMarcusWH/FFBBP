"""Bounded sharded all-first-parent spatial certificate; freeze/merge/replay.

Never alters Phase B, dev39, or inherited D1-D7 evidence. No oracle labels.
"""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d8_all_parent_spatial import audit_shard,merge_shards,WORLD_COUNT
from ffbbp.common import Refusal

ROOT=Path(__file__).resolve().parents[1]
ORIGINAL=ROOT/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json'
OUT=ROOT/'evidence/e7_e3g_d8_research'
SHARDS=[(i,min(i+128,WORLD_COUNT)) for i in range(0,WORLD_COUNT,128)]
D7_SHA='65efb790c6578da330600096c1a31628c11e1e7dfdeac65f44ef8be356101e1c'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,obj):path.write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')

def load():
    source=json.loads(ORIGINAL.read_text())
    if set(source)!=set(('schema','research_claim','model','profile','epochs','quadrature_order')) or source['quadrature_order']!=2 or source['research_claim']!='SOFT_ONLY':
        raise Refusal('D8 source scenario must match frozen D7 q2 observed-only schema')
    m=GaussianGroupBridgeModel.from_dict(source['model'])
    p=SelectedGaussianProfile.from_dict(source['profile'])
    ep=tuple(SelectedGaussianEpoch.from_dict(x) for x in source['epochs'])
    if len(ep)!=2 or ep[1].status('B')!='ACTIVE' or not ep[1].epoch.opportunities[1].marks:
        raise Refusal('D8 frozen second-epoch Gaussian observation context changed')
    return m,p,ep

def merge(d):
    m,p,ep=load()
    parts=[]
    for a,b in SHARDS:
        path=d/f'D8_SHARD_{a:04d}_{b:04d}.json'
        if not path.is_file():raise Refusal('D8 missing required shard '+path.name)
        parts.append(json.loads(path.read_text()))
    result=merge_shards(parts,m,p,ep)
    save(d/'D8_FULL_SPATIAL_COVERAGE.json',result)
    prior=d/'D8_INDEPENDENT_FROZEN.json'
    if not prior.exists():
        raise Refusal('D8 missing independent verification source-record, no merge promotion')
    independent=json.loads(prior.read_text())
    if not independent['all_transition_spatial_janossy_inside_exact_real_intervals']:
        raise Refusal('D8 independent reference checks do not pass')
    prior_parent=Path(__file__).resolve().parents[2]/'immutable_source_artifacts/FFBBP_E7_E3G_D7_SCOPED_RESEARCH_DELTA_2026-10-15.zip'
    if not prior_parent.is_file() or sha(prior_parent)!=D7_SHA:
        raise Refusal('D8 direct immutable parent unavailable or altered')
    protocol={'schema':'FFBBP_E7_E3G_D8_FROZEN_LOCAL_PROTOCOL_V1',
       'research_claim':'SOFT_ONLY','decision':'ABSTAIN',
       'immutable_parent_D7_sha256':D7_SHA,'source_scenario_sha256':sha(ORIGINAL),
       'first_parent_ranges':SHARDS,'all_1058_first_parent_spatial_conditionals_covered':True,
       'all_1153156_complete_transition_arithmetic_certified':False,
       'float_product_summation_and_inverse_beta_errors_certified':False,
       'Gaussian_full_evidence_or_continuum_posterior_certified':False,
       'source_test_label_not_external_calibration':True,
       'independent_witness_checks':independent['witnesses_checked']}
    save(d/'D8_FROZEN_PROTOCOL.json',protocol)
    names=[f'D8_SHARD_{a:04d}_{b:04d}.json' for a,b in SHARDS]
    names+=['D8_INDEPENDENT_BUNDLE.json','D8_INDEPENDENT_FROZEN.json','D8_FULL_SPATIAL_COVERAGE.json','D8_FROZEN_PROTOCOL.json']
    hashes={n:sha(d/n) for n in names}
    # This digest file records the entire frozen output set; it does not hash itself.
    save(d/'D8_FROZEN_CONTENT_HASHES.json',hashes)
    return {'schema':'FFBBP_D8_FREEZE_OR_REPLAY_V1','file_count':len(names), 'hashes':hashes}

def independent(d):
    # Deterministic source-selected witness set from positions distributed
    # across the *full* first-parent support. The high precision script itself
    # never imports FFBBP and reconstructs original model law from raw JSON.
    from ffbbp.e7_e3g_population_quadrature import transition_row
    from ffbbp.e7_e3g_d7_second_epoch_certificate import (
      _source_spatial_row,_spatial_reference,
      _full_transition_interval_at_source_W)
    from ffbbp.e7_e3g_d4_two_epoch_reference import fixed_world_any_epoch_binary64_subcertificate
    m,p,ep=load();root=transition_row(m,None,2)
    indices=(0,17,121,255,383,529,743,895,1001,1057)
    records=[]
    for idx in indices:
        parent=root[idx][0];row=transition_row(m,parent,2)
        for j in (0,len(row)//2,len(row)-1):
            child,weight=row[j];core=child[0]
            ids=tuple(x[0] for x in core[2]);ws=tuple(x[2] for x in core[2])
            srcsp=dict(_source_spatial_row(m,parent,child))
            sites=tuple(x[1] for x in core[2])
            refsp=_spatial_reference(m.group.base,parent[0],ids,core[3],core[0],ws)
            tlo,thi=_full_transition_interval_at_source_W(m,parent,child,
               spatial_reference=refsp)
            obs=fixed_world_any_epoch_binary64_subcertificate(m,ep[1],p,child)
            records.append({'parent_index':idx,'child_index':j,'parent_world':parent,
               'world':child,'source_transition_binary64':weight,
               'source_spatial_binary64':srcsp[sites],
               'spatial_exact_real_interval':[str(refsp[sites][0]),str(refsp[sites][1])],
               'transition_ideal_at_float_W_interval':[str(tlo),str(thi)],
               'source_transition_error_upper_exact':str(max(abs(tlo-FloatFraction(weight)),abs(thi-FloatFraction(weight)))),
               'source_janossy_binary64':obs['source_binary64_float'],
               'source_janossy_exact_real_interval':[obs['true_fixed_binary_W_density_lower_exact'],obs['true_fixed_binary_W_density_upper_exact']],
               'source_janossy_error_upper_exact':obs['source_absolute_error_upper_exact']})
    bundle={'schema':'FFBBP_D8_SOURCE_SEPARATED_NONTRUTH_WITNESSES_V1',
       'claim':'SOFT_ONLY','model':json.loads(ORIGINAL.read_text())['model'],
       'profile':json.loads(ORIGINAL.read_text())['profile'],
       'epoch':json.loads(ORIGINAL.read_text())['epochs'][1],
       'witnesses':records}
    path=d/'D8_INDEPENDENT_BUNDLE.json';save(path,bundle)
    out=d/'D8_INDEPENDENT_FROZEN.json'
    verifier=ROOT/'scripts/e7_e3g_d7_high_precision_independent.py'
    subprocess.run([sys.executable,str(verifier),'--bundle',str(path),'--out',str(out)],check=True)
    data=json.loads(out.read_text())
    if not data['all_transition_spatial_janossy_inside_exact_real_intervals'] or data['witnesses_checked']!=len(records):
        raise Refusal('D8 independent high-precision mathematical checks failed')
    return data

from fractions import Fraction
FloatFraction=lambda p:Fraction.from_float(float(p))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--stage',choices=['shard','independent','merge'],required=True)
    ap.add_argument('--start',type=int);ap.add_argument('--stop',type=int)
    ap.add_argument('--destination',default=None)
    args=ap.parse_args();d=Path(args.destination) if args.destination else OUT
    d.mkdir(parents=True,exist_ok=True)
    if args.stage=='shard':
        if (args.start,args.stop) not in SHARDS:raise Refusal('D8 only declared exact source-frozen shards allowed')
        m,p,ep=load();data=audit_shard(m,p,ep,start=args.start,stop=args.stop)
        path=d/f'D8_SHARD_{args.start:04d}_{args.stop:04d}.json';save(path,data)
        print(json.dumps({'shard':[args.start,args.stop],'spatial_rows':data['all_distinct_T2_spatial_rows_certified_for_these_parents'],
         'arc_count':data['T2_transition_arcs_enumerated'],'sha256':sha(path)}))
    elif args.stage=='independent':
        data=independent(d)
        print(json.dumps({'source_separated_witnesses_checked':data['witnesses_checked'],'all_inside':data['all_transition_spatial_janossy_inside_exact_real_intervals']}))
    else:
        print(json.dumps(merge(d),sort_keys=True,indent=2))

if __name__=='__main__':main()
