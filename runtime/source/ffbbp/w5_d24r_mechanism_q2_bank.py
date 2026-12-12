"""Source-scoped complete finite-q2 model evidences on preregistered D24R mechanism variants.

C00,C13,C14,C15,C16 share a frozen observation, but DIFFERENT B017 normalized
physical transition models. Each model's world support and source emissions are
recomputed from its OWN transition_row; no cross-model identity or reference
count errors are imported. The bank uses illustrative equal priors declared in
this new versioned study, *not* a prospectively powered physical experiment.
One model-ID probability is not the probability of an equivalence class,
shared cause, real actor or valid action. All outputs remain SOFT_ONLY.
"""
from __future__ import annotations
from collections import defaultdict
import math,hashlib,json
from pathlib import Path
from .common import Refusal,digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch,selected_epoch_likelihood
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_d11_mark_catalog import world_emission_signature

CASES=('C00_frozen_control','C13_return_field_gain0','C14_motion_field_gain0',
       'C15_population_coupling0','C16_group_spatial_coupling0')
MODEL_LOCK={
  'C00_frozen_control':'cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6',
  'C13_return_field_gain0':'c178d254e4bb02f9d08ffe2e3e53821561f33206985d0641f47e039b2e2e80f4',
  'C14_motion_field_gain0':'8bbb73bc3d3c4012b2e3fcd9f4ffef219e100ff3b335de51b156ba1a0cae29bf',
  'C15_population_coupling0':'067ab0f432809acb9c4e583a6a5cfb4a52e0df40f1755f8f8c1751116ea9f8eb',
  'C16_group_spatial_coupling0':'b42c32bf63d72dbeb1568b8bef09177352084d9caceef5089f27c729178a986b'}

OBS='23fdc4240640fc8d626ee1533a9d7e0bf42d5c809f5993f80586e00ed66365e6'
PROFILE='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
PREEXEC='5a2058d33630e36eaf334c17d44f4e7b08eff5ac3f0f1fe48c2c316829a53dd8'

def one(case):
    model=GaussianGroupBridgeModel.from_dict(case['model'])
    profile=SelectedGaussianProfile.from_dict(case['profile'])
    epochs=tuple(SelectedGaussianEpoch.from_dict(e) for e in case['epochs'])
    if (model.model_digest,case['model_digest'],digest(profile.to_dict()),case['profile_digest'],digest([e.to_dict() for e in epochs]),case['observation_digest'])!=(MODEL_LOCK[case['id']],MODEL_LOCK[case['id']],PROFILE,PROFILE,OBS,OBS):
        raise Refusal('rival mechanism source/profile/observation identity failure')
    if len(epochs)!=2 or epochs[0].epoch.epoch!=0 or epochs[1].epoch.epoch!=1:
        raise Refusal('invalid two-epoch model comparison')
    cache=[{},{}];max_AB=0.;values=[];n_by_count=[[],[],[]]
    arcs=0;first=transition_row(model,None,2)
    for w0,p0 in first:
        sig0=world_emission_signature(w0,False)
        if sig0 not in cache[0]:
            a=selected_epoch_likelihood(model,w0,epochs[0],profile,'A')
            b=selected_epoch_likelihood(model,w0,epochs[0],profile,'B')
            if a<=0 or not math.isfinite(a) or not math.isclose(a,b,rel_tol=1e-12):raise Refusal('rival A/B likelihood failure at epoch0')
            max_AB=max(max_AB,abs(a-b));cache[0][sig0]=a
        a0=cache[0][sig0];rowparts=[]
        for w1,t in transition_row(model,w0,2):
            arcs+=1
            if arcs>1_300_000:raise Refusal('source q2 mechanism arc budget exhausted')
            sig1=world_emission_signature(w1,False)
            if sig1 not in cache[1]:
                a=selected_epoch_likelihood(model,w1,epochs[1],profile,'A')
                b=selected_epoch_likelihood(model,w1,epochs[1],profile,'B')
                if a<=0 or not math.isfinite(a) or not math.isclose(a,b,rel_tol=1e-12):raise Refusal('rival A/B likelihood failure at epoch1')
                max_AB=max(max_AB,abs(a-b));cache[1][sig1]=a
            v=p0*a0*t*cache[1][sig1]
            if not math.isfinite(v) or v<=0:raise Refusal('rival prior/likelihood support failure')
            rowparts.append(v)
            n_by_count[len(w1[0][2])].append(v)
        values.append(math.fsum(rowparts))
    ev=math.fsum(values)
    if not ev>0:raise Refusal('invalid rival evidence')
    totals=[math.fsum(row) for row in n_by_count]
    if abs(math.fsum(totals)/ev-1)>1e-11:raise Refusal('rival count partition failure')
    return {'case_id':case['id'],'model_sha256':model.model_digest,
      'observation_sha256':OBS,'prior_equally_allocated_new_protocol':0.2,
      'source_model_changed':case['change']=='model',
      'full_initial_worlds':len(first),'full_transition_arcs':arcs,
      'unique_epoch_emissions':[len(x) for x in cache],
      'A_B_source_likelihood_max_absolute_gap':max_AB,
      'finite_q2_emitted_binary64_factor_model_evidence_density':ev,
      'terminal_cardinality_source_float':[float(x/ev) for x in totals],
      'numerical_real_law_and_inverse_Beta_error_certified':False}

def run(root):
    root=Path(root)
    pth=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    data=pth.read_bytes()
    if hashlib.sha256(data).hexdigest()!='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0':
        raise Refusal('changed preregistered original source bytes')
    p=json.loads(data)
    if p.get('pre_execution_digest')!=PREEXEC:raise Refusal('D24R frozen source replaced')
    results=[]
    for name in CASES:
        source=next((c for c in p['cases'] if c['id']==name),None)
        if source is None:raise Refusal('missing prereg mechanism variant')
        results.append(one(source))
    z=sum(x['finite_q2_emitted_binary64_factor_model_evidence_density'] for x in results)
    for row in results:row['illustrative_equal_prior_model_id_posterior']=row['finite_q2_emitted_binary64_factor_model_evidence_density']/z
    return {'schema':'FFBBP_W5_D24R_FIVE_MODEL_FINITE_Q2_COMPLETE_HISTORY_RIVALS_V1',
      'claim':'SOFT_ONLY','decision':'ABSTAIN_SHARED_CAUSE_POWER_AND_OPERATIONAL',
      'preregistration_file_sha256':hashlib.sha256(data).hexdigest(),'original_case_ids':list(CASES),
      'source_selection':'C00/C13/C14/C15/C16 same frozen observations only; changed G transition kernels separately normalized',
      'number_of_models':len(CASES),'new_model_prior':'equal 1/5 per candidate for mathematical comparison only (not prospectively validated)',
      'all_model_initial_and_transition_support_enumerated':True,
      'model_evidences':results,
      'independent_mechanism_generator_or_blinded_evaluation':False,
      'general_calibration_power_false_alarm':False,
      'mechanism_ID_not_causal_class':True,
      'computational_numerical_error_to_exact_source_law_bounded':False}
