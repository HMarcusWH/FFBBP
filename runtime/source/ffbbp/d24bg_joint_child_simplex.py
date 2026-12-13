"""D24BG: conditional child Beta SIMPLEX contraction for frozen B017 k2/s2 history.

PRIVATE / SOFT_ONLY.  This is a conditional enclosure, given the earlier,
source-anchored Beta CDF and physical source-factor intervals. No full
Python exact-real DAG or real-world qualification is claimed.

The crucial structural identity is that the four independently transitioned
survivor influence coordinates each have P(low)+P(high)=1. The 16 cells are
*not* 16 independent interval weights. Conditional on the parent W0 vector,
these four probabilities factor as a product of Bernoulli laws. Consequently
any nonnegative second-epoch interval response is a multi-affine function of
four p_low parameters; its extrema over interval rectangles occur at vertices.

We enclose the extrema using backwards Bellman elimination. Its relaxation
may allow a coordinate probability to vary between earlier branches, so the
producer enclosure need not equal the exact shared-parameter extremum.
Normalization is retained at EVERY branch and the source group alternatives
are mixed before extremization. All input intervals and aggregate outputs are
outward rounded to a fixed 2**128 dyadic lattice.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
from ffbbp.d24ax_two_survivor_tensor import setup,second_tensor
from ffbbp.d24aw_k2_one_survivor import (
    Refusal, f, source_masks,source_group_weights,
    quarter_parent_cells,quarter_parent_box,parent_joint_birth_mass,
    extent_weight,cell_epoch_emission,
)
from ffbbp.d24at_birth_cell_envelopes import cell_sites
from ffbbp.d24av_survivor_parent_quarter import survivor_axis0_parent_quarter_cell
from ffbbp.d24au_survivor_beta_cells import conditional_survivor_cell_mass
from ffbbp.d24aw_k2_one_survivor import CASES,PROTOCOL_SHA,CASE_SHAS

SC=1<<128
HISTORY='2_births_two_survive_no_late'
PARENT_CERTS={
'C06_B1_unavailable_unscheduled':'29f6cc0df55001dbc0d51d57d097ea3201c6e35587aa87316412d75740b2ee4e',
'C08_B1_shift_minus025':'c79dd50cd420e72b1239e2b8f902979758512b3538042b9bbebd731b376f792b',
}

@dataclass(frozen=True)
class I:
    l:int
    h:int
    def __post_init__(self):
        if not isinstance(self.l,int) or not isinstance(self.h,int) or not 0<=self.l<=self.h:
            raise Refusal('invalid nonnegative dyadic interval')
    @staticmethod
    def enc(l,h=None):
        l=Q(l);h=l if h is None else Q(h)
        if not 0<=l<=h:raise Refusal('invalid interval input')
        a=l.numerator*SC//l.denominator
        b=-(-(h.numerator*SC)//h.denominator)
        return I(a,b)
    def __add__(self,b):return I(self.l+b.l,self.h+b.h)
    def __mul__(self,b):
        return I(self.l*b.l//SC,-(-(self.h*b.h)//SC))
    def rational(self):return Q(self.l,SC),Q(self.h,SC)

ZERO=I(0,0)

def p0_ranges(codes):
    """Return 4 valid probability intervals: P(child-half=0|W0 coordinate).

    Couple the derived p1 to 1-p0, removing independent half-mass slack.
    """
    if (type(codes) not in (tuple,list) or len(codes)!=2 or
        any(type(code) not in (tuple,list) or len(code)!=2 or
            any(type(v) is not int or v<0 for v in code) for code in codes)):
        raise Refusal('source two-parent code arity')
    out=[]
    for p0,p1 in codes:
        for fn,ix in ((survivor_axis0_parent_quarter_cell,p0),(lambda p,b:conditional_survivor_cell_mass(1,p,b),p1)):
            xlo,xhi=fn(ix,0);ylo,yhi=fn(ix,1)
            a=max(Q(xlo),1-Q(yhi));b=min(Q(xhi),1-Q(ylo))
            if not 0<=a<=b<=1:raise Refusal('child-cell complements inconsistent')
            out.append((a.numerator*SC//a.denominator, -(-(b.numerator*SC)//b.denominator)))
    if len(out)!=4 or any(not 0<=a<=b<=SC for a,b in out):raise Refusal('child probability domain')
    return tuple(out)


def bellman_extrema(table:tuple[I,...],ranges):
    """Sound outward conditional-Bernoulli enclosure.

    The recursion can relax sharing of an axis parameter across earlier
    branches, so this is an enclosure, not a claim of the tight vertex LP.
    """
    if len(table)!=16 or len(ranges)!=4:raise Refusal('wrong child tensor dimensions')
    lo=[z.l for z in table];hi=[z.h for z in table]
    for axis in (3,2,1,0):
        pl,pu=ranges[axis]
        if not 0<=pl<=pu<=SC:raise Refusal('invalid Bernoulli interval')
        aa=[];bb=[]
        for k in range(len(lo)//2):
            a,b=lo[2*k],lo[2*k+1]
            p=(pl if a>=b else pu)  # minimum
            aa.append((p*a+(SC-p)*b)//SC)
            a,b=hi[2*k],hi[2*k+1]
            p=(pu if a>=b else pl)  # maximum
            bb.append(-(-((p*a+(SC-p)*b))//SC))
        lo,hi=aa,bb
    if len(lo)!=1 or len(hi)!=1 or lo[0]>hi[0]:raise Refusal('Bellman terminal interval')
    return I(lo[0],hi[0])


def run_source(protocol,case,*,with_details=False):
    """Compute source-conditional positive k2/s2 history interval (both cases)."""
    protocol=Path(protocol)
    if protocol.is_symlink() or sha256(protocol.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('frozen protocol mismatch')
    if case not in CASES:raise Refusal('unadmitted source case')
    model,profile,ep,base=setup(protocol,case)
    init0=_source_pop_first_bounds(base)[2]
    groups=((False,f(base.group_event_weights[0])+f(base.group_event_weights[1])),(True,f(base.group_event_weights[2])))
    if sum((w for _,w in groups),Q(0))!=sum(map(f,base.group_event_weights),Q(0)):
        raise Refusal('source first group row changed')
    # Construct true positive second-step bounds once per child-cell/context.
    tensors={}
    for f1,sites0,ext0,g1 in product((0,1),product((0,1),repeat=2),product((0,1),repeat=2),(False,True)):
        tensors[(f1,sites0,ext0,g1)]=tuple(I.enc(*x) for x in second_tensor(model,profile,ep[1],base,f1,sites0,ext0,g1))
    if len(tensors)!=64:raise Refusal('source context coverage')
    # The source group transition is chosen before averaging W1; mixing it
    # *inside* the contraction retains a valid common child probability law.
    mixed={}
    for f1,sites0,ext0,g0 in product((0,1),product((0,1),repeat=2),product((0,1),repeat=2),(False,True)):
        terms=source_group_weights(base,g0,2)
        if len(terms)!=2:raise Refusal('source transition group support changed')
        mixed[(f1,sites0,ext0,g0)]=tuple(
          sum((I.enc(w)*tensors[(f1,sites0,ext0,g1)][j] for g1,w in terms),ZERO)
          for j in range(16))
    oldstates=tuple((code,I.enc(*parent_joint_birth_mass(code)),p0_ranges(code)) for code in quarter_parent_cells(2))
    if len(oldstates)!=64:raise Refusal('source parent partition')
    mass_lo=sum((Q(parent_joint_birth_mass(code)[0]) for code,_,_ in oldstates),Q(0))
    mass_hi=sum((Q(parent_joint_birth_mass(code)[1]) for code,_,_ in oldstates),Q(0))
    if not 0<mass_lo<=1<=mass_hi:raise Refusal('parent mass enclosure does not contain one')
    @lru_cache(None)
    def first_sites(f0,codes,g0):return cell_sites(base,f0,quarter_parent_box(codes),g0)
    @lru_cache(None)
    def first_like(f0,codes,g0,sites0,ext0):
        _,gain=first_sites(f0,codes,g0)
        return I.enc(*cell_epoch_emission(model,profile,ep[0],gain,sites0,ext0))
    @lru_cache(None)
    def contracted(codes,ranges,f1,sites0,ext0,g0):
        return bellman_extrema(mixed[(f1,sites0,ext0,g0)],ranges)
    result=ZERO;fields={}
    for f0,f1 in product((0,1),repeat=2):
        subtotal=ZERO
        for codes,pold,ranges in oldstates:
            for g0,gwt in groups:
                sitep,_=first_sites(f0,codes,g0)
                for sites0 in product((0,1),repeat=2):
                    s=I.enc(*sitep[sites0])
                    mask=source_masks(base,sites0,g0,2)
                    if len(mask)!=1 or mask[0][0]!=(0,1):raise Refusal('two-survivor identity changed')
                    pm=I.enc(*mask[0][1])
                    for ext0 in product((0,1),repeat=2):
                        pe=I.enc(f(model.extent_initial_by_site[sites0[0]][ext0[0]])*f(model.extent_initial_by_site[sites0[1]][ext0[1]]))
                        child=contracted(codes,ranges,f1,sites0,ext0,g0)
                        subtotal += pold * I.enc(gwt) * s * pe * pm * first_like(f0,codes,g0,sites0,ext0) * child
        coeff=I.enc(f(base.field_initial[f0])*f(base.field_transition[f0][f1]))*I.enc(*init0)
        term=coeff*subtotal
        if term.l==0 or term.l>term.h:raise Refusal('positive field-pair missing')
        fields[f'{f0},{f1}']={'lower_exact':str(Q(term.l,SC)),'upper_exact':str(Q(term.h,SC))}
        result+=term
    if len(fields)!=4 or result.l<=0:raise Refusal('missing source field pair or evidence')
    ans={'case_id':case,'history':HISTORY,'lower_exact':str(Q(result.l,SC)),
         'upper_exact':str(Q(result.h,SC)),'field_pairs':fields,
         'source_second_contexts':len(tensors),'parent_cells':len(oldstates),
         'dyadic_denominator_exponent':128,'normalized_conditional_child_axes':4,
         'group_transition_mixed_before_child_extremization':True,
         'source_identity_bound_to_protocol_SHA256':PROTOCOL_SHA,
         'provisional_source_assumptions_remain':True}
    return ans

from ffbbp.d24ar_global_envelope import _source_pop_first_bounds


def certify(root:Path,case:str):
    """One-history tightening of immutable D24BF and finite-q2 comparator."""
    root=Path(root)
    if case not in PARENT_CERTS:raise Refusal('case not pinned')
    p=root/'evidence/d24bf_count2_sixteenth'/f'{case}.D24BF_CERT.json'
    if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=PARENT_CERTS[case]:
        raise Refusal('D24BF parent cert bytes untrusted')
    prev=json.loads(p.read_bytes())
    if prev.get('claim')!='SOFT_ONLY' or prev.get('classification')!='PRIVATE' or prev.get('case_id')!=case:
        raise Refusal('parent claim boundary')
    for flag in ('full_source_exact_real_instruction_DAG_proved','one_percent_or_high_fidelity_accuracy_proved',
                 'continuous_atomic_W_full_TV_small_proved','native_HGCO_full_runtime_qualified',
                 'real_world_identity_causality_or_operational_actions_allowed','github_or_lean_used'):
        if prev.get(flag) is not False:raise Refusal('parent unauthorized scientific claim')
    if prev.get('original_B001_B068_new_full_acceptances')!=0:raise Refusal('unearned task acceptance')
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    raw=run_source(proto,case)
    from ffbbp.d24ay_error_budget import HISTORY_COUNTS
    history=[];changed=[]
    for old in prev['history_intervals']:
        name=old['history']
        if name not in HISTORY_COUNTS or old['terminal_count']!=HISTORY_COUNTS[name]:
            raise Refusal('source physical history changed')
        if name==HISTORY:
            L,U=Q(old['lower_exact']),Q(old['upper_exact'])
            fresh_l,fresh_u=Q(raw['lower_exact']),Q(raw['upper_exact'])
            lo,hi=max(L,fresh_l),min(U,fresh_u)
            if not 0<lo<=hi:raise Refusal('conflicting source interval bounds')
            changed.append({'history':name,'old_lower_exact':str(L),'old_upper_exact':str(U),
                'new_raw_lower_exact':str(fresh_l),'new_raw_upper_exact':str(fresh_u),
                'intersection_lower_exact':str(lo),'intersection_upper_exact':str(hi),
                'strict_lower_improvement':lo>L,'strict_upper_improvement':hi<U})
        else:lo,hi=Q(old['lower_exact']),Q(old['upper_exact'])
        history.append({'history':name,'terminal_count':old['terminal_count'],
            'lower_exact':str(lo),'upper_exact':str(hi)})
    if len(history)!=10 or len(changed)!=1 or len({r['history'] for r in history})!=10:
        raise Refusal('incomplete frozen history partition')
    lo=[sum((Q(r['lower_exact']) for r in history if r['terminal_count']==n),Q(0)) for n in range(3)]
    hi=[sum((Q(r['upper_exact']) for r in history if r['terminal_count']==n),Q(0)) for n in range(3)]
    if not all(x>0 for x in lo) or not sum(lo)>0 or sum(lo)>sum(hi):raise Refusal('no positive evidence denominator')
    q=tuple(Q(z) for z in prev['finite_q2_count_posterior_exact'])
    if len(q)!=3 or sum(q)!=1 or any(x<=0 for x in q):raise Refusal('q2 changed')
    extremums=[]
    for n in range(3):
        lower=lo[n]/(lo[n]+sum((hi[j] for j in range(3) if j!=n),Q(0)))
        upper=hi[n]/(hi[n]+sum((lo[j] for j in range(3) if j!=n),Q(0)))
        extremums.extend(((abs(q[n]-lower),n,'LOWER'),(abs(q[n]-upper),n,'UPPER')))
    tv,n,endpoint=max(extremums)
    old_tv=Q(prev['count_TV_new_upper_exact'])
    if tv>=old_tv:raise Refusal('no strict count posterior improvement')
    return {'schema':'FFBBP_D24BG_NORMALIZED_CHILD_BERNOULLI_GROUP_MIX_SCOPED_V1',
        'case_id':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
        'protocol_sha256':PROTOCOL_SHA,'case_sha256':CASE_SHAS[case],
        'parent_D24BF_cert_sha256':PARENT_CERTS[case],
        'method':'FOUR_CONDITIONAL_CHILD_AXES_BERNOULLI_COMPLEMENTS_AND_G1_MIX_WITH_OUTWARD_DYADICS',
        'new_source_history':raw,'history_source_intersection':changed[0],
        'history_intervals':history,
        'finite_q2_count_posterior_exact':[str(z) for z in q],
        'count_TV_previous_upper_exact':str(old_tv),
        'count_TV_new_upper_exact':str(tv),
        'count_TV_strictly_improved':True,
        'active_terminal_count':n,'active_event_probability_endpoint':endpoint,
        'evidence_lower_exact':str(sum(lo)),'evidence_upper_exact':str(sum(hi)),
        'full_source_exact_real_instruction_DAG_proved':False,
        'independently_qualified_continuous_Beta_accuracy':False,
        'continuous_atomic_W_full_TV_small_proved':False,
        'one_percent_or_high_fidelity_accuracy_proved':False,
        'native_HGCO_full_runtime_qualified':False,
        'external_source_rights_clock_authentication_or_calibration_qualified':False,
        'real_world_identity_causality_or_operational_actions_allowed':False,
        'original_B001_B068_new_full_acceptances':0,
        'github_or_lean_used':False}
