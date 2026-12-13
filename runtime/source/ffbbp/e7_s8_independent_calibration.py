"""E7-S8A: independent-known-stimulus calibration SUPPORT FALSIFICATION.

S8A adds a separate observation-only calibration-evidence input to the existing
S5/S6 decision pipeline. It neither learns sensor reliability from mechanism
labels nor modifies any previously frozen physical likelihood.

Strict limitation: self-declared independence/authenticity cannot be verified by
this software. An upper binomial confidence bound below the S5 minimum success
probability is evidence AGAINST the bounded S5 calibration support under stated
independent, known-true-stimulus, constant-within-block assumptions. Failure to
reject never establishes sensor accuracy, iid truth or physical field causality.
"""
from __future__ import annotations
import math
from scipy.stats import beta, binom
from .common import Refusal
from .e7_mechanism_reference import sha, sigmoid
from .e7_s5_reference_integrity import validate_s5, PROBE_GAINS, ENV_GAINS, compare_s5
from .e7_s6_selective_risk import CANDIDATES, decide

SCHEMA='FFBBP_E7_S8_A_KNOWN_STIMULUS_CALIBRATION_V1'
MODES=('SIMULATED_SEPARATE_KNOWN_STIMULUS','DECLARED_EXTERNAL_UNVERIFIED')
SENSORS=('physical_probe','environment_probe')
ALPHA=.05
MIN_TRIALS=1000
MAX_TRIALS=200000
# The minimum admitted S5 *logit gain* has success probability sigmoid(g)
# for EITHER actual binary stimulus, under the declared symmetric instrument.
Q_MIN={'physical_probe':sigmoid(min(PROBE_GAINS)),
       'environment_probe':sigmoid(min(ENV_GAINS))}


def upper_cp(k:int,n:int,alpha:float)->float:
    """Numerical one-sided binomial upper Clopper-Pearson limit; n=0 refuses.

    Applied per fixed sensor/epoch with Bonferroni alpha/(2*epochs).
    IID within that block + correct independent stimulus labels are premises,
    NOT facts established by validating this JSON envelope.
    """
    if type(n) is not int or type(k) is not int or not 1<=n<=MAX_TRIALS or not 0<=k<=n:
        raise Refusal('S8 invalid calibration successes/denominator')
    if type(alpha) not in (int,float) or not 0<float(alpha)<1 or not math.isfinite(alpha):
        raise Refusal('S8 invalid alpha')
    if k==n:return 1.
    upper=float(beta.ppf(1-float(alpha),k+1,n-k))
    if not math.isfinite(upper) or not 0<=upper<=1:raise Refusal('S8 CP upper numerical failure')
    # Validate beta quantile against its algebraically equal binomial lower tail,
    # with numerical tolerance; this is not a formal interval certificate.
    tail=float(binom.cdf(k,n,upper))
    if abs(tail-float(alpha))>2e-7:raise Refusal('S8 binomial-tail numerical check failed')
    return upper


def audit_calibration(records, evidence):
    rows,_,_=validate_s5(records)
    if evidence is None:
        return {'status':'ABSTAIN_NO_INDEPENDENT_CALIBRATION', 'claim':'SOFT_ONLY',
                'external_authenticity_certified':False,
                'sensor_in_support_certified':False,'blocks':[],
                'false_rejection_bound_applicable':False}
    if not isinstance(evidence,dict) or set(evidence)!={'schema','mode','observations_sha256',
                'calibration_source_id','observation_sensor_ids','design','blocks'}:
        raise Refusal('S8 strict calibration envelope required')
    if evidence['schema']!=SCHEMA or evidence['mode'] not in MODES:
        raise Refusal('S8 unsupported calibration evidence profile')
    if evidence['observations_sha256']!=sha(records):raise Refusal('S8 calibration/observation digest mismatch')
    source=evidence['calibration_source_id'];device=evidence['observation_sensor_ids'];design=evidence['design']
    if type(source) is not str or not source.strip() or not isinstance(device,dict) or set(device)!=set(SENSORS):
        raise Refusal('S8 invalid source and instrument roles')
    if any(type(device[s]) is not str or not device[s].strip() or device[s]==source for s in SENSORS):
        raise Refusal('S8 calibration source must differ from each measured instrument')
    if not isinstance(design,dict) or set(design)!={'known_true_stimulus_independently_declared',
                                  'fixed_trial_schedule','iid_within_epoch_blocks_declared',
                                  'constant_gain_within_epoch_block_declared','calibration_selection_known'}:
        raise Refusal('S8 declared calibration-design contract required')
    if not all(type(v) is bool for v in design.values()):raise Refusal('S8 calibration design booleans invalid')
    if not all(design.values()):
        return {'status':'ABSTAIN_UNSUPPORTED_CALIBRATION_ASSUMPTIONS','claim':'SOFT_ONLY',
                'external_authenticity_certified':False,'sensor_in_support_certified':False,
                'blocks':[],'false_rejection_bound_applicable':False}
    blocks=evidence['blocks']
    if not isinstance(blocks,list) or len(blocks)>2*len(rows):raise Refusal('S8 invalid block list/cap')
    seen=set();validated=[]
    for entry in blocks:
        if not isinstance(entry,dict) or set(entry)!={'epoch','sensor','correct','trials'}:
            raise Refusal('S8 strict calibration block schema')
        t,s,k,n=(entry['epoch'],entry['sensor'],entry['correct'],entry['trials'])
        if type(t) is not int or not 0<=t<len(rows) or s not in SENSORS or (t,s) in seen:
            raise Refusal('S8 invalid/duplicate sensor-time calibration block')
        if type(k) is not int or type(n) is not int or not 0<=k<=n<=MAX_TRIALS:
            raise Refusal('S8 invalid block counts')
        seen.add((t,s));validated.append((t,s,k,n))
    if len(seen)<2*len(rows):
        return {'status':'ABSTAIN_CALIBRATION_TIME_COVERAGE','claim':'SOFT_ONLY',
                'epochs':len(rows),'expected_blocks':2*len(rows),'supplied_blocks':len(seen),
                'external_authenticity_certified':False,'sensor_in_support_certified':False,
                'blocks':[],'false_rejection_bound_applicable':False}
    if any(n<MIN_TRIALS for _,_,_,n in validated):
        return {'status':'ABSTAIN_CALIBRATION_SAMPLE_TOO_SMALL','claim':'SOFT_ONLY',
                'epochs':len(rows),'minimum_trials_per_block':MIN_TRIALS,
                'external_authenticity_certified':False,'sensor_in_support_certified':False,
                'blocks':[],'false_rejection_bound_applicable':False}
    alpha=ALPHA/(2*len(rows))
    results=[]
    for t,s,k,n in sorted(validated):
        ub=upper_cp(k,n,alpha)
        results.append({'epoch':t,'sensor':s,'correct':k,'trials':n,
                        'correct_fraction':k/n,'cp_upper':ub,'s5_minimum_success':Q_MIN[s],
                        'below_support_evidence':ub<Q_MIN[s]})
    rejected=[{'epoch':r['epoch'],'sensor':r['sensor']} for r in results if r['below_support_evidence']]
    return {'status':'ABSTAIN_BELOW_SUPPORTED_CALIBRATION' if rejected else 'NOT_REJECTED_CONDITIONAL',
            'claim':'SOFT_ONLY','epochs':len(rows),'blocks':results,
            'out_of_support_blocks':rejected,'cp_familywise_nominal_alpha':ALPHA,
            'per_block_alpha':alpha,
            'conditional_independent_known_true_labels_constant_gain':True,
            'external_authenticity_certified':False, 'sensor_in_support_certified':False,
            'passing_does_not_certify_correct_gain':True,
            'nonrejection_is_not_evidence_of_detector_sensitivity':True,
            'false_rejection_bound_applicable_only_if_declared_assumptions_true':True,
            'source_mode':evidence['mode']}


def compare_s8(records,evidence,*,candidate_id='BASE_80'):
    """Apply independent calibration refusal AFTER unchanged S5 inference.

    The underlying physical posterior is never changed by calibration-support
    counts. In real environments the authenticity declarations still require a
    trusted external evidence custodian; this software does not provide one.
    """
    matching=[x for x in CANDIDATES if x['id']==candidate_id]
    if len(matching)!=1:raise Refusal('S8 candidate outside frozen S6 policy family')
    posterior=compare_s5(records)
    calibration=audit_calibration(records,evidence)
    original=decide(posterior['physical_field_class_probability'],posterior['reference_guard'],matching[0])
    if calibration['status']!='NOT_REJECTED_CONDITIONAL':final=calibration['status']
    else:final=original
    return {'status':'E7_S8_A_SEPARATE_CALIBRATION_SUPPORT_FALSIFIER',
            'claim':'SOFT_ONLY','observation_digest':posterior['observation_digest'],
            'physical_field_class_probability':posterior['physical_field_class_probability'],
            'reference_guard':posterior['reference_guard'],
            'candidate_id':candidate_id,'unmodified_s6_decision':original,
            's8_conditional_decision':final,'calibration':calibration,
            'no_real_sensor_certification':True,
            'cannot_conclude_field_absence_from_non_rejection':True,
            'no_external_sensor_truth_or_actor_identification':True,
            'E3G_Gaussian_mechanism_claim':'NOT_QUALIFIED'}
