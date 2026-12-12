"""D24BT Phase 7: an original-source two-survivor measure-level integral enclosure.

The *complete* discrete two-birth/two-survivor history is summed over its
4096 positive source-compatible structural paths.  We integrate the four
birth and four conditional-survivor Beta coordinates by applying the fact that
both the initial Beta prior and the parent-dependent survivor Beta transition
are normalized probability kernels, while retaining Phase6 nonnegative
Janossy/spatial factor enclosures that hold UNIFORMLY for all W.  Hence this
is a VALID but possibly very LOOSE exact-real enclosure.  It does not make
child W independent of parents: the conditional kernel is retained in the
measure and its normalization is the only fact used for the coarse bound.

Additionally, one explicit joint parent-quarter/child-half subevent is
bounded with original parent-dependent Beta CDF enclosures and narrower W
factor boxes.  That is a POSITIVE contribution to the same original history,
not a completed quadrature or ten-history posterior certificate.

The D24AX/BG/BT previous enclosures remain separate inherited references.
No native libm/math.fsum/SciPy/IEEE proof, no W-continuous global TV result,
no claim promotion. PRIVATE / SOFT_ONLY / NUMERIC_INCONCLUSIVE.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import json

from .d24bt_phase6_structural_catalog import (
    full_structural_paths, jkey, skey, _repr_key, validate_source_profile,
)
from .d24bt_phase5_allw_factors import frozen, allw_epoch, allw_spatial
from .d24bt_phase4_controlled_factors import Refusal, q
from .d24aw_k2_one_survivor import source_masks, source_group_weights
from .d24ar_global_envelope import _source_pop_first_bounds
from .d24av_survivor_parent_quarter import (
    quarter_parent_box,parent_joint_birth_mass,conditional_survivor_child_mass,
)
from .d24au_survivor_beta_cells import cell_box

CASES=("C06_B1_unavailable_unscheduled","C08_B1_shift_minus025")
SC=1<<112
MAX_PATHS=4096
SOURCE_HASHES={
 'ffbbp/d24bt_phase6_structural_catalog.py':'caea5e12fa03a354bc6f9f2bdce60299c3b3cafe3db07547b41d488db23986b4',
 'ffbbp/d24bt_phase5_allw_factors.py':'a7606280bd68290b009a844fd34ce4a55489d46f1d6d49fe1348fa79b886744a',
 'ffbbp/d24aw_k2_one_survivor.py':'7eb7b5e0e2ac6f7cc6c4c3a3235574424bc4b666035590affe939b58114a5833',
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
}
PHASE6_CERTS={
 'C06_B1_unavailable_unscheduled':'bc10e9ec72cffa184004a6cd00d41b2b815a6c4b2711f45f0145c0faf875466c',
 'C08_B1_shift_minus025':'341a094d9a2f925f3ec6bc584ceb8f434ca3fcfd5a6ac8cedf5b0fdf9df522eb',
}
SELECTED_PARENT_CODES=((1,0),(2,1))
SELECTED_CHILD_BITS=(0,1,1,0)
SCHEMA='FFBBP_D24BT_PHASE7_SOURCE_CONDITIONAL_TWO_SURVIVOR_MEASURE_V1'


def canon(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode()


def _floor(x):return x.numerator//x.denominator

def _ceil(x):return -((-x.numerator)//x.denominator)


@dataclass(frozen=True)
class D:
    lo:int
    hi:int
    def __post_init__(self):
        if type(self.lo) is not int or type(self.hi) is not int or not 0<=self.lo<=self.hi:
            raise Refusal('negative or reversed source measure interval')
    @classmethod
    def from_bounds(cls,low,high=None):
        l=F(low);h=l if high is None else F(high)
        if not 0<=l<=h:raise Refusal('invalid nonnegative measure bounds')
        return cls(_floor(l*SC),_ceil(h*SC))
    def __mul__(self,other):
        if type(other) is not D:raise Refusal('mixed measure objects')
        return D(self.lo*other.lo//SC,_ceil(F(self.hi*other.hi,SC)))
    def __add__(self,other):
        if type(other) is not D:raise Refusal('mixed measure objects')
        return D(self.lo+other.lo,self.hi+other.hi)
    def as_json(self):return {'lower_exact':str(F(self.lo,SC)),'upper_exact':str(F(self.hi,SC))}

ONE=D(SC,SC)
ZERO=D(0,0)


def root_check(root:Path,case:str):
    if case not in CASES:raise Refusal('unadmitted source observation case')
    for rel,expected in SOURCE_HASHES.items():
        path=root/rel
        if path.is_symlink() or not path.is_file() or sha256(path.read_bytes()).hexdigest()!=expected:
            raise Refusal('frozen source changed: '+rel)
    certpath=root/'evidence/d24bt_phase6'/f'{case}.D24BT_PHASE6_CERT.json'
    if certpath.is_symlink() or sha256(certpath.read_bytes()).hexdigest()!=PHASE6_CERTS[case]:
        raise Refusal('frozen Phase6 factor catalog changed')
    obj=json.loads(certpath.read_bytes())
    if obj.get('case')!=case or obj.get('claim')!='SOFT_ONLY' or obj.get('t01_positive_discrete_structural_paths')!=6052:
        raise Refusal('Phase6 incomplete or invalid scientific scope')
    if obj.get('factor_Janossy_signatures')!=84 or obj.get('factor_spatial_signatures')!=144:
        raise Refusal('Phase6 finite factor coverage incorrect')
    return obj


def _n2_path(old,new):
    return (old[0][1]==2 and new[0][1]==2 and
            tuple(e[0] for e in old[0][2])==(0,1) and
            tuple(e[0] for e in new[0][2])==(0,1))


def _source_scalar(model,old,new):
    """All original W-independent factors, keeping raw group rows unnormalized."""
    b=model.group.base
    c0=old[0];c1=new[0]
    if not _n2_path(old,new):raise Refusal('not original k2/s2 history')
    if c0[0] not in (0,1) or c1[0] not in (0,1):raise Refusal('field support changed')
    a,beta,c=tuple(q(x) for x in b.group_event_weights)
    g0=(len(c0[3])==1)
    g1=(len(c1[3])==1)
    pgroup0=c if g0 else a+beta
    pgroup1=dict(source_group_weights(b,g0,2))[g1]
    if pgroup0<=0 or pgroup1<=0:raise Refusal('missing group event')
    sites0=tuple(e[1] for e in c0[2]); sites1=tuple(e[1] for e in c1[2])
    ex0=dict(old[1]);ex1=dict(new[1])
    surv=source_masks(b,sites0,g0,2)
    if len(surv)!=1 or surv[0][0]!=(0,1):raise Refusal('survivor identity and mask changed')
    mask=D.from_bounds(*surv[0][1])
    pfield=D.from_bounds(q(b.field_initial[c0[0]])*q(b.field_transition[c0[0]][c1[0]]))
    initial=D.from_bounds(*_source_pop_first_bounds(b)[2])
    ext=F(1)
    for i in (0,1):
        ext*=q(model.extent_initial_by_site[sites0[i]][ex0[i]])
        ext*=q(model.extent_transition_by_site[sites1[i]][ex0[i]][ex1[i]])
    return pfield*initial*D.from_bounds(pgroup0*pgroup1*ext)*mask


def _factor_maps(cert):
    def convert(items):
        out={}
        for row in items:
            k=row['signature']
            if k in out:raise Refusal('duplicate factor signature')
            out[k]=D.from_bounds(*row['factor_interval'])
            if out[k].lo==0:raise Refusal('nonpositive factor lower')
        return out
    j=convert(cert['j_signatures']);s=convert(cert['s_signatures'])
    if len(j)!=84 or len(s)!=144:raise Refusal('lost source factor arguments')
    return j,s


def full_history(root,case):
    root=Path(root)
    cert=root_check(root,case)
    model,profile,epochs=frozen(root,case)
    validate_source_profile(model,profile,epochs)
    beta0=tuple(tuple(q(v) for v in pair) for pair in model.group.beta_initial)
    kap=tuple(q(v) for v in model.group.persistence)
    if beta0!=((F(2),F(2)),(F(5,2),F(2))) or kap!=(F(9),F(8)):
        raise Refusal('original two-axis conditional Beta shapes changed')
    if not all(a>0 and b>0 and k>=0 for (a,b),k in zip(beta0,kap)):
        raise Refusal('Beta conditional kernel not normalized')
    initial,all_paths=full_structural_paths(model)
    paths=[(o,n) for o,n in all_paths if _n2_path(o,n)]
    if len(initial)!=74 or len(all_paths)!=6052 or len(paths)!=MAX_PATHS:
        raise Refusal('wrong original discrete support, explicit resource cap')
    j,s=_factor_maps(cert)
    total=ZERO
    fields={k:ZERO for k in ('0,0','0,1','1,0','1,1')}
    breakdown={key:0 for key in ('00','01','10','11')}
    for old,new in paths:
        key=jkey(0,old);key2=jkey(1,new)
        ksp0=skey(0,None,old);ksp1=skey(1,old,new)
        try:
            factors=(j[_repr_key(key)],s[_repr_key(ksp0)],j[_repr_key(key2)],s[_repr_key(ksp1)])
        except KeyError as exc:raise Refusal('positive history path has missing all-W factor') from exc
        item=_source_scalar(model,old,new)
        for part in factors:item=item*part
        tag=f'{old[0][0]},{new[0][0]}'
        fields[tag]=fields[tag]+item
        breakdown[str(int(len(old[0][3])==1))+str(int(len(new[0][3])==1))]+=1
        total=total+item
    if total.lo<=0 or total.hi<total.lo:raise Refusal('no certified positive history mass')
    if sum((v.lo for v in fields.values()))!=total.lo or sum(v.hi for v in fields.values())!=total.hi:
        raise Refusal('field mass decomposition inconsistent')
    return model,profile,epochs,paths,total,fields,breakdown


def selected_dependent_beta_subevent(model,profile,epochs,paths):
    """One explicit joint 8-coordinate Beta subevent, NOT a full history approximation."""
    # Select a concrete source path with BOTH group alternatives represented
    # and nontrivial motion, to prevent invisible group/space simplification.
    old,new=next(((o,n) for o,n in paths if o[0][0]==0 and n[0][0]==1
                and len(o[0][3])==1 and len(n[0][3])==2
                and tuple(x[1] for x in o[0][2])==(0,1)
                and tuple(x[1] for x in n[0][2])==(1,0)
                and tuple(x[1] for x in o[1])==(0,1)
                and tuple(x[1] for x in n[1])==(1,0)),(None,None))
    if old is None:raise Refusal('selected original source path absent')
    pbox=quarter_parent_box(SELECTED_PARENT_CODES)
    cbox=cell_box(SELECTED_CHILD_BITS)
    if len(pbox)!=2 or len(cbox)!=2:raise Refusal('conditional Beta coordinate arity')
    birth=D.from_bounds(*parent_joint_birth_mass(SELECTED_PARENT_CODES))
    conditioned=D.from_bounds(*conditional_survivor_child_mass(
        SELECTED_PARENT_CODES,SELECTED_CHILD_BITS,(0,1),0))
    if birth.lo<=0 or conditioned.lo<=0 or conditioned.hi>SC:
        raise Refusal('positive parent-dependent Beta subevent not justified')
    term=_source_scalar(model,old,new)*birth*conditioned
    j0=allw_epoch(model,profile,epochs[0],old,pbox)
    s0,_=allw_spatial(model,None,old,pbox)
    j1=allw_epoch(model,profile,epochs[1],new,cbox)
    s1,_=allw_spatial(model,old,new,cbox)
    for factor in (j0,s0,j1,s1):term=term*D.from_bounds(*factor.rational())
    if term.lo<=0:raise Refusal('nonpositive selected subevent')
    return {'old_signature':repr((old[0][0],tuple((i,s) for i,s,_ in old[0][2]),old[0][3],old[1])),
            'new_signature':repr((new[0][0],tuple((i,s) for i,s,_ in new[0][2]),new[0][3],new[1])),
            'parent_birth_W_cell_codes':SELECTED_PARENT_CODES,
            'child_conditional_W_half_bits':SELECTED_CHILD_BITS,
            'parent_cell_prob_interval':birth.as_json(),
            'conditional_child_cell_prob_interval':conditioned.as_json(),
            'joint_positive_subevent_mass':term.as_json(),
            'integrated_over_full_Beta_transition':False,
            'conditional_child_prob_depends_on_parent_box':True,
            'subevent_is_subset_of_original_k2_s2_history':True}


def certify(root,case):
    root=Path(root)
    model,profile,epochs,paths,total,fields,groups=full_history(root,case)
    partial=selected_dependent_beta_subevent(model,profile,epochs,paths)
    if F(partial['joint_positive_subevent_mass']['lower_exact'])>F(total.hi,SC):
        raise Refusal('selected subevent exceeds complete history upper')
    p1=root/'evidence/d24bt_vertex'/f'{case}.D24BT_PHASE1_CERT.json'
    if p1.is_symlink() or not p1.is_file():raise Refusal('missing frozen Phase1 comparison')
    prior=json.loads(p1.read_bytes())
    if prior.get('case')!=case or prior.get('classification')!='PRIVATE' or prior.get('claim')!='SOFT_ONLY':
        raise Refusal('incompatible prior history comparison')
    inherited=(F(prior['intersected_history_lower_exact']),F(prior['intersected_history_upper_exact']))
    lo,hi=F(total.lo,SC),F(total.hi,SC)
    if not (lo<=inherited[1] and hi>=inherited[0]):
        raise Refusal('disjoint inherited source history interval')
    common_l=max(lo,inherited[0]);common_h=min(hi,inherited[1])
    if not 0<common_l<=common_h:raise Refusal('new full-W integration contradicts prior')
    b=model.group.base
    rawsum=sum((q(v) for v in b.group_event_weights),F(0))
    return {'schema':SCHEMA,'date':'2026-10-26','classification':'PRIVATE','claim':'SOFT_ONLY',
        'case':case,'history':'2_births_two_survive_no_late',
        'source_parent_phase6_cert_sha256':PHASE6_CERTS[case],
        'source_original_Beta_initial_exact':[[str(q(v)) for v in pair] for pair in model.group.beta_initial],
        'source_original_Beta_persistence_exact':[str(q(v)) for v in model.group.persistence],
        'measure_statement':'Beta birth prior and parent-conditioned child Beta kernel each integrate to 1; W-uniform bounds are integrated without breaking dependence',
        'Beta_conditional_kernel_positivity_and_normalization_used':True,
        'Beta_CDF_stratification_used_for_full_history':False,
        'original_source_two_epoch_discrete_paths':6052,
        'history_k2_s2_discrete_paths':len(paths),
        'history_group_path_counts':groups,
        'history_raw_group_coefficient_sum_exact':str(rawsum),
        'original_raw_group_row_normalized_in_this_proof':False,
        'all_W_integrated_history_mass':total.as_json(),
        'by_field_pairs':{k:v.as_json() for k,v in fields.items()},
        'prior_D24BT_PHASE1_history_interval':{'lower_exact':str(inherited[0]),'upper_exact':str(inherited[1])},
        'intersection_with_inherited_history':{'lower_exact':str(common_l),'upper_exact':str(common_h)},
        'source_dependent_selected_Beta_sub_event':partial,
        'prior_source_factor_lemmas_inherited_not_reproved':True,
        'full_ten_history_integration_proved':False,
        'full_native_execution_rounding_certified':False,
        'source_native_Beta_quantile_rounding_certified':False,
        'full_posterior_TV_improved':False,
        'original_Wfree_count_TV_ceiling_unchanged':
           '0.14050131440316804' if case.startswith('C06') else '0.2997277341396577',
        'original_full_native_gate':'NUMERIC_INCONCLUSIVE',
        'new_original_B001_B068_full_acceptances':0,
        'no_real_world_identification_causality_operational_or_publication':True}
