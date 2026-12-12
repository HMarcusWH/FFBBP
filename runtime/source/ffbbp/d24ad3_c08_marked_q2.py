"""D24AD-3 original preregistered C08 marked-B finite-q2 reference.

Computes all ten distinct complete physical-history classes using original
B017 G transition prior and the C08 source's marked Poisson-Gaussian Janossy.
The finite q2 world support is structurally inherited unchanged from D11;
ALL observation likelihoods are freshly evaluated for C08, not transferred.

These are exact dyadic products of already-rounded, source-emitted factors.
There is no independently certified C08 Gaussian/exp/factor-generation error,
inverse Beta-quantile accuracy or continuum-vs-ideal-q2 TV bound.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
from collections import defaultdict
import hashlib,json,math,sys
from .common import Refusal,digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch,selected_epoch_likelihood
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_d11_mark_catalog import world_emission_signature,recursive_tuple
from .d24ad2_c06_q2_emitted import binary_float_product_as_fixed_int,MODEL,PROFILE,ORIGINAL,SOURCE_INDEX_INITIAL,SOURCE_INDEX_ARCS

C08='C08_B1_shift_minus025'
OBS='52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161'
NAMES=('0_births_0_late','0_births_1_late','0_births_2_late','1_births_extinct_no_late',
       '1_births_extinct_1_late','1_births_survive_no_late','1_births_survive_1_late',
       '2_births_extinct_no_late','2_births_one_survive_no_late','2_births_two_survive_no_late')

def history(old,new):
    ids0={i for i,site,w in old[0][2]};ids1={i for i,site,w in new[0][2]}
    n=len(ids0);s=len(ids0&ids1);late=len(ids1-ids0)
    classes={ (0,0,0):NAMES[0],(0,0,1):NAMES[1],(0,0,2):NAMES[2],
       (1,0,0):NAMES[3],(1,0,1):NAMES[4],
       (1,1,0):NAMES[5],(1,1,1):NAMES[6],
       (2,0,0):NAMES[7],(2,1,0):NAMES[8],(2,2,0):NAMES[9]}
    value=classes.get((n,s,late))
    if value is None:raise Refusal('C08 impossible physical-history partition')
    return value

def run(root):
    root=Path(root)
    raw=(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0':
        raise Refusal('C08 original preregistration bytes changed')
    p=json.loads(raw)
    if p.get('pre_execution_digest')!='5a2058d33630e36eaf334c17d44f4e7b08eff5ac3f0f1fe48c2c316829a53dd8':
        raise Refusal('changed prereg')
    case=next((c for c in p['cases'] if c['id']==C08),None)
    if not case or case['change']!='mark' or case['change_value']!=[1,'B',-0.25]:
        raise Refusal('changed marked case')
    m=GaussianGroupBridgeModel.from_dict(case['model']); prof=SelectedGaussianProfile.from_dict(case['profile'])
    ep=tuple(SelectedGaussianEpoch.from_dict(z) for z in case['epochs'])
    if (case['model_digest'],m.model_digest,case['profile_digest'],digest(prof.to_dict()),case['observation_digest'],digest([x.to_dict() for x in ep]))!=(MODEL,MODEL,PROFILE,PROFILE,OBS,OBS):
        raise Refusal('wrong exact C08 model/profile/observations')
    if len(ep)!=2 or [ep[1].status(k) for k in ('A','B')]!=['ACTIVE','ACTIVE'] or len(ep[1].epoch.opportunities[1].marks)!=1:
        raise Refusal('C08 second-epoch B must return precisely one physical Gaussian mark')
    idx_path=root/'evidence/e7_e3g_d11_research/D11_ALL_EMISSIONS_INDEX.json'
    ix=json.loads(idx_path.read_text());source_hash=ix.pop('index_content_sha256',None)
    source_txt=json.dumps(ix,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()
    if hashlib.sha256(source_txt).hexdigest()!=source_hash or ix['model_sha256']!=MODEL or ix['profile_sha256']!=PROFILE or ix['observations_sha256']!=ORIGINAL:
        raise Refusal('source structural emission index identity not valid')
    # The index maps an unchanged world-support law, not a reusable C08 likelihood.
    emis=[];parity_max=0.
    for t,refs in enumerate(ix['entries']):
        tab={}
        for rec in refs:
            for raw in rec['source_order_representative_worlds']:
                w=recursive_tuple(raw);key=world_emission_signature(w,False)
                a=selected_epoch_likelihood(m,w,ep[t],prof,'A')
                b=selected_epoch_likelihood(m,w,ep[t],prof,'B')
                if not math.isfinite(a) or a<=0 or not math.isfinite(b) or b<=0:
                    raise Refusal('C08 missing or nonpositive source observation support')
                if abs(a-b)>1e-12*max(a,b):raise Refusal('C08 A/B independent algorithm mismatch')
                parity_max=max(parity_max,abs(a-b))
                if key in tab and tab[key]!=a:raise Refusal('C08 repeated emission signature inconsistent')
                tab[key]=a
        if len(tab)!=ix['source_order_counts'][t]:raise Refusal('C08 source emission support not exhaustive')
        emis.append(tab)
    first=transition_row(m,None,2)
    if len(first)!=SOURCE_INDEX_INITIAL:raise Refusal('C08 initial world support not original')
    integer_by_history={k:0 for k in NAMES}
    integer_by_count=[0,0,0]
    arc_count=0
    for w0,p0 in first:
        e0=emis[0][world_emission_signature(w0,False)]
        for w1,tr in transition_row(m,w0,2):
            arc_count+=1
            if arc_count>SOURCE_INDEX_ARCS:raise Refusal('C08 arc overrun')
            e1=emis[1][world_emission_signature(w1,False)]
            weight=binary_float_product_as_fixed_int((p0,e0,tr,e1))
            if weight<=0:raise Refusal('C08 all emitting paths required positive')
            integer_by_history[history(w0,w1)]+=weight
            integer_by_count[len(w1[0][2])]+=weight
    if arc_count!=SOURCE_INDEX_ARCS or min(integer_by_history.values())<=0:
        raise Refusal('C08 failed ten positive physical history support')
    total=sum(integer_by_count)
    if total<=0 or sum(integer_by_history.values())!=total:raise Refusal('C08 complete history partition does not recompose')
    exact=[Q(v,total) for v in integer_by_count]
    report={'schema':'FFBBP_D24AD3_C08_MARKED_Q2_ALL_TEN_SOURCE_EMITTED_FACTORS_V1',
      'claim':'SOFT_ONLY','decision':'NUMERIC_INCONCLUSIVE_CONTINUOUS_VS_IDEAL_Q2_AND_ABSTAIN_CAUSAL',
      'physical_epochs':2,'physical_transitions':1,
      'source_case_id':C08,'model_sha256':MODEL,'profile_sha256':PROFILE,'observation_sha256':OBS,
      'unchanged_source_d11_world_index_sha256':hashlib.sha256(idx_path.read_bytes()).hexdigest(),
      'emission_signatures':[len(x) for x in emis],'complete_legal_arcs':arc_count,
      'max_A_B_source_conditional_likelihood_disagreement':parity_max,
      'observation_family':'ONE_MARK_B_TIMED_EPOCH1_SHARED_NUISANCE_POISSON_GAUSSIAN_JANOSSY',
      'history_positive_count':len(NAMES),'history_probability_emitted_dyadic':{k:str(Q(integer_by_history[k],total)) for k in NAMES},
      'terminal_count_source_emitted_factor_exact':{str(i):str(v) for i,v in enumerate(exact)},
      'terminal_count_source_emitted_factor_display':{str(i):float(v) for i,v in enumerate(exact)},
      'source_first_epoch_reporting_and_second_epoch_mark_likelihood_RECALCULATED':True,
      'numerical_factor_emitted_double_roundoff_enclosed':False,
      'quantile_continuum_error_certified':False,'source_model_mechanism_identified':False,
      'C05_C06_C07_numeric_budget_transferred':False,'original_historical_release_unchanged':True}
    return report
