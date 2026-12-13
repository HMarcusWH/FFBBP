"""D9 bounded all-arc floating-product proof witness and cold replay stages."""
from __future__ import annotations
import argparse,json,hashlib,subprocess,sys
from pathlib import Path
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d9_product_ledger import audit_span,merge,WORLD_COUNT,TOTAL_SECOND_ARCS,GAMMA6

ROOT=Path(__file__).resolve().parents[1]
SCENARIO=ROOT/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json'
D8_RESULT=ROOT/'evidence/e7_e3g_d8_research/D8_FULL_SPATIAL_COVERAGE.json'
OUT=ROOT/'evidence/e7_e3g_d9_research'
SHARDS=[(i,min(i+128,WORLD_COUNT)) for i in range(0,WORLD_COUNT,128)]
PARENT_SHA='157bd6a20b18ec4b4c125fc65e93d4e5584e8948585b66b17a6938f4da125c82'
SCENARIO_SHA='e79360ad360d96570f929f34aa1d4a455d1d47c540aa2c796f8fccadce42ebc5'
D8_PARENT=Path(__file__).resolve().parents[2]/'immutable_source_artifacts/FFBBP_E7_E3G_D8_SCOPED_RESEARCH_DELTA_2026-10-15.zip'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,z):Path(p).write_text(json.dumps(z,sort_keys=True,indent=2)+'\n')
def load():
    if sha(SCENARIO)!=SCENARIO_SHA:raise Refusal('D9 frozen observation source changed')
    j=json.loads(SCENARIO.read_text())
    if set(j)!=set(('schema','research_claim','model','profile','epochs','quadrature_order')) or j['research_claim']!='SOFT_ONLY' or j['quadrature_order']!=2:
        raise Refusal('D9 disallowed research input semantics')
    m=GaussianGroupBridgeModel.from_dict(j['model']);p=SelectedGaussianProfile.from_dict(j['profile'])
    epochs=tuple(SelectedGaussianEpoch.from_dict(x) for x in j['epochs'])
    return m,p,epochs

def stage_independent(d):
    rows=[]
    for start,stop in SHARDS:
        rows.extend(json.loads((d/f'D9_SHARD_{start:04d}_{stop:04d}.json').read_text())['arithmetic_witnesses'])
    if len(rows)!=40:raise Refusal('D9 witness sample not 40 declared positions')
    names={(z['parent_index'],z['child_index']) for z in rows}
    if len(names)!=40:raise Refusal('D9 repeated independent witness index')
    save(d/'D9_INDEPENDENT_WITNESS_INPUT.json',{'schema':'FFBBP_E7_E3G_D9_ARITHMETIC_WITNESSES_V1',
         'model_source':'only emitted factors, synthetic q2 history','witnesses':rows})
    checker=ROOT/'scripts/e7_e3g_d9_independent_decimal.py'
    subprocess.run([sys.executable,str(checker),'--bundle',str(d/'D9_INDEPENDENT_WITNESS_INPUT.json'),
                   '--out',str(d/'D9_INDEPENDENT_DECIMAL.json')],check=True)
    return json.loads((d/'D9_INDEPENDENT_DECIMAL.json').read_text())

def stage_merge(d):
    m,p,ep=load()
    prior=json.loads(D8_RESULT.read_text())
    if prior.get('T2_transition_arcs_enumerated')!=TOTAL_SECOND_ARCS or prior.get('all_reachable_first_parents_spatial_conditionals_enclosed_at_emitted_W') is not True:
        raise Refusal('D9 requires frozen complete D8 spatial coverage')
    if not D8_PARENT.is_file() or sha(D8_PARENT)!=PARENT_SHA:
        raise Refusal('D9 immutable parent is not byte-for-byte the frozen D8 release')
    parts=[json.loads((d/f'D9_SHARD_{start:04d}_{stop:04d}.json').read_text()) for start,stop in SHARDS]
    result=merge(parts,m,p,ep)
    independent=json.loads((d/'D9_INDEPENDENT_DECIMAL.json').read_text())
    if independent.get('witnesses_checked')!=40 or independent.get('all_source_minus_exact_products_within_gamma6') is not True:
        raise Refusal('D9 independent decimal witness is missing or failed')
    result.update({'direct_D8_parent_SHA256':PARENT_SHA,
                   'D8_spatial_mathematical_certificate_hash':sha(D8_RESULT),
                   'independent_arithmetic_witnesses_checked':40})
    save(d/'D9_COMPLETE_EMITTED_FACTOR_PRODUCT_LEDGER.json',result)
    from ffbbp.e7_e3g_d9_component_composition import combine
    d6=json.loads((ROOT/'evidence/e7_e3g_d6_research/D6_ALL_STRUCTURAL_GRID_Q2.json').read_text())
    composition=combine(d6,prior,result)
    save(d/'D9_COMPLETE_T2_FIXED_W_SUBCERTIFICATE.json',composition)
    protocol={'schema':'FFBBP_E7_E3G_D9_FROZEN_PROTOCOL_V1','claim':'SOFT_ONLY','decision':'ABSTAIN',
      'canonical_post2_dev39_sha256':'8893ef0247070eef44c9e8a1a4713c540e821d1ceb43b07623244c52a1d022bf',
      'D8_parent_sha256':PARENT_SHA,'frozen_observations_sha256':sha(SCENARIO),
      'model_sha256':m.model_digest,'profile_sha256':__import__('ffbbp.common',fromlist=['digest']).digest(p.to_dict()),
      'shards':SHARDS,'observational_truth_external':False,
      'all_source_emitted_factor_products_checked':True,
      'source_B017_real_transcendentals_and_W_quantile_unbounded':True,
      'full_gaussian_marked_posterior_error_certified':False,
      'source_S7_detections_and_S8_signed_collusion_negatives_preserved':True}
    save(d/'D9_FROZEN_PROTOCOL.json',protocol)
    names=[f'D9_SHARD_{s:04d}_{e:04d}.json' for s,e in SHARDS]
    names+=['D9_INDEPENDENT_WITNESS_INPUT.json','D9_INDEPENDENT_DECIMAL.json',
        'D9_COMPLETE_EMITTED_FACTOR_PRODUCT_LEDGER.json',
        'D9_COMPLETE_T2_FIXED_W_SUBCERTIFICATE.json','D9_FROZEN_PROTOCOL.json']
    save(d/'D9_FROZEN_CONTENT_HASHES.json',{n:sha(d/n) for n in names})
    return {'status':'PASS','source_arcs':result['all_T2_source_arcs_verified'],'shards':len(SHARDS),
      'max_relative_product_error':float(__import__('fractions').Fraction(result['max_relative_source_product_error'])),
      'max_row_l1_error':float(__import__('fractions').Fraction(result['max_row_L1_source_product_error'])),
      'full_T2_at_emitted_W_row_L1_bound':composition['total_T2_row_L1_at_emitted_W_upper_display'],
      'gamma6':float(GAMMA6),'source-free_witnesses':40,'sha':sha(d/'D9_COMPLETE_EMITTED_FACTOR_PRODUCT_LEDGER.json')}

def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('--stage',required=True,choices=('shard','independent','merge'))
    arg.add_argument('--start',type=int);arg.add_argument('--stop',type=int)
    arg.add_argument('--destination')
    args=arg.parse_args();d=Path(args.destination) if args.destination else OUT;d.mkdir(parents=True,exist_ok=True)
    if args.stage=='shard':
        if (args.start,args.stop) not in SHARDS:raise Refusal('D9 shard range not frozen')
        m,p,ep=load();r=audit_span(m,p,ep,args.start,args.stop)
        f=d/f'D9_SHARD_{args.start:04d}_{args.stop:04d}.json';save(f,r)
        print(json.dumps({'shard':[args.start,args.stop],'arcs':r['arcs_checked'],'sha':sha(f)}),flush=True)
    elif args.stage=='independent':
        out=stage_independent(d);print(json.dumps({'independent':out['witnesses_checked'],'pass':True}),flush=True)
    else: print(json.dumps(stage_merge(d),sort_keys=True,indent=2),flush=True)
if __name__=='__main__':main()
