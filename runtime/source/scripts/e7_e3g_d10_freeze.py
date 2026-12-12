"""D10 deterministic thin-release freeze/replay, requires exact D9 parent ZIP.

Stage outputs are scoped transition-only research. The complete D9 source is NOT
copied/rewritten in the thin D10 release; parent identity is a hard prerequisite.
"""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from ffbbp.common import Refusal,digest
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d10_first_epoch_certificate import audit_first_epoch
from ffbbp.e7_e3g_d10_transition_only_posterior import combine_transition_only

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'evidence/e7_e3g_d10_research'
EXPECTED_PARENT_SHA='17910aff1231c568e82a9dd4e0859bdeb6c0e87aa3a066d7fcecce61d1187a74'
EXPECTED_D8_SHA='15a63ecfb7b2109e9b019fb144208121fe3f2ac8c589169e26a22f0a9c63b9bf'
EXPECTED_D9_SHA='5060b3edb1bdec16567b1c8de5f4d0781b81e6027bae83b2226491f99fb30f0f'
EXPECTED_LEGACY_ZERO_SHA='2c4eb0d31e93d7f8ec639800a5bd8596bca1130ae6b7d9ef6780b0f46b8a0f37'
PINNED_SCENARIOS={
 'SECOND_MARK':('e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json','e79360ad360d96570f929f34aa1d4a455d1d47c540aa2c796f8fccadce42ebc5'),
 'FIRST_MARK':('e7_e3g_d4_research/SCENARIO_T2_Q2_ONE_MARK_SYNTHETIC.json','050b627454e3b38cd04eb3be2a309b93ddf8aaefe5b106734ae0431cef72f330'),
}
CORE=['D10_SCENARIO_T2_Q2_NO_MARK_SYNTHETIC.json','D10_FIRST_EPOCH_ALL_1058_CERTIFICATE.json',
      'D10_TRANSITION_ONLY_SECOND_MARK.json','D10_TRANSITION_ONLY_FIRST_MARK.json',
      'D10_TRANSITION_ONLY_ZERO_MARK.json','D10_INDEPENDENT_DECIMAL_WITNESSES.json',
      'D10_INDEPENDENT_RATIO_SECOND_MARK.json','D10_INDEPENDENT_RATIO_FIRST_MARK.json',
      'D10_INDEPENDENT_RATIO_ZERO_MARK.json','D10_FROZEN_PROTOCOL.json']

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        while buf:=f.read(8<<20):h.update(buf)
    return h.hexdigest()

def save(path,z):
    Path(path).write_text(json.dumps(z,sort_keys=True,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

def load_scenario(p):
    x=json.loads(Path(p).read_text())
    if set(x)!={'schema','research_claim','model','profile','epochs','quadrature_order'} or x['research_claim']!='SOFT_ONLY' or x['quadrature_order']!=2:
        raise Refusal('D10 strictly observation-only q2 source schema required')
    model=GaussianGroupBridgeModel.from_dict(x['model'])
    profile=SelectedGaussianProfile.from_dict(x['profile'])
    epochs=tuple(SelectedGaussianEpoch.from_dict(z) for z in x['epochs'])
    return model,profile,epochs

def run(dest,parent,*,new_freeze):
    if not parent or not Path(parent).is_file() or sha(parent)!=EXPECTED_PARENT_SHA:
        raise Refusal('D10 exact immutable D9 parent ZIP required for reproduction')
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    scenarios={}
    for name,(relative,pin) in PINNED_SCENARIOS.items():
        fn=ROOT/'evidence'/relative
        if sha(fn)!=pin:raise Refusal('D10 inherited source scenario hash mismatch')
        scenarios[name]=(fn,load_scenario(fn))
    original=ROOT/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json'
    if sha(original)!=EXPECTED_LEGACY_ZERO_SHA:raise Refusal('D10 original zero-return observation file changed')
    original_json=json.loads(original.read_text())
    original_json['quadrature_order']=2
    save(dest/'D10_SCENARIO_T2_Q2_NO_MARK_SYNTHETIC.json',original_json)
    scenarios['ZERO_MARK']=(dest/'D10_SCENARIO_T2_Q2_NO_MARK_SYNTHETIC.json',load_scenario(dest/'D10_SCENARIO_T2_Q2_NO_MARK_SYNTHETIC.json'))
    mm,pp,ee=scenarios['SECOND_MARK'][1]
    first=audit_first_epoch(mm,pp,ee)
    save(dest/'D10_FIRST_EPOCH_ALL_1058_CERTIFICATE.json',first)
    d8_path=ROOT/'evidence/e7_e3g_d8_research/D8_FULL_SPATIAL_COVERAGE.json'
    d9_path=ROOT/'evidence/e7_e3g_d9_research/D9_COMPLETE_T2_FIXED_W_SUBCERTIFICATE.json'
    if sha(d8_path)!=EXPECTED_D8_SHA or sha(d9_path)!=EXPECTED_D9_SHA:
        raise Refusal('D10 frozen complete second-epoch source evidence identity mismatch')
    d8=json.loads(d8_path.read_text());d9=json.loads(d9_path.read_text())
    for name,(scenario,(m,p,epochs)) in scenarios.items():
        if (m.model_digest!=mm.model_digest or digest(p.to_dict())!=digest(pp.to_dict())):
            raise Refusal('D10 transitions cannot transfer across models/profiles')
        res=combine_transition_only(m,p,epochs,first,d8,d9)
        save(dest/f'D10_TRANSITION_ONLY_{name}.json',res)
        subprocess.run([sys.executable,str(ROOT/'scripts/e7_e3g_d10_independent_algebra.py'),
                        '--input',str(dest/f'D10_TRANSITION_ONLY_{name}.json'),
                        '--out',str(dest/f'D10_INDEPENDENT_RATIO_{name}.json')],check=True,
                        stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable,str(ROOT/'scripts/e7_e3g_d10_independent_decimal.py'),
                    '--scenario',str(scenarios['SECOND_MARK'][0]),
                    '--bundle',str(dest/'D10_FIRST_EPOCH_ALL_1058_CERTIFICATE.json'),
                    '--out',str(dest/'D10_INDEPENDENT_DECIMAL_WITNESSES.json')],check=True,
                    stdout=subprocess.DEVNULL)
    md=mm.model_digest
    protocol={'schema':'FFBBP_E7_E3G_D10_FROZEN_SCOPE_V1','claim':'SOFT_ONLY',
      'decision':'ABSTAIN_FULL_SOURCE_POSTERIOR_AND_PHYSICAL_QUALIFICATION',
      'immutable_D9_parent_archive_SHA256':EXPECTED_PARENT_SHA,
      'model_sha256':md,'profile_sha256':digest(pp.to_dict()),
      'q2_first_states':1058,'T2_second_arcs_inherited':1153156,
      'reused_D8_spatial_SHA256':EXPECTED_D8_SHA,'reused_D9_composed_SHA256':EXPECTED_D9_SHA,
      'source_transition_observation_independence':'transition_row(model,old,order) never consumes epochs; permitted within pinned model and profile only',
      'study_worlds':['SECOND_MARK','FIRST_MARK','ZERO_MARK'],
      'frozen_input_sha256':{name:sha(file) for name,(file,_) in scenarios.items()},
      'first_epoch_source_vs_ideal_at_emitted_W_certified':True,
      'transition_only_posterior_perturbation_at_fixed_emitted_W_and_exact_likelihood_certified':True,
      'actual_source_mark_likelihood_IEEE_errors_certified':False,
      'source_fsum_accumulation_error_certified':False,
      'W_quantile_displacement_certified_in_posterior':False,
      'continuous_W_bias_certified':False,
      'any_actor_identification_or_production_action':False}
    save(dest/'D10_FROZEN_PROTOCOL.json',protocol)
    digestmap={n:sha(dest/n) for n in CORE}
    if new_freeze:
        save(dest/'D10_FROZEN_CONTENT_HASHES.json',digestmap)
    else:
        frozen_path=OUTPUT/'D10_FROZEN_CONTENT_HASHES.json'
        if not frozen_path.is_file():raise Refusal('D10 no frozen hashes available')
        previous=json.loads(frozen_path.read_text())
        if digestmap!=previous:raise Refusal('D10 research outputs no longer byte-identical')
    return {'status':'PASS','frozen_files':len(CORE),'first_L1':first['first_epoch_initial_probability_L1_error_upper_display'],
            'posterior_event_bounds':{k:json.loads((dest/f'D10_TRANSITION_ONLY_{k}.json').read_text())['terminal_event_posterior_transition_only_error_upper_display'] for k in scenarios}}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=['freeze','replay'],required=True)
    parser.add_argument('--parent-zip',required=True);parser.add_argument('--out')
    a=parser.parse_args()
    dest=a.out or OUTPUT
    print(json.dumps(run(dest,a.parent_zip,new_freeze=a.stage=='freeze'),sort_keys=True,indent=2))
