"""Freeze all D6 scope-specific outputs with independent high-precision checks."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from fractions import Fraction as F
from ffbbp.common import Refusal, digest
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d6_structural_factor_certificate import (
    enumerate_reachable_structural_audit,certified_no_birth_T2_source_float)

ROOT=Path(__file__).resolve().parents[1]
SCENARIOS={
    'EMPTY':ROOT/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json',
    'MARKED':ROOT/'evidence/e7_e3g_d4_research/SCENARIO_T2_Q2_ONE_MARK_SYNTHETIC.json',
}
OUT=ROOT/'evidence/e7_e3g_d6_research'

def save(path,obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')

def run():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=['freeze','replay'],required=True)
    parser.add_argument('--destination',default=None)
    args=parser.parse_args();destination=Path(args.destination) if args.destination else OUT
    destination.mkdir(parents=True,exist_ok=True)
    receipt=[];shared_audit=None; model_id=None
    for label,src in SCENARIOS.items():
        scenario=json.loads(src.read_text())
        if not isinstance(scenario,dict) or set(scenario)!={'schema','research_claim','model','profile','epochs','quadrature_order'} or scenario['schema']!='FFBBP_E7_E3G_B_INPUT_V1' or scenario['research_claim']!='SOFT_ONLY':
            raise Refusal('D6 requires exact preexisting observation-only synthetic scenarios')
        scenario['quadrature_order']=2
        model=GaussianGroupBridgeModel.from_dict(scenario['model'])
        profile=SelectedGaussianProfile.from_dict(scenario['profile'])
        epochs=tuple(SelectedGaussianEpoch.from_dict(x) for x in scenario['epochs'])
        structural=enumerate_reachable_structural_audit(model,profile,epochs)
        witness=certified_no_birth_T2_source_float(model,profile,epochs)
        if model_id is not None and model.model_digest!=model_id:
            raise Refusal('D6 two frozen cases must share model identity')
        model_id=model.model_digest
        if shared_audit is None:shared_audit=structural
        elif structural!=shared_audit:raise Refusal('D6 structural source code changed between scenarios')
        output=destination/f'D6_SOURCE_NO_BIRTH_{label}.json';save(output,witness)
        receipt.append(output.name)
        independent=destination/f'D6_INDEPENDENT_110D_{label}.json'
        subprocess.run([sys.executable,str(ROOT/'scripts/verify_e7_e3g_d6_no_birth_mpmath_independent.py'),
                        '--scenario',str(src),'--out',str(independent)],check=True,capture_output=True,text=True)
        chk=json.loads(independent.read_text())['result']['joint_no_birth_evidence']
        lo,hi=F(witness['ideal_normalized_two_epoch_no_birth_joint_lower_exact']),F(witness['ideal_normalized_two_epoch_no_birth_joint_upper_exact'])
        if not lo<F(chk)<hi:raise Refusal('D6 source-free high precision result disagrees with exact enclosure')
        receipt.append(independent.name)
    structural_path=destination/'D6_ALL_STRUCTURAL_GRID_Q2.json';save(structural_path,shared_audit)
    receipt.append(structural_path.name)
    protocol=destination/'D6_FROZEN_PROTOCOL.json'
    save(protocol,{'schema':'FFBBP_D6_FROZEN_LOCAL_PROTOCOL_V1',
                   'parent_release_sha256':'a6efa2f4543b772a66a0146c8d222ab8c9a3d4f595324f538ed40d3436ae929d',
                   'immutable_canonical_post2_dev39_sha256':'8893ef0247070eef44c9e8a1a4713c540e821d1ceb43b07623244c52a1d022bf',
                   'research_claim':'SOFT_ONLY','decision':'ABSTAIN',
                   'model_sha256':model_id,'source_scenarios':{
                       label:{'relative_path':str(src.relative_to(ROOT)),
                              'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest()}
                       for label,src in SCENARIOS.items()},
                   'a_posteriori_exhaustive_structural_parent_support':True,
                   'first_epoch_q2_spatial_grid_exhaustive':True,
                   'two_epoch_all_spatial_and_marked_arcs_certified':False,
                   'continuous_W_posterior_certified':False,
                   'source_free_crosscheck_is_noncertifying':True})
    receipt.append(protocol.name)
    print(json.dumps({'schema':'D6_REPLAY_RESULT','stage':args.stage,
                      'files':{p:hashlib.sha256((destination/p).read_bytes()).hexdigest() for p in receipt}},sort_keys=True,indent=2))

if __name__=='__main__':run()
