"""E7-S3: finite **global** nuisance-calibration integration for E7-S2 observations.

Scope: purely synthetic exact finite-model inference, no E3/G causal transfer.
A calibration pair is sampled ONCE per world, not once per epoch.
No simulator/oracle import in this module. Model bank and source inputs are fixed.
"""
from __future__ import annotations
import math
from .common import Refusal
from .e7_mechanism_reference import FAMILIES, default_bank, sha
from .e7_s2_probe import model_log_evidence, validate_s2, MEASURE_S2

# Declared finite support for *persistent per-world* reliability parameters.
PROBE_GAINS = (1.10, 1.80, 2.65)
ENV_GAINS = (0.65, 1.20, 1.80)
PROBE_PRIOR = (0.30, 0.35, 0.35)
ENV_PRIOR = (0.30, 0.35, 0.35)
S3_MEASURE = 'E7_S3_S2_BINARY_CHANNELS_WITH_GLOBAL_CALIBRATION_MIXTURE_V1'
THRESHOLD = 0.85
MIN_CALIBRATION_CLASS_PROB = 0.50


def _logsumexp(xs):
    mx=max(xs)
    if not math.isfinite(mx):raise Refusal('bad global calibration normalizer')
    return mx+math.log(math.fsum(math.exp(x-mx) for x in xs))


def calibration_grid(probe_gains=PROBE_GAINS, env_gains=ENV_GAINS,
                     probe_prior=PROBE_PRIOR, env_prior=ENV_PRIOR):
    def validate(gains, weights, role):
        if not isinstance(gains,(tuple,list)) or not 1<=len(gains)<=4 or len(weights)!=len(gains):
            raise Refusal('bad S3 '+role+' calibration support')
        if any(type(g) not in (float,int) or not math.isfinite(g) or not 0<=g<=6 for g in gains):
            raise Refusal('invalid S3 gain')
        if list(gains)!=sorted(set(gains)):
            raise Refusal('S3 calibration grid not strictly sorted or contains duplicate values')
        if any(type(p) not in (float,int) or not math.isfinite(p) or p<=0 for p in weights):
            raise Refusal('invalid S3 calibration probability')
        if abs(math.fsum(weights)-1)>1e-12:
            raise Refusal('S3 calibration prior not normalized')
    validate(probe_gains,probe_prior,'physical');validate(env_gains,env_prior,'environment')
    if len(probe_gains)*len(env_gains)>16:raise Refusal('S3 calibration integration budget exceeded')
    return tuple((float(pg),float(eg),float(pw*ew)) for pg,pw in zip(probe_gains,probe_prior)
                 for eg,ew in zip(env_gains,env_prior))


def compare_s3(observations, *, holdout_start=None,
               probe_gains=PROBE_GAINS,env_gains=ENV_GAINS,
               probe_prior=PROBE_PRIOR, env_prior=ENV_PRIOR,
               threshold=THRESHOLD, min_calibration_class_prob=MIN_CALIBRATION_CLASS_PROB):
    rows=validate_s2(observations)
    if type(threshold) not in (float,int) or not 0<threshold<1:
        raise Refusal('invalid frozen field detection threshold')
    if type(min_calibration_class_prob) not in (float,int) or not 0<=min_calibration_class_prob<=1:
        raise Refusal('invalid frozen conditional calibration gate')
    if holdout_start is not None and (type(holdout_start) is not int or not 1<=holdout_start<len(rows)):
        raise Refusal('S3 heldout point outside temporal source range')
    grid=calibration_grid(probe_gains,env_gains,probe_prior,env_prior)
    bank=default_bank()
    logs_by_model=[];all_component_logs=[]
    per_gain_field_numer=[[] for _ in grid]
    per_gain_total=[[] for _ in grid]
    prefix_component_logs=[]
    for mi,m in enumerate(bank):
        model_logs=[]
        for gi,(pg,eg,pw) in enumerate(grid):
            evidence=model_log_evidence(m,observations,pg,eg)
            logjoint=math.log(pw)+evidence
            model_logs.append(logjoint)
            all_component_logs.append(math.log(1/len(bank))+logjoint)
            per_gain_total[gi].append(math.log(1/len(bank))+evidence)
            if mi in (1,4):per_gain_field_numer[gi].append(math.log(1/len(bank))+evidence)
            if holdout_start is not None:
                pre=model_log_evidence(m,observations[:holdout_start],pg,eg)
                prefix_component_logs.append(math.log(1/len(bank))+math.log(pw)+pre)
        logs_by_model.append(_logsumexp(model_logs))
    z=_logsumexp(all_component_logs)
    posterior=[math.exp(math.log(1/7)+logv-z) for logv in logs_by_model]
    if abs(math.fsum(posterior)-1)>5e-12:raise Refusal('S3 posterior nonnormalized')
    if abs(logs_by_model[5]-logs_by_model[6])>1e-12:
        raise Refusal('E7-S3 alias equivalence violated')
    pfield=posterior[1]+posterior[4]
    pbygain=[math.exp(_logsumexp(field)-_logsumexp(total)) for field,total in zip(per_gain_field_numer,per_gain_total)]
    lower=min(pbygain);upper=max(pbygain)
    # Strong claim guarded by global prior mixture AND every admitted gain scenario.
    if pfield>=threshold and lower>=min_calibration_class_prob:
        decision='DETECT_FIELD_WITHIN_FINITE_MODEL'
    elif pfield>=threshold:
        decision='ABSTAIN_CALIBRATION_SENSITIVE'
    elif pfield<=1-threshold:
        decision='NO_STRONG_FIELD_EVIDENCE'
    else:
        decision='ABSTAIN_INSUFFICIENT_DISCRIMINATION'
    calibration_posterior=[]
    for gi,(pg,eg,pw) in enumerate(grid):
        logv=math.log(pw)+_logsumexp(per_gain_total[gi])
        calibration_posterior.append({'probe_gain':pg,'environment_gain':eg,'probability':math.exp(logv-z)})
    if abs(math.fsum(x['probability'] for x in calibration_posterior)-1)>5e-12:
        raise Refusal('S3 global gain posterior nonnormalized')
    alias=posterior[5]+posterior[6]
    out={
      'status':'E7_S3_GLOBAL_UNCERTAIN_CALIBRATION_MODEL_BANK',
      'claim':'SOFT_ONLY','reference_measure':S3_MEASURE,
      'source_reference_measure':MEASURE_S2,
      'observation_digest':sha(observations),
      'bank_digest':sha([m.to_dict() for m in bank]),
      'prior_marginal_is_global_not_epochwise':True,
      'calibration_grid':list(calibration_posterior),
      'model_log_marginal_evidence':dict(zip(FAMILIES,logs_by_model)),
      'model_posterior':dict(zip(FAMILIES,posterior)),
      'physical_field_class_probability':pfield,
      'calibration_conditional_class_probability_range':[lower,upper],
      'calibration_conditional_class_probability':[{'probe_gain':pg,'environment_gain':eg,'probability':v}
                  for (pg,eg,_),v in zip(grid,pbygain)],
      'field_threshold':float(threshold),
      'conditional_min_threshold':float(min_calibration_class_prob),
      'selective_decision':decision,
      'equivalent_alias_union_probability':alias,
      'equivalent_alias_conditional':[posterior[5]/alias,posterior[6]/alias],
      'equivalent_alias_attribution':'NOT_IDENTIFIABLE',
      'sensor_reliability_is_not_externally_calibrated':True,
      'unqualified_E3G_and_real_domain':True,
    }
    if holdout_start is not None:
        out['heldout_mixture_log_score']=z-_logsumexp(prefix_component_logs)
        # The independent-only baseline is the SAME calibration-marginalized null law.
        m=bank[0]
        null_pre=_logsumexp([math.log(pw)+model_log_evidence(m,observations[:holdout_start],pg,eg)
                            for pg,eg,pw in grid])
        out['heldout_null_log_score']=logs_by_model[0]-null_pre
        out['holdout_start']=holdout_start
    return out
