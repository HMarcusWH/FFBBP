"""D24BT Phase6: independent combinatorial enumeration + formula reviewer.

Independent finite support uses Bernoulli survivor subsets and truncated birth
counts, canonical group partitions, and positive site/extent/field supports
WITHOUT importing the producer's enumerator or its factor assembly.
The exact-real controlled factor algebra reuses the separately structured Phase5
review's Phase4 interval primitives; this is not native IEEE/SciPy proof.
"""
from __future__ import annotations
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import json
from ffbbp.d24bt_phase4_controlled_factors import fixed_model,q,S
from tools.verify_d24bt_phase5_independent import _ref_epoch,_ref_spatial

SCHEMA='FFBBP_D24BT_PHASE6_EXHAUSTIVE_DISCRETE_FACTOR_SUPPORT_V1'
NATIVE_GATE='NUMERIC_INCONCLUSIVE'
TV={'C06_B1_unavailable_unscheduled':'0.14050131440316804','C08_B1_shift_minus025':'0.2997277341396577'}
PROTO_SHA='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
PHASE5_SOURCE_SHA='a7606280bd68290b009a844fd34ce4a55489d46f1d6d49fe1348fa79b886744a'

class Refusal(ValueError):pass

def _mk(field,next_id,ids,site,extent,joined):
    groups=(tuple(ids),) if len(ids)==2 and joined else tuple((i,) for i in ids)
    return ((field,next_id,tuple((i,s,(.5,.5)) for i,s in zip(ids,site)),groups),tuple(zip(ids,extent)))

def _independent_next(model,prev):
    b=model.group.base
    previous_ids=() if prev is None else tuple(e[0] for e in prev[0][2])
    next_id=0 if prev is None else prev[0][1]
    for survival_count in range(len(previous_ids)+1):
        for survivors in combinations(previous_ids,survival_count):
            # Frozen source has strictly positive p(survive) and p(die).
            if prev is not None:
                for ident,site,_ in prev[0][2]:
                    v=q(b.survival_by_site[site]);assert F(0)<v<F(1)
            for births in range(1+min(2,2-len(survivors),2-next_id)):
                ids=tuple(sorted(tuple(survivors)+tuple(range(next_id,next_id+births))))
                groups=((False,True) if len(ids)==2 else (False,))
                for joined,field,sites,extents in product(groups,range(2),
                      product(range(2),repeat=len(ids)),product(range(2),repeat=len(ids))):
                    yield _mk(field,next_id+births,ids,sites,extents,joined)

def independent_paths(model):
    first=set(_independent_next(model,None))
    both={(old,new) for old in first for new in _independent_next(model,old)}
    if len(first)!=74 or len(both)!=6052:raise Refusal('independent finite support unexpectedly changed')
    return first,both

def _jkey(t,world):
    c,x=world;ext=dict(x)
    return (t,c[0],tuple((s,ext[i]) for i,s,_ in c[2]))

def _skey(t,old,world):
    core=world[0];ents=core[2]
    if not ents:return None
    prior={} if old is None else {i:s for i,s,_ in old[0][2]}
    ids=tuple(e[0] for e in ents)
    return (t,core[0],tuple(e[1] for e in ents),len(ents)==2 and core[3]==(ids,),
           tuple(prior.get(i,-1) for i in ids))

def _keystr(k):return json.dumps(k,separators=(',',':'),allow_nan=False)

def inspect(root,case,cert):
    root=Path(root)
    if case not in TV:raise Refusal('not original source case')
    source=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if not source.is_file() or source.is_symlink() or sha256(source.read_bytes()).hexdigest()!=PROTO_SHA:
        raise Refusal('original preregistered source contract changed')
    for rel,expected in [('ffbbp/d24bt_phase5_allw_factors.py',PHASE5_SOURCE_SHA),
          ('tools/verify_d24bt_phase5_independent.py','3188f58739539bdd8cd5d3eb323359a177f0e046dea3da33463cf71a906db034')]:
        f=root/rel
        if f.is_symlink() or not f.is_file() or sha256(f.read_bytes()).hexdigest()!=expected:
            raise Refusal('phase5 source ancestry no longer pinned: '+rel)
    model,profile,epochs=fixed_model(root,case)
    if cert.get('schema')!=SCHEMA or cert.get('case')!=case or cert.get('claim')!='SOFT_ONLY' or cert.get('classification')!='PRIVATE':
        raise Refusal('unsupported metadata or case')
    for key,expected in {
       'original_full_native_history_gate':'NUMERIC_INCONCLUSIVE',
       'original_Wfree_count_TV_unchanged':TV[case],
       'continuous_W_exact_real_factor_boxes_only':True,
       'uniform_native_libm_scipy_or_fsum_rounding_certified':False,
       'original_all_ten_complete_history_mass_integrated':False,
       'source_compatible_positive_native_evidence_normalizer_proved':False,
       'new_original_B001_B068_full_acceptances':0,
       't0_positive_structural_states':74,
       't01_positive_discrete_structural_paths':6052,
       'factor_argument_catalog_complete_under_frozen_discrete_support':True,
       'factor_Janossy_signatures':84,
       'factor_spatial_signatures':144,
       'factor_count_total':228,
       'source_conditional_no_new_claim_of_full_posterior':True,
       'W_domain':'[0,1]^(2N) entire closed box, N=0/1/2',
       'global_factor_subdivided_all_signatures':False,
       'one_selected_N2_dyadic_subdivision_level':1,
       'one_selected_N2_dyadic_subboxes':16,
    }.items():
        if cert.get(key)!=expected:raise Refusal('unjustified numerical/scientific claim: '+key)
    initial,paths=independent_paths(model)
    js={};ss={}
    for old in initial:
        js.setdefault(_jkey(0,old),old)
        k=_skey(0,None,old)
        if k is not None:ss.setdefault(k,(None,old))
    for old,world in paths:
        js.setdefault(_jkey(1,world),world)
        k=_skey(1,old,world)
        if k is not None:ss.setdefault(k,(old,world))
    assert len(js)==84 and len(ss)==144
    by={"epoch0":{"Janossy":42,"spatial":20},"epoch1":{"Janossy":42,"spatial":124}}
    if cert.get('factor_signatures_by_epoch')!=by:raise Refusal('incorrect physical epoch factors')
    jr=cert.get('j_signatures');sr=cert.get('s_signatures')
    if not isinstance(jr,list) or not isinstance(sr,list) or len(jr)!=84 or len(sr)!=144:
        raise Refusal('wrong row counts')
    if [_keystr(k) for k in sorted(js)]!=[r.get('signature') for r in jr]:
        raise Refusal('missing, duplicated or changed Janossy signature')
    if [_keystr(k) for k in sorted(ss)]!=[r.get('signature') for r in sr]:
        raise Refusal('missing, duplicated or changed spatial signature')
    epsilon=F(1,2**145)
    max_gap=F(0)
    for key,row in zip(sorted(js),jr):
        original=_ref_epoch(model,profile,epochs[key[0]],js[key])
        try:lo,hi=map(F,row['factor_interval'])
        except Exception as e:raise Refusal('invalid Janossy rational interval') from e
        reflo,refhi=F(original.l,S),F(original.h,S)
        if not 0<lo<hi or lo>reflo+epsilon or hi<refhi-epsilon or max(abs(lo-reflo),abs(hi-refhi))>epsilon:
            raise Refusal('independent co-timed Janossy expression not enclosed')
        max_gap=max(max_gap,abs(lo-reflo),abs(hi-refhi))
    for key,row in zip(sorted(ss),sr):
        prior,world=ss[key]
        original=_ref_spatial(model,prior,world)
        try:lo,hi=map(F,row['factor_interval'])
        except Exception as e:raise Refusal('invalid spatial rational interval') from e
        # Independently apply the exact Gibbs normalization inequality:
        # each positive potential is <= the sum of all joint potentials.
        reflo,refhi=F(original.l,S),min(F(original.h,S),F(1))
        if not 0<lo<=hi<=1 or lo>reflo+epsilon or hi<refhi-epsilon or max(abs(lo-reflo),abs(hi-refhi))>epsilon:
            raise Refusal('independent normalized spatial expression not enclosed')
        if row.get('all_joint_site_probabilities_sum_encloses_one') is not True:
            raise Refusal('missing spatial normalization witness')
        max_gap=max(max_gap,abs(lo-reflo),abs(hi-refhi))
    detail=cert.get('one_selected_N2_dyadic_subbox_evidence')
    if not isinstance(detail,list) or len(detail)!=16:raise Refusal('missing source-capped four-coordinate W boxes')
    first=next(k for k in sorted(js) if k[0]==1 and len(k[2])==2)
    global_interval=_ref_epoch(model,profile,epochs[1],js[first]);glo,ghi=F(global_interval.l,S),F(global_interval.h,S)
    expected_boxes=[]
    base=((F(0),F(1,2)),(F(1,2),F(1)))
    one=[(base[i],base[j]) for i in (0,1) for j in (0,1)]
    for v in product(one,repeat=2):
        expected_boxes.append([[[str(x),str(y)] for x,y in box] for box in v])
    if [r.get('boxes') for r in detail]!=expected_boxes:raise Refusal('W subbox partition incomplete or duplicated')
    for row in detail:
        lo,hi=map(F,row['factor_interval'])
        if not glo-epsilon<=lo<=hi<=ghi+epsilon:raise Refusal('subbox escaped global W enclosure')
    return {'schema':'FFBBP_D24BT_PHASE6_INDEPENDENT_COMBINATORIAL_FORMULA_REVIEW_V1',
      'claim':'SOFT_ONLY','classification':'PRIVATE','case':case,'status':'PASS_SCOPED_ONLY',
      'independently_enumerated_positive_t0_structures':len(initial),
      'independently_enumerated_positive_t01_paths':len(paths),
      'independently_verified_Janossy_signatures':len(js),
      'independently_verified_spatial_signatures':len(ss),
      'independent_maximum_endpoint_gap_exact':str(max_gap),
      '16_piece_four_coordinate_W_subdivision_verified':True,
      'mathematical_scope':'EXACT_REAL_ALL_W_DISCRETE_SUPPORT_FACTORS_NOT_NATIVE_EXECUTION',
      'native_full_history_gate':'NUMERIC_INCONCLUSIVE',
      'original_Wfree_terminal_count_TV_upper_unchanged':TV[case],
      'no_original_B001_B068_full_acceptances':True}
