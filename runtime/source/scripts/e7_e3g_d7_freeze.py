"""D7 additive source-specific second-epoch audit; immutable inherited references."""
from __future__ import annotations
import argparse,copy,hashlib,json,subprocess,sys
from pathlib import Path
from fractions import Fraction as F
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d7_second_epoch_certificate import certified_second_epoch_factors

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json'
OUT=ROOT/'evidence/e7_e3g_d7_research'
PARENT='f942542c2ff40fb70d133c47fb376ea99722845499ae45f9a56ffcdba7c199e1'

def save(p,value):p.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')

def scenarios():
    origin=json.loads(BASE.read_text())
    if set(origin)!={'schema','research_claim','model','profile','epochs','quadrature_order'} or origin['quadrature_order']!=1:
        raise Refusal('D7 frozen original Phase B source scenario must be unmodified')
    origin['quadrature_order']=2
    result={'T2_EMPTY':origin}
    marked=copy.deepcopy(origin)
    for op in marked['epochs'][1]['epoch']['opportunities']:
        if op['sensor_id']=='B':
            if op['status']!='ACTIVE' or op['marks']:raise Refusal('D7 synthetic B mark fixture invalid')
            op['marks']=[[0.25]]
            op['source_sha256']=hashlib.sha256(b'D7 synthetic selected sensor B t1 one mark source').hexdigest()
            op['raw_origin_sha256']=hashlib.sha256(b'D7 synthetic selected sensor B t1 one mark origin').hexdigest()
            op['calibration_id']='D7-DEVELOPMENT-SYNTHETIC-NOT-AUTHENTICATED'
    result['T2_SECOND_MARK']=marked
    missing=copy.deepcopy(marked)
    for op in missing['epochs'][1]['epoch']['opportunities']:
        if op['sensor_id']=='A':
            if op['status']!='ACTIVE' or op['marks']:raise Refusal('D7 synthetic A missingness fixture invalid')
            op['status']='UNAVAILABLE'
            op['source_sha256']=hashlib.sha256(b'D7 synthetic sensor A t1 selective missing source').hexdigest()
            op['raw_origin_sha256']=hashlib.sha256(b'D7 synthetic sensor A t1 selective missing origin').hexdigest()
            op['calibration_id']='D7-DEVELOPMENT-SYNTHETIC-NOT-AUTHENTICATED'
    missing['epochs'][1]['scheduled_missing_sensors']=['A']
    result['T2_SECOND_MARK_MISSING_A']=missing
    return result

def run():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['freeze','replay'],required=True)
    ap.add_argument('--destination',default=None)
    args=ap.parse_args()
    dest=Path(args.destination) if args.destination else OUT;dest.mkdir(parents=True,exist_ok=True)
    inputs=scenarios();replay=[];model_digest=None;summary={};first_source=None
    for label,scenario in inputs.items():
        inp=dest/f'D7_SCENARIO_{label}.json';save(inp,scenario);replay.append(inp.name)
        m=GaussianGroupBridgeModel.from_dict(scenario['model']);p=SelectedGaussianProfile.from_dict(scenario['profile'])
        ep=tuple(SelectedGaussianEpoch.from_dict(v) for v in scenario['epochs'])
        if model_digest is not None and m.model_digest!=model_digest:raise Refusal('D7 model drift')
        model_digest=m.model_digest
        report=certified_second_epoch_factors(m,p,ep)
        if report['selected_q2_T2_transition_weights_certified']!=112 or report['second_spatial_probability_entries']<1500:
            raise Refusal('D7 source factor coverage regression')
        rpath=dest/f'D7_SOURCE_{label}.json';save(rpath,report);replay.append(rpath.name)
        bound={k:(float(F(report[k])) if k.endswith('_exact') else report[k]) for k in [
          'max_second_spatial_row_L1_upper_exact','max_selected_transition_abs_error_at_emitted_W_exact',
          'max_selected_second_epoch_janossy_abs_error_exact']}
        summary[label]={'checked_second_spatial_rows':report['all_conditional_spatial_rows_for_these_parents'],
           'checked_second_spatial_probabilities':report['second_spatial_probability_entries'],
           'checked_transition_weights':report['selected_q2_T2_transition_weights_certified'],
           'checked_second_janossy_values':report['selected_q2_T2_source_janossy_values_certified'],
           'a_posteriori_abs_error_upper':bound}
        witness={'schema':'FFBBP_D7_SOURCE_SEPARATED_NO_TRUTH_WITNESSES_V1','claim':'SOFT_ONLY',
                 'model':scenario['model'],'profile':scenario['profile'],'epoch':scenario['epochs'][1],
                 'witnesses':report['witnesses']}
        path=dest/f'D7_WITNESS_{label}.json';save(path,witness);replay.append(path.name)
        independent=dest/f'D7_INDEPENDENT_{label}.json'
        subprocess.run([sys.executable,str(ROOT/'scripts/e7_e3g_d7_high_precision_independent.py'),
             '--bundle',str(path),'--out',str(independent)],check=True,capture_output=True,text=True)
        indep=json.loads(independent.read_text());assert indep['all_transition_spatial_janossy_inside_exact_real_intervals']
        replay.append(independent.name)
    protocol={'schema':'FFBBP_E7_E3G_D7_FROZEN_LOCAL_PROTOCOL_V1',
          'parent_D6_sha256':PARENT,'canonical_post2_dev39_sha256':'8893ef0247070eef44c9e8a1a4713c540e821d1ceb43b07623244c52a1d022bf',
          'model_sha256':model_digest,'source_fixture_sha256':hashlib.sha256(BASE.read_bytes()).hexdigest(),
          'claim':'SOFT_ONLY','decision':'ABSTAIN','immutable_ancestor_untouched':True,
          'source_output_binary64_vs_exact_real_at_fixed_emitted_W_only':True,
          'representative_eight_parent_strata_not_full_first_epoch_world_space':True,
          'all_T2_1153156_arcs_certified':False,'continuous_W_posterior_error_certified':False,
          'no_observation_physically_calibrated':True,
          'no_source_evaluation_used_oracle_labels':True,
          'input_names':list(inputs),'summaries':summary}
    path=dest/'D7_FROZEN_PROTOCOL.json';save(path,protocol);replay.append(path.name)
    print(json.dumps({'schema':'FFBBP_E7_E3G_D7_LOCAL_REPLAY_V1',
             'mode':args.stage,'files':{name:hashlib.sha256((dest/name).read_bytes()).hexdigest()
                                          for name in replay}},sort_keys=True,indent=2))

if __name__=='__main__':run()
