"""D24BI: exact-real, fixed-positive-population source path density enclosure.

This is a single *pointwise physical-path density* (dW x counting measure),
not the mass of an integrated complete-history class, and not a binary64
instruction-accuracy proof. The original C06/C08 source input bytes are pinned.
PRIVATE / SOFT_ONLY.
"""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from fractions import Fraction as Q
import json, math

from .d24bh_zero_birth_factor_audit import (
    I, Refusal, frac, exp_positive, exp_neg, pi_machin, gauss_scalar,
    epoch_null, SOURCE_HASHES as BH_SOURCE_HASHES, SOURCE_PATHS as BH_SOURCE_PATHS,
    CASES,
)
from .b017_build3_source_bounds import admitted_case, PROTOCOL_SHA, CASE_SHAS

SCHEMA = 'FFBBP_D24BI_FIXED_ONE_LATE_BIRTH_POSITIVE_SOURCE_PATH_V1'
CLAIM = 'PRIVATE_SOFT_ONLY_POINTWISE_SOURCE_EXACT_REAL_ONLY'
SOURCE_PATHS = (*BH_SOURCE_PATHS,
    'ffbbp/continuous_influence.py', 'ffbbp/finite_extent_reference.py',
    'ffbbp/b017_build3_source_bounds.py', 'ffbbp/d24bh_zero_birth_factor_audit.py')
# Exact frozen source text identities, not a trust signature.
SOURCE_HASHES = {
    **BH_SOURCE_HASHES,
    'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
    'ffbbp/finite_extent_reference.py':'6f45516d00ced5ef90f7563eb9b61db83ef66d92578f4904d633bb61d7439fb2',
    'ffbbp/b017_build3_source_bounds.py':'3a2985f8713edb2c35b45a019cc0192cb0ee3eca47b9f9cccb15560965a4858e',
    'ffbbp/d24bh_zero_birth_factor_audit.py':'66fd31c51d5d6b5e1ce7def51b8a1e01263d1761f50e9bd0ba0c04820d212788',
}
FIXED_WEIGHT = (Q(1,4), Q(1,4))

@lru_cache(512)
def signed_exp(x:Q,bits:int)->I:
    x=frac(x)
    return exp_positive(x,bits) if x>=0 else exp_neg(-x,bits)

def certified_positive_path(root:Path,case:str,field0:int,field1:int,site:int,extent:int,bits:int=160):
    root=Path(root)
    if bits not in (160,192,208) or case not in CASES or any(type(z) is not int or z not in (0,1) for z in (field0,field1,site,extent)):
        raise Refusal('unregistered source path or directed arithmetic profile')
    p=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('original D24R protocol identity mismatch')
    for rel in SOURCE_PATHS:
        f=root/rel
        if not f.is_file() or f.is_symlink():raise Refusal('original source function missing')
        expected=SOURCE_HASHES[rel]
        if sha256(f.read_bytes()).hexdigest()!=expected:
            raise Refusal('original source function mutated')
    _,model,pr,epochs=admitted_case(p,case)
    base=model.group.base
    if len(epochs)!=2 or base.max_live!=2 or base.max_ever_born!=2 or base.site_count!=2 or model.observation.E!=2:
        raise Refusal('outside frozen original B017 source law')
    if tuple(tuple(map(frac,row)) for row in model.group.beta_initial)!=( (Q(2),Q(2)),(Q(5,2),Q(2))):
        raise Refusal('different beta prior requires a separate normalization derivation')
    if tuple(map(frac,base.birth_site))!=(Q(1,2),Q(1,2)):
        raise Refusal('unproved birth-site geometry')
    # This exact profile is a newborn only at epoch 1, after an empty epoch 0.
    # Gibbs pair potential is nonzero only in the *admissible k=2 competing branch*;
    # there is no pair among one newborn and no survival parent at epoch 1.
    lam,gamma=frac(base.birth_rate),frac(base.population_coupling)
    if not (0<lam<4 and 0<gamma<16):raise Refusal('population normalization outside proven range')
    one=I.scalar(1,bits)
    denominator=(one+I.scalar(lam,bits)+I.scalar(lam**2/2,bits)*exp_positive(gamma,bits)).positive()
    pop0=one.div(denominator).positive()
    pop1=I.scalar(lam,bits).div(denominator).positive()
    gcoef=I.scalar(sum((frac(z) for z in base.group_event_weights),Q(0)),bits).positive()
    ff0=I.scalar(frac(base.field_initial[field0]),bits)
    ff1=I.scalar(frac(base.field_transition[field0][field1]),bits)
    if ff0.l<=0 or ff1.l<=0:raise Refusal('nonpositive source field-path support')
    # Normalized Beta(2,2) and Beta(5/2,2) densities evaluated at exactly w=1/4.
    # 6*w*(1-w)=9/8 and (35/4)*w^(3/2)*(1-w)=105/128.
    bpdf0=I.scalar(Q(9,8),bits)
    bpdf1=I.scalar(Q(105,128),bits)
    beta=bpdf0*bpdf1
    response=sum((frac(v)*w for v,w in zip(base.field_values[field1],FIXED_WEIGHT)),Q(0))
    spatial_strength=frac(base.field_motion_gain)*response
    # p(site) proportional to birth_site[site] exp(orientation * strength),
    # orientation = -1 for site=0, +1 for site=1.
    site_logits=[I.scalar(frac(base.birth_site[s]),bits)*signed_exp((2*s-1)*spatial_strength,bits) for s in range(2)]
    sp=site_logits[site].div(site_logits[0]+site_logits[1]).positive()
    ex=I.scalar(frac(model.extent_initial_by_site[site][extent]),bits).positive()
    pi=pi_machin(bits)
    prior_likelihood=epoch_null(model,pr,epochs[0],pi)
    active_likelihood,origin_evidence=positive_epoch(model,pr,epochs[1],field1,site,extent,response,pi)
    transition0=ff0*pop0*gcoef
    transition1=ff1*pop1*gcoef*beta*sp*ex
    density=transition0*prior_likelihood*transition1*active_likelihood
    density.positive()
    core0=(field0,0,(),()); world0=(core0,())
    core1=(field1,1,((0,site,(.25,.25)),),((0,),));world1=(core1,((0,extent),))
    # Nonrigorous native binary64 parity is separately reported, never used to
    # establish exact-real enclosure or instruction-level libm correctness.
    from .e7_e3g_selected_gaussian import selected_epoch_likelihood
    native=float(model.transition_density(None,world0,'STAY')*selected_epoch_likelihood(model,world0,epochs[0],pr)
        *model.transition_density(world0,world1,'STAY')*selected_epoch_likelihood(model,world1,epochs[1],pr))
    lo,hi=density.rational()
    central=(lo+hi)/2
    if not (native>0 and abs(float(central)-native)<=max(1e-20,1e-11*abs(native))):
        raise Refusal('nonrigorous native diagnostic differs from exact-real model too much')
    return dict(schema=SCHEMA,claim=CLAIM,classification='PRIVATE',case_id=case,
        fixed_physical_path=dict(f0=field0,f1=field1,late_birth=1,site=site,extent=extent,
            initial_world_empty=True,survivor_count=0,group_event='STAY',w=['1/4','1/4']),
        measure='COUNTING_DISCRETE_TIMES_LEBESGUE_dW1_dW2_POINTWISE_DENSITY',
        source_protocol_sha256=PROTOCOL_SHA,source_case_sha256=CASE_SHAS[case],
        source_file_sha256={rel:sha256((root/rel).read_bytes()).hexdigest() for rel in SOURCE_PATHS},
        beta_birth_density_at_point=beta.string(),
        source_gibbs_normalizer=denominator.string(),
        source_k0_probability=pop0.string(), source_k1_probability=pop1.string(),
        source_empty_singleton_group_coefficient=gcoef.string(),
        source_spatial_probability=sp.string(), source_extent_probability=ex.string(),
        shared_nuisance_epoch0=prior_likelihood.string(),
        shared_nuisance_epoch1=active_likelihood.string(),
        original_mark_one_origin_terms=origin_evidence,
        transition0=transition0.string(),transition1=transition1.string(),
        total_path_pointwise_density=density.string(),
        nonrigorous_original_binary64_diagnostic=float(native),
        dyadic_bits=bits, full_history_probability_certificate=False,
        full_original_source_instruction_DAG_proved=False,
        original_binary64_execution_rounding_certified=False,
        source_W_free_count_TV_updated=False, full_continuous_W_total_variation_certified=False,
        original_B001_B068_tasks_new_full_acceptances=0,
        real_source_calibration_or_operational_authority=False)

def positive_epoch(model,pr,ep,field,site,extent,response,pi:I):
    bits=pi.bits
    if not model.observation.M==1 or ep.epoch.epoch!=1:
        raise Refusal('unregistered positive-population observation dimension')
    rho=frac(pr.shared_state_probability)
    if not 0<=rho<=1:raise Refusal('negative nuisance measure')
    weights=((0,1-rho),(-1,rho/2),(1,rho/2))
    total=I.scalar(0,bits);components=[]
    for sign,prior in weights:
        path=I.scalar(prior,bits)
        sensor_rows=[]
        for op in ep.epoch.opportunities:
            mode=ep.status(op.sensor_id)
            s=model.observation.sensors[op.sensor_id]
            spec=pr.sensors[op.sensor_id]
            if mode=='UNAVAILABLE':
                if op.marks:raise Refusal('unavailable source with observed marks')
                sensor_rows.append((op.sensor_id,mode,I.scalar(1,bits),None))
                continue
            gain=1+sign*frac(spec.relative_count_gain)
            if gain<=0:raise Refusal('nonpositive conditional nuisance gain')
            target=I.scalar(gain*frac(s['rates'][site*2+extent]),bits)*signed_exp(frac(model.field_return_gain)*response,bits)
            clutter=I.scalar(gain*frac(s['clutter_rate']),bits)
            rate=target+clutter
            if rate.l<=0:raise Refusal('nonpositive observed target+clutter intensity')
            void=exp_neg(Q(rate.h,rate.scale),bits)  # conservative lower at rate.upper
            void_high=exp_neg(Q(rate.l,rate.scale),bits)
            void=I(void.l,void_high.h,bits)
            re,rn=frac(spec.report_empty),frac(spec.report_nonempty)
            if mode=='SCHEDULED_MISSING':
                if op.marks:raise Refusal('scheduled-missing source with returns')
                val=I.scalar(1-rn,bits)+I.scalar(rn-re,bits)*void
                origins=None
            elif mode=='ACTIVE' and len(op.marks)==0:
                val=I.scalar(re,bits)*void;origins=None
            elif mode=='ACTIVE' and len(op.marks)==1 and len(op.marks[0])==1:
                y=frac(op.marks[0][0]);bias=sign*frac(spec.mark_bias[0]);z=site*2+extent
                gcl=gauss_scalar(y,frac(s['clutter_mean'][0])+bias,s['clutter_covariance'][0][0],pi)
                gt=gauss_scalar(y,frac(s['means'][z][0])+bias,s['covariances'][z][0][0],pi)
                origin_cl=clutter*gcl;origin_target=target*gt
                val=I.scalar(rn,bits)*void*(origin_cl+origin_target)
                origins={'clutter':origin_cl.string(),'target':origin_target.string(),
                         'sum_before_report_and_void':(origin_cl+origin_target).string()}
            else:raise Refusal('unsupported source reporting mode or number of marks')
            val.positive()
            sensor_rows.append((op.sensor_id,mode,val,origins))
        if len(sensor_rows)!=2:raise Refusal('not exactly two source opportunity factors')
        for _,_,val,_ in sensor_rows:path=path*val
        total=total+path
        components.append({'u':sign,'nuisance_prior':str(prior),'sensor_states':[z[1] for z in sensor_rows],
            'sensor_factors':[z[2].string() for z in sensor_rows],
            'origin_terms':[z[3] for z in sensor_rows], 'weighted_joint':path.string()})
    total.positive()
    return total,components


def run(root,case,bits=160):
    return {'schema':SCHEMA,'claim':CLAIM,'case_id':case,'path_count':16,
        'paths':[certified_positive_path(root,case,a,b,s,e,bits) for a in (0,1) for b in (0,1) for s in (0,1) for e in (0,1)],
        'result_scope':'POINTWISE_ONE_NEWBORN_EPOCH_1_EXACT_REAL_SOURCE_DENSITY_ONLY',
        'count_TV_upgraded':False,'global_posterior_normalizer_proved':False,
        'original_B001_B068_tasks_new_full_acceptances':0}
