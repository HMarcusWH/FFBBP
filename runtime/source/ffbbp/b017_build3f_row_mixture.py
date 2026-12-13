"""Build 3F — exhaustive source-issued row-mass and nuisance-mixture arithmetic.

The mathematical comparison treats the source-issued transition component
probabilities and source-issued per-sign per-sensor emission densities as exact
binary64 dyadics. For the two frozen D24R cases, compare (a) source p0/K row
normalization and (b) source rounded sign mixture against exact-rational
normalization/mixing. Derive a finite q2 indexed-path TV bound by multiplicative
ratios on the entire 1,153,156-arc support, then combine with Build3E's
source-issued-factor path multiplication bound.

NO claim for source upstream exp/Gibbs/spatial, Gaussian/Poisson, beta quantiles,
continuous Beta integration or real-source calibration. PRIVATE / SOFT_ONLY.
"""
from __future__ import annotations

from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import json
import math
import sys

from .b017_build3_source_bounds import admitted_case, MODEL, PROFILE, PROTOCOL_SHA, CASE_SHAS
from .b017_build3e_path_accumulation import strict_factor, ARCS, PARENTS
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_d11_mark_catalog import world_emission_signature
from .common import Refusal
from . import e7_e3g_selected_gaussian as src

SCHEMA='FFBBP_BUILD3F_EXHAUSTIVE_ROW_AND_NUISANCE_MIXTURE_V1'
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
DEV45_SHA='3298b034ea545c677f0cfec27f8d2166d5682a5e209b9e6fdeb8f473c60a33a6'
SOURCE3E_SHA='9a47dca503c37cb1468caeb02f48d5830f7e0269b72ab63be531edb4d8ca1caa'
ROW_BITS=300


def _fraction(x:float)->Q:
    if type(x) is not float or not math.isfinite(x):
        raise Refusal('nonfinite or non-binary64 source factor')
    return Q.from_float(x)


def _row_sum(row)->Q:
    whole=0
    for _,p in row:
        n,e=strict_factor(p)
        if e>ROW_BITS: raise Refusal('row exponent outside declared finite dyadic cap')
        whole+=n<<(ROW_BITS-e)
    if whole<=0:raise Refusal('missing positive source row')
    return Q(whole,1<<ROW_BITS)


def _source_sign_mixture(model,profile,epoch,world)->tuple[float,Q]:
    """Record the original source's issued per-sign sensor densities in one call.

    A temporary function-level tracer preserves the original sensor evaluator
    and is unconditionally restored. It never replaces source exp/Poisson/Gaussian.
    """
    recorded=[]
    original=src._sensor_density
    def capture(*args,**kwargs):
        value=original(*args,**kwargs)
        if not isinstance(value,float):value=float(value)
        if not math.isfinite(value) or value<=0:raise Refusal('source sensor conditional factor not positive')
        # _sensor_density args = (model,world,op,mode,profile,sign,algorithm,...)
        op=args[2];mode=args[3];sign=args[5]
        recorded.append((sign,op.sensor_id,mode,value))
        return value
    src._sensor_density=capture
    try:
        emitted=src.selected_epoch_likelihood(model,world,epoch,profile,'A')
    finally:
        src._sensor_density=original
    strict_factor(emitted)
    rho=_fraction(float(profile.shared_state_probability))
    signs=((0,Q(1)-rho),(-1,rho/2),(1,rho/2))
    expected=[(s,sid,epoch.status(sid)) for s,weight in signs if weight>0 for sid in ('A','B')]
    if [(s,sid,mode) for s,sid,mode,_ in recorded]!=expected:
        raise Refusal('shared-nuisance or opportunity factor source order changed')
    by={(s,sid):_fraction(v) for s,sid,mode,v in recorded}
    ideal=sum((weight*by[(s,'A')]*by[(s,'B')] for s,weight in signs if weight>0),Q(0))
    if ideal<=0:raise Refusal('zero exact-rational nuisance mixture')
    return emitted,ideal


def _cache_mixture(model,profile,epoch):
    cache={}; min_ratio=None; max_ratio=None
    def evaluate(world):
        nonlocal min_ratio,max_ratio
        key=world_emission_signature(world,False)
        if key not in cache:
            val,ideal=_source_sign_mixture(model,profile,epoch,world)
            relative=ideal/_fraction(val)
            if relative<=0:raise Refusal('nonpositive nuisance mixture relative factor')
            cache[key]=(val,relative)
            min_ratio=relative if min_ratio is None else min(min_ratio,relative)
            max_ratio=relative if max_ratio is None else max(max_ratio,relative)
        return cache[key][0]
    def report():
        if min_ratio is None or max_ratio is None:raise Refusal('source emission cache empty')
        return len(cache),min_ratio,max_ratio
    return evaluate,report


def _parent3e(root:Path):
    file=root/'evidence/b017_build3e_stage/BUILD3E_ALL_ARCS_DYADIC_PATH.json'
    if sha256(file.read_bytes()).hexdigest()!=SOURCE3E_SHA:raise Refusal('wrong sealed dev45 source issued-factor evidence')
    report=json.loads(file.read_bytes())
    if [c['case_id'] for c in report['cases']]!=list(CASES) or report.get('path_count')!=ARCS:
        raise Refusal('source conditional path evidence not matching complete frozen support')
    from .b017_build3e_path_accumulation import SCHEMA as SCHEMA3E
    if report.get('schema')!=SCHEMA3E:raise Refusal('wrong parent arithmetic evidence type')
    if report.get('complete_source_binary64_accuracy_established') is not False:raise Refusal('parent claim promoted')
    return {c['case_id']:Q(c['all_indexed_paths_TV_upper_exact']) for c in report['cases']}


def record_case(case, prior_mass, row_lo, row_hi, epoch0, epoch1, previous):
    n0,l0,u0=epoch0;n1,l1,u1=epoch1
    if not (prior_mass>0 and row_lo>0 and row_hi>=row_lo and n0>0 and n1>0
            and 0<l0<=u0 and 0<l1<=u1 and previous>=0):
        raise Refusal('nonpositive source normalizer or invalid mixture support')
    row_scale_lo=Q(1)/(prior_mass*row_hi)
    row_scale_hi=Q(1)/(prior_mass*row_lo)
    ratio_lo=row_scale_lo*l0*l1
    ratio_hi=row_scale_hi*u0*u1
    if not (Q(0)<ratio_lo<=ratio_hi):raise Refusal('invalid ratio interval')
    # For exact source-issued p0,K,L0,L1, the exact mathematical rescaling of
    # every indexed path lies within [ratio_lo,ratio_hi]. The original and
    # corrected posteriors have TV <= sum |path mass changes| / source evidence.
    delta=max(abs(Q(1)-ratio_lo),abs(ratio_hi-Q(1)))
    if delta>=Q(1,1000000):raise Refusal('source normalization/mixing differs outside strict research regime')
    full=delta+previous
    if full>=Q(1):raise Refusal('composed source-conditional bound is vacuous')
    return {
        'case_id':case,'observation_sha256':CASE_SHAS[case],
        'distinct_epoch0_emission_signatures':n0,
        'distinct_epoch1_emission_signatures':n1,
        'source_to_exact_mixture_ratio_min_epoch0':str(l0),
        'source_to_exact_mixture_ratio_max_epoch0':str(u0),
        'source_to_exact_mixture_ratio_min_epoch1':str(l1),
        'source_to_exact_mixture_ratio_max_epoch1':str(u1),
        'pathwise_correction_ratio_lower_exact':str(ratio_lo),
        'pathwise_correction_ratio_upper_exact':str(ratio_hi),
        'emitted_to_row_normalized_and_exact_shared_mixture_TV_upper_exact':str(delta),
        'emitted_to_row_normalized_and_exact_shared_mixture_TV_upper_18dp':up(delta),
        'inherited_dev45_final_path_multiplication_TV_upper_exact':str(previous),
        'composed_path_multiplication_and_row_mixture_TV_upper_exact':str(full),
        'composed_path_multiplication_and_row_mixture_TV_upper_18dp':up(full),
        'upstream_internal_spatial_population_gaussian_poisson_libm_error_certified':False,
        'beta_inverse_and_continuous_quadrature_error_certified':False,
        'real_world_field_identification_authorized':False,
    }


def up(x:Q,dp=18)->str:
    if x<0:raise Refusal('negative numerical error')
    whole=(x.numerator*10**dp+x.denominator-1)//x.denominator
    return f'{whole//10**dp}.{whole%10**dp:0{dp}d}'


def run(protocol:str|Path, *,root:str|Path,progress=False):
    if not(sys.float_info.radix==2 and sys.float_info.mant_dig==53 and sys.float_info.rounds==1):
        raise Refusal('binary64 round-nearest environment required')
    inputs={c:admitted_case(protocol,c)[1:] for c in CASES}
    model,profile,epochs=inputs[CASES[0]]
    if inputs[CASES[1]][0].model_digest!=model.model_digest or inputs[CASES[1]][1].to_dict()!=profile.to_dict() or inputs[CASES[1]][2][0].to_dict()!=epochs[0].to_dict():
        raise Refusal('C06 C08 model/nuisance/epoch0 drift')
    inherited=_parent3e(Path(root))
    initial=transition_row(model,None,2)
    if len(initial)!=PARENTS:raise Refusal('initial support cardinality changed')
    prior_mass=_row_sum(initial)
    common,report0=_cache_mixture(model,profile,epochs[0])
    eval1,rep1={},{}
    for case in CASES:
        eval1[case],rep1[case]=_cache_mixture(*inputs[case][:2],inputs[case][2][1])
    row_lo=None;row_hi=None;count=0
    for j,(world,p0) in enumerate(initial):
        strict_factor(p0)
        common(world)
        successors=transition_row(model,world,2)
        s=_row_sum(successors)
        row_lo=s if row_lo is None else min(row_lo,s)
        row_hi=s if row_hi is None else max(row_hi,s)
        for child,tr in successors:
            count+=1
            strict_factor(tr)
            for case in CASES: eval1[case](child)
        if progress and (j+1)%200==0:print('Build3F: audited',j+1,'/',PARENTS,'rows;',count,'arcs',flush=True)
    if count!=ARCS:raise Refusal('incomplete frozen indexed path support')
    if row_lo<=0 or row_hi<=0:raise Refusal('invalid source transition normalizer range')
    cases=[record_case(c,prior_mass,row_lo,row_hi,report0(),rep1[c](),inherited[c]) for c in CASES]
    return {'schema':SCHEMA,'date':'2026-10-24','classification':'PRIVATE','claim':'SOFT_ONLY',
        'immutable_parent_dev45_sha256':DEV45_SHA,'source_dev45_full_path_certificate_sha256':SOURCE3E_SHA,
        'protocol_sha256':PROTOCOL_SHA,'model_sha256':MODEL,'profile_sha256':PROFILE,
        'initial_source_worlds':len(initial),'conditional_transition_rows':len(initial),'indexed_path_arcs':count,
        'emitted_initial_row_mass_as_exact_dyadic':str(prior_mass),
        'emitted_conditional_row_mass_min_exact':str(row_lo),
        'emitted_conditional_row_mass_max_exact':str(row_hi),
        'cases':cases,
        'audited_operation_scope':'ALL_SOURCE_EMITTED_ROW_NORMALIZERS_AND_SHARED_NUISANCE_FINAL_MIXTURE_STAGES',
        'per_sensor_poisson_gaussian_and_target_rate_internal_arithmetic_certified':False,
        'population_group_spatial_internal_softmax_libm_error_certified':False,
        'quantile_error_combined_with_this_numeric_bound':False,
        'complete_source_binary64_error_certified':False,
        'continuous_beta_quadrature_error_certified':False,
        'operational_or_person_identification_authorized':False,
        'github_or_lean_used':False}


def canonical(x)->bytes:
    return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode()


def generate(protocol, output_dir, root, *,progress=False):
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    data=run(protocol,root=root,progress=progress)
    a=canonical(data)
    (out/'BUILD3F_ALL_ROWS_NUISANCE_MIXTURE.json').write_bytes(a)
    index={'schema':'FFBBP_BUILD3F_SOURCE_EVIDENCE_INDEX_V1','date':'2026-10-24',
        'sha256':sha256(a).hexdigest(),'case_ids':list(CASES),
        'claim':'SOFT_ONLY','complete_source_binary64_error_certified':False,
        'continuous_beta_quadrature_error_certified':False,
        'github_or_lean_used':False}
    (out/'BUILD3F_EVIDENCE_INDEX.json').write_bytes(canonical(index))
    return data
