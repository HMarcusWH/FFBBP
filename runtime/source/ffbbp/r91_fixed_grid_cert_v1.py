"""R91 exact-rational grid-path certificate for the pinned R90 synthetic law.

A *new* fixed-grid numerical algorithm, not a re-export of R85's source,
not a proof that any field exists, and not an admission of real observations.
Only the frozen three-epoch, eight-hidden-path R90 toy law is supported.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
from . import r90_native_owner as R90

class Refusal(ValueError): pass

PROFILE_ID=R90.PROFILE_ID
MODEL_SHA=R90.CONTRACT_SHA
R85_CERT_SOURCE_SHA='4c1944b3b50694c5a9d479e814a7cdf1ac8a6d7ef713a656320682b78e0bf5b0'
FIXTURE_SHA='6d718479be001922d1c735861f060ce2903f24b500442dbeb6ad1fbf98610309'
FIXTURE_SEMANTIC_SHA='7f4d740176de304dadddd2b94c3b588b48f15cd704711e4c97b2b6f9d455af09'
GRIDS=(65536,256)
LIKELIHOOD_TOL=Q(1,1024)
POSTERIOR_TV_TOL=Q(1,20)
EVIDENCE_FLOOR=Q(1,1024)
RELEASE=R90.RELEASE


def downward(value,scale): return Q(value.numerator*scale//value.denominator,scale)
def upward(value,scale): return -downward(-value,scale)
def nearest(value,scale): return downward(value+Q(1,2*scale),scale)
def fmt(v):return f'{v.numerator}/{v.denominator}'

def _box_tv(lower,upper,estimate):
    """Exact normalized 8-path posterior box worst-case TV via subset optimization."""
    if len(lower)!=8 or len(upper)!=8 or len(estimate)!=8:
        raise Refusal('R91_ONLY_EIGHT_HIDDEN_PATHS')
    if not all(Q(0)<=a<=x<=b<=Q(1) for a,b,x in zip(lower,upper,estimate)):
        raise Refusal('R91_INVALID_POSTERIOR_ENCLOSURE')
    if not sum(lower)<=1<=sum(upper) or sum(estimate)!=1:
        raise Refusal('R91_INFEASIBLE_NORMALIZED_BOX')
    most=Q(0);total_low=sum(lower)
    for mask in range(256):
        up_in=low_in=point_in=Q(0)
        for j in range(8):
            if mask&(1<<j):
                up_in+=upper[j];low_in+=lower[j];point_in+=estimate[j]
        possible=min(up_in,1-(total_low-low_in))
        most=max(most,possible-point_in)
    if not 0<=most<=1:raise Refusal('R91_TV_BOUND_OUT_OF_RANGE')
    return most


def certify(law,observations,mode,*,denominator=65536):
    """Return a prospective certificate and exact verification, never a release grant.

    R91's evaluator is separate from both R85's and R90's posterior algorithms:
    it propagates rounded per-stage path mass boxes through a finite Markov law.
    It uses R90 source-law helpers for the exact *factors* to prevent law drift.
    """
    if type(denominator) is not int or denominator not in GRIDS:
        raise Refusal('R91_FROZEN_GRID_ONLY')
    if mode not in ('all_scores','high_only'):raise Refusal('R91_UNKNOWN_SCORE_MODE')
    R90.model_from_fixture(law)
    if R90.digest(law)!=FIXTURE_SEMANTIC_SHA:raise Refusal('R91_NOT_EXACT_PINNED_SYNTHETIC_MODEL')
    if type(observations) not in (tuple,list) or len(observations)!=3:
        raise Refusal('R91_THREE_COMPLETE_EPOCHS_REQUIRED')
    # R90's exact owner validates individual observation count/availability semantics.
    exact=R90.native_path_masses(law,observations,mode)
    stage_cache={}
    for t,z in product(range(3),(0,1)):
        item=observations[t]; available=item is not None
        availability=R90.weight_available(law,t,z,available,observations[t-1] is not None if t else None)
        emission=R90.mark_probability(law,z,item,mode)
        stage_cache[t,z]=availability*emission
    intervals={(): (Q(1),Q(1),Q(1))}
    for t in range(3):
        following={}
        for prefix,(lo,hi,point) in sorted(intervals.items()):
            for z in (0,1):
                transition=R90.rational(law['initial_z'][z] if t==0 else law['k_z'][prefix[-1]][z])
                factor=transition*stage_cache[t,z]
                l=downward(lo*factor,denominator)
                h=upward(hi*factor,denominator)
                p=nearest(point*factor,denominator)
                if not 0<=l<=p<=h:raise Refusal('R91_NUMERICAL_POINT_ESCAPE')
                following[prefix+(z,)]=(l,h,p)
        intervals=following
    paths=tuple(sorted(intervals))
    low=tuple(intervals[p][0] for p in paths)
    high=tuple(intervals[p][1] for p in paths)
    point=tuple(intervals[p][2] for p in paths)
    dlow=sum(low);dhigh=sum(high);dpoint=sum(point)
    max_error=max(dpoint-dlow,dhigh-dpoint)
    # Three-epoch 2-state tree: 2+4+8 fractional grid operations.
    global_width_limit=Q((1<<5)-6,denominator)
    point_error_limit=Q((1<<3)-1,denominator)
    if max_error>global_width_limit or dhigh-dlow>global_width_limit:
        raise Refusal('R91_PROSPECTIVE_ARITHMETIC_ENVELOPE_FAIL')
    reasons=[]
    likelihood_ok=max_error<=LIKELIHOOD_TOL
    if not likelihood_ok:reasons.append('LIKELIHOOD_BOUND_EXCEEDS_FROZEN_TARGET')
    if dlow<EVIDENCE_FLOOR:reasons.append('CERTIFIED_EVIDENCE_LOWER_THAN_FLOOR')
    if dlow==0:reasons.append('ZERO_OR_UNCERTAIN_EVIDENCE_DENOMINATOR')
    if dpoint==0:reasons.append('ZERO_APPROXIMATE_EVIDENCE')
    estimate=None;posterior_box=None;tv=None
    if dlow>0 and dpoint>0:
        estimate=tuple(p/dpoint for p in point)
        posterior_box=[]
        for i in range(8):
            lower_den=low[i]+sum(high)-high[i]
            upper_den=high[i]+sum(low)-low[i]
            lowerp=low[i]/lower_den if lower_den else Q(0)
            upperp=high[i]/upper_den if upper_den else Q(1)
            lowerp=max(Q(0),lowerp);upperp=min(Q(1),upperp)
            if not lowerp<=estimate[i]<=upperp:
                raise Refusal('R91_ESTIMATOR_NOT_IN_POSTERIOR_BOX')
            posterior_box.append((lowerp,upperp))
        tv=_box_tv(tuple(v[0] for v in posterior_box),tuple(v[1] for v in posterior_box),estimate)
        if tv>POSTERIOR_TV_TOL:reasons.append('PATH_POSTERIOR_TV_BOUND_EXCEEDS_FROZEN_TARGET')
    # These check that the prospective bounds actually enclose a separate exact owner.
    true_evidence=sum(exact.values(),Q())
    if not dlow<=true_evidence<=dhigh:
        raise Refusal('R91_EXACT_LIKELIHOOD_NOT_ENCLOSED')
    if abs(true_evidence-dpoint)>max_error:
        raise Refusal('R91_TRUE_LIKELIHOOD_ERROR_EXCEEDS_CERTIFICATE')
    if sum((abs(exact[p]-point[i]) for i,p in enumerate(paths)),Q())>point_error_limit:
        raise Refusal('R91_POINT_L1_ENVELOPE_FAIL')
    if any(not low[i]<=exact[p]<=high[i] for i,p in enumerate(paths)):
        raise Refusal('R91_EXACT_PATH_NUMERATOR_NOT_ENCLOSED')
    if posterior_box is not None:
        truth=tuple(exact[p]/true_evidence for p in paths)
        if any(not a<=x<=b for x,(a,b) in zip(truth,posterior_box)):
            raise Refusal('R91_POSTERIOR_BOX_NOT_ENCLOSING_TRUTH')
        actual_tv=sum((abs(truth[i]-estimate[i]) for i in range(8)),Q())/2
        if actual_tv>tv:raise Refusal('R91_TV_WITNESS_FAIL')
    accept=likelihood_ok and dlow>=EVIDENCE_FLOOR and dpoint>0 and tv is not None and tv<=POSTERIOR_TV_TOL
    return {'schema':'FFBBP_R91_FINITE_GRID_PATH_CERT_V1', 'synthetic_only':True,
            'profile_id':PROFILE_ID,'model_contract_sha256':MODEL_SHA,'denominator':denominator,
            'score_mode':mode,'observations':observations,'hidden_path_count':8,
            'status':'PASS_BOTH_TARGETS' if accept else 'REFUSE',
            'likelihood_qualified':likelihood_ok,'posterior_path_qualified':accept,
            'reasons':reasons, 'certified_evidence_lower':fmt(dlow),
            'certified_evidence_upper':fmt(dhigh),'approximate_evidence':fmt(dpoint),
            'likelihood_error_bound':fmt(max_error),
            'path_posterior_tv_bound':fmt(tv) if tv is not None else None,
            'posterior_estimate':{''.join(map(str,p)):fmt(estimate[i]) for i,p in enumerate(paths)} if estimate is not None else None,
            'exact_posterior_witness_checked':True,
            'real_source_admitted':False,'full_release_authorized':False,'release':RELEASE}


def certify_pinned_fixture(path,observations,mode,*,denominator=65536):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise Refusal('R91_FIXTURE_PATH_UNTRUSTED')
    raw=p.read_bytes()
    if sha256(raw).hexdigest()!=FIXTURE_SHA:raise Refusal('R91_MODEL_FIXTURE_CHANGED')
    return certify(json.loads(raw),observations,mode,denominator=denominator)


def certify_replayed_owner(owner,*,denominator=65536):
    """Tie a prospective certificate to one verified local R90 journal snapshot.

    Does not authorize serving/credentials or release. Retracted and incomplete
    source factors are refused, not treated as unavailable observations.
    """
    if type(owner) is not R90.R90NativeOwner:
        raise Refusal('R91_UNRECOGNIZED_JOURNAL_OWNER')
    snap=owner.snapshot()  # calls R90's independent hash-chain verification
    if snap['status']!='PASS_FINITE_SYNTHETIC_EXACT_ONLY' or snap['factor_count']!=3:
        raise Refusal('R91_INCOMPLETE_OR_RETRACTED_JOURNAL')
    if snap['model_contract_sha256']!=MODEL_SHA or snap['source_fixture_sha256']!=FIXTURE_SHA:
        raise Refusal('R91_JOURNAL_SOURCE_MISMATCH')
    result=certify(owner.model,snap['observation'],owner.mode,denominator=denominator)
    if Q(result['certified_evidence_lower'])>Q(snap['joint_evidence']) or Q(result['certified_evidence_upper'])<Q(snap['joint_evidence']):
        raise Refusal('R91_JOURNAL_EXACT_EVIDENCE_NOT_ENCLOSED')
    return {**result,'journal_head':snap['journal_head'],'journal_length':snap['journal_length'],
            'source_revision_roster':snap['source_revision_roster'],
            'journal_state_verified':True,'execution_authorized':False}
