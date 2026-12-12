"""D24BT Phase6: EXHAUSTIVE two-epoch structural support projection.

Enumerates the positive source support of the frozen C06/C08 two-epoch finite
structural law, factors out continuous-W coordinates, and rigorously brackets
controlled exact-real Janossy/spatial factors UNIFORMLY over W in [0,1]^(2N)
for each reachable projection. This DOES NOT integrate conditional Beta,
certify source native libm/Scipy or close ten-history posterior numeric error.

All positive-source factors are checked on finite W-independent supports,
including the current field, survivor IDs, raw group event partition, spatial
sites, extent transitions and availability. W values inside discrete witness
worlds are harmless placeholders used ONLY to enumerate support; factor
intervals never use them (they use the entire W box).
PRIVATE / SOFT_ONLY / NUMERIC_INCONCLUSIVE.
"""
from __future__ import annotations
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
from .d24bt_phase5_allw_factors import frozen,allw_spatial,allw_epoch,CASES,S,Refusal
from .d24bt_phase4_controlled_factors import q,I

SCHEMA='FFBBP_D24BT_PHASE6_EXHAUSTIVE_DISCRETE_FACTOR_SUPPORT_V1'
TV={'C06_B1_unavailable_unscheduled':'0.14050131440316804','C08_B1_shift_minus025':'0.2997277341396577'}
WPROBE=(0.5,0.5)
# Strict finite bounds apply BEFORE any expensive interval factor evaluation.
MAX_INITIAL=128
MAX_TWO_EPOCH_PATHS=30000
MAX_JANOSSY_SIGNATURES=128
MAX_SPATIAL_SIGNATURES=256
MAX_FACTOR_COMPUTATIONS=400
MAX_SUBBOXES=16


def canonical(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode()


def _world(field,next_id,ids,sites,extents,joined):
    if ids not in ((),(0,),(1,),(0,1)):
        raise Refusal('invalid frozen birth-order identity pattern')
    if len(ids)!=len(sites) or len(ids)!=len(extents):
        raise Refusal('invalid structural row dimensions')
    if len(ids)<=1:
        groups=tuple((i,) for i in ids)
    elif joined:
        groups=(tuple(ids),)
    else:
        groups=tuple((i,) for i in ids)
    core=(field,next_id,tuple((i,s,WPROBE) for i,s in zip(ids,sites)),groups)
    return (core,tuple(zip(ids,extents)))


def validate_source_profile(model,profile,epochs):
    b=model.group.base
    if (b.max_live,b.max_ever_born,b.max_births_per_epoch,b.site_count,len(b.field_values),
         len(epochs),model.observation.E,model.observation.M)!=(2,2,2,2,2,2,2,1):
        raise Refusal('unexpected original source shape')
    if not all(q(x)>0 for x in b.field_initial):raise Refusal('nonpositive initial field support')
    if not all(q(x)>0 for row in b.field_transition for x in row):raise Refusal('nonpositive transition field support')
    if not all(0<q(x)<1 for x in b.survival_by_site):raise Refusal('nonpositive survivor alternatives')
    if not q(b.birth_rate)>0:raise Refusal('zero birth rate')
    if not all(q(x)>0 for x in b.birth_site):raise Refusal('zero original birth site probability')
    if not all(q(x)>0 for row in b.motion_transition for x in row):raise Refusal('zero original motion probability')
    if not all(q(x)>0 for row in model.extent_initial_by_site for x in row):raise Refusal('zero initial extent support')
    if not all(q(x)>0 for site in model.extent_transition_by_site for row in site for x in row):
        raise Refusal('zero extent transition support')
    if not all(q(x)>0 for x in b.group_event_weights):raise Refusal('zero group event weight')
    if tuple(op.sensor_id for op in epochs[0].epoch.opportunities)!=('A','B') or tuple(op.sensor_id for op in epochs[1].epoch.opportunities)!=('A','B'):
        raise Refusal('original two sensor source not present')


def positive_events(base,old):
    """Native source SUPPORT only; does not use native probability values as mathematical error bounds."""
    # Native finite base has categorical influence indices. The continuous
    # bridge stores W pairs. For W-INDEPENDENT population/group support only,
    # use a valid categorical-index zero shadow with identical IDs/sites/parts.
    oldcore=None if old is None else (old[0][0],old[0][1],
       tuple((i,s,0) for i,s,_ in old[0][2]),old[0][3])
    next_id=0 if old is None else oldcore[1]
    for survived,k,weight in base.population_kernel(oldcore):
        if not weight>0:continue
        if len(survived)+k>2 or next_id+k>2:raise Refusal('source exceed cap')
        ids=tuple(sorted(tuple(survived)+tuple(range(next_id,next_id+k))))
        if ids not in ((),(0,),(1,),(0,1)):
            raise Refusal('unexpected noncanonical birth ID')
        for label,partition,grpweight in base.group_kernel(oldcore,ids):
            if not grpweight>0:continue
            joined=(len(ids)==2 and partition==(tuple(ids),))
            expected= ((tuple(ids),) if joined else tuple((i,) for i in ids))
            if partition!=expected:raise Refusal('source partition not supported by model')
            yield next_id+k,ids,joined


def next_structures(model,old):
    """Exactly every positive discrete successor conditional on old skeleton."""
    b=model.group.base
    if old is not None:model.validate_world(old)
    fieldweights=b.field_initial if old is None else b.field_transition[old[0][0]]
    oldsites={} if old is None else {i:s for i,s,_ in old[0][2]}
    oldextents={} if old is None else dict(old[1])
    for field,fw in enumerate(fieldweights):
        if not fw>0:continue
        for next_id,ids,joined in positive_events(b,old):
            for sites in product(range(2),repeat=len(ids)):
                for i,site in zip(ids,sites):
                    row=b.motion_transition[oldsites[i]] if i in oldsites else b.birth_site
                    if not row[site]>0:raise Refusal('source spatial support changed')
                for extents in product(range(2),repeat=len(ids)):
                    for i,site,ex in zip(ids,sites,extents):
                        erow=(model.extent_transition_by_site[site][oldextents[i]] if i in oldextents
                              else model.extent_initial_by_site[site])
                        if not erow[ex]>0:raise Refusal('source extent support changed')
                    world=_world(field,next_id,ids,sites,extents,joined)
                    model.validate_world(world)
                    yield world


def full_structural_paths(model):
    """Materialize bounded two-epoch discrete support, preserving all old/new pairs."""
    initial=tuple(next_structures(model,None))
    if len(initial)!=len(set(initial)) or len(initial)>MAX_INITIAL:
        raise Refusal('unexpected t0 discrete support count/cap')
    paths=[]
    for old in initial:
        for new in next_structures(model,old):
            paths.append((old,new))
            if len(paths)>MAX_TWO_EPOCH_PATHS:
                raise Refusal('two-epoch enumeration exceeds explicit resource cap')
    if len(paths)!=len(set(paths)):
        raise Refusal('duplicate source physical-history support')
    return initial,tuple(paths)


def jkey(t,world):
    core,ex=world
    extent=dict(ex)
    return (t,core[0],tuple((site,extent[ident]) for ident,site,_ in core[2]))


def skey(t,old,world):
    core=world[0];ents=core[2]
    if not ents:return None
    prev={} if old is None else {i:s for i,s,_ in old[0][2]}
    ids=tuple(i for i,_,_ in ents)
    grouped=len(ents)==2 and core[3]==(ids,)
    return (t,core[0],tuple(s for _,s,_ in ents),grouped,
            tuple(prev.get(i,-1) for i in ids))


def projected_catalog(initial,paths):
    """Deduplicate ONLY nuisance-free factor arguments, not path mass."""
    j0={};j1={};s0={};s1={}
    for world in initial:
        j0.setdefault(jkey(0,world),world)
        k=skey(0,None,world)
        if k is not None:s0.setdefault(k,(None,world))
    for old,world in paths:
        j1.setdefault(jkey(1,world),world)
        k=skey(1,old,world)
        if k is not None:s1.setdefault(k,(old,world))
    j={**j0,**j1};s={**s0,**s1}
    if not(len(j)<=MAX_JANOSSY_SIGNATURES and len(s)<=MAX_SPATIAL_SIGNATURES and len(j)+len(s)<=MAX_FACTOR_COMPUTATIONS):
        raise Refusal('factor signature workload above declared cap')
    if len(j)!=len(j0)+len(j1) or len(s)!=len(s0)+len(s1):
        raise Refusal('signature epoch collision')
    return j,s,{'epoch0':{'Janossy':len(j0),'spatial':len(s0)},
                 'epoch1':{'Janossy':len(j1),'spatial':len(s1)}}


def _repr_key(k):
    return json.dumps(k,separators=(',',':'),allow_nan=False)


def _bounds(v):
    return [str(F(v.l,S)),str(F(v.h,S))]


def partition_one_W_box(level):
    """Exact disjoint dyadic partition of closed two-coordinate unit square.

    Adjacent boxes overlap only at measure-zero boundaries. Finite box
    enclosures remain valid on those shared boundary points.
    """
    if type(level) is not int or not 0<=level<=2:raise Refusal('inadmissible box split depth')
    k=2**level
    if k*k>MAX_SUBBOXES:raise Refusal('too many W rectangles')
    return tuple(((F(i,k),F(i+1,k)),(F(j,k),F(j+1,k))) for i in range(k) for j in range(k))


def produce(root,case,*,subdivision_level=0):
    root=Path(root)
    model,pr,epochs=frozen(root,case)
    validate_source_profile(model,pr,epochs)
    initial,paths=full_structural_paths(model)
    j,s,byepoch=projected_catalog(initial,paths)
    jrows=[];srows=[]
    worst_j=F(0);worst_s=F(0)
    for key,world in sorted(j.items()):
        val=allw_epoch(model,pr,epochs[key[0]],world)
        worst_j=max(worst_j,val.width())
        jrows.append({'signature':_repr_key(key),'factor_interval':_bounds(val)})
    for key,(old,world) in sorted(s.items()):
        val,rows=allw_spatial(model,old,world)
        if not sum(v.l for v in rows.values())<=S<=sum(v.h for v in rows.values()):
            raise Refusal('normalized spatial row does not contain probability mass one')
        # Every selected spatial component is one term of its OWN positive
        # joint softmax denominator. Thus probability <= 1 for all W, even
        # when naive interval division temporarily yields an upper > 1.
        # Exact intersection with [0,1] is sound and strictly source-law-preserving.
        if val.l>S:raise Refusal('spatial probability enclosure lower > 1')
        if val.h>S:val=I(val.l,S)
        worst_s=max(worst_s,val.width())
        srows.append({'signature':_repr_key(key),'factor_interval':_bounds(val),
                      'all_joint_site_probabilities_sum_encloses_one':True})
    # One *representative* two-entity source witness, subdivided over all four
    # W coordinates, as a workload-bounded check of the recursive box method.
    # Not an integrated history or an exhaustive subdivided global catalog.
    k0=next((key for key in sorted(j) if len(key[2])==2 and key[0]==1),None)
    detailed=[]
    if k0 is not None and subdivision_level:
        boxes=partition_one_W_box(subdivision_level)
        if len(boxes)**2>MAX_SUBBOXES:raise Refusal('full four-coordinate subdivision above work cap')
        whole=allw_epoch(model,pr,epochs[1],j[k0])
        for b1,b2 in product(boxes,repeat=2):
            child=allw_epoch(model,pr,epochs[1],j[k0],(b1,b2))
            if not whole.l<=child.l<=child.h<=whole.h:
                raise Refusal('child W box escaped its verified parent')
            detailed.append({'boxes':[[[str(a),str(b)] for a,b in box] for box in (b1,b2)],
                             'factor_interval':_bounds(child)})
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY','case':case,
      'original_full_native_history_gate':'NUMERIC_INCONCLUSIVE',
      'original_Wfree_count_TV_unchanged':TV[case],
      'continuous_W_exact_real_factor_boxes_only':True,
      'uniform_native_libm_scipy_or_fsum_rounding_certified':False,
      'original_all_ten_complete_history_mass_integrated':False,
      'source_compatible_positive_native_evidence_normalizer_proved':False,
      'new_original_B001_B068_full_acceptances':0,
      't0_positive_structural_states':len(initial),
      't01_positive_discrete_structural_paths':len(paths),
      'factor_argument_catalog_complete_under_frozen_discrete_support':True,
      'source_conditional_no_new_claim_of_full_posterior':True,
      'factor_signatures_by_epoch':byepoch,
      'factor_Janossy_signatures':len(jrows),'factor_spatial_signatures':len(srows),
      'factor_count_total':len(jrows)+len(srows),
      'largest_all_W_Janossy_interval_width_exact':str(worst_j),
      'largest_all_W_spatial_interval_width_exact':str(worst_s),
      't0_structures_by_living_count':{str(n):sum(len(x[0][2])==n for x in initial) for n in range(3)},
      't01_paths_by_final_living_count':{str(n):sum(len(x[1][0][2])==n for x in paths) for n in range(3)},
      'W_domain':'[0,1]^(2N) entire closed box, N=0/1/2',
      'global_factor_subdivided_all_signatures':False,
      'one_selected_N2_dyadic_subdivision_level':subdivision_level,
      'one_selected_N2_dyadic_subboxes':len(detailed),
      'one_selected_N2_dyadic_subbox_evidence':detailed,
      'j_signatures':jrows,'s_signatures':srows}
