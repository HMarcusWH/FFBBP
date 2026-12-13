"""E7-S6 selective-risk audit of frozen S5 mechanisms.

A finite policy family is SELECT-trained with simultaneous binomial bounds.
Only a risk claim *conditional on IID exchangeable in-model SELECT data*
can follow. OOD robustness and positive detection are separately measured.
No hidden generator or model-truth import, no new physical HMM claim.
"""
from __future__ import annotations
import json
import math
from pathlib import Path
from scipy.stats import beta, binom
from .common import Refusal
from .e7_s5_reference_integrity import compare_s5

POSITIVE = frozenset(('physical_field','field_plus_interaction'))
THRESHOLDS = (0.80,0.85,0.90,0.95)
GUARDS = ('BASE','STRICT')
CANDIDATES = tuple({'id': f'{g}_{round(t*100)}', 'guard':g,'threshold':t}
                   for g in GUARDS for t in THRESHOLDS)
# A fixed 8-policy simultaneous one-sided 90% confidence construction.
ALPHA = 0.10
TARGET_ERROR = 0.20
MIN_SELECT_COVERAGE = 0.20
MIN_SELECTED = 30


def upper_cp(k: int, n: int, alpha: float) -> float:
    """One-sided Clopper-Pearson upper bound at confidence (1-alpha).

    P_p(X<=k)=alpha at upper bound for k<n. n=0 gives 1.
    This is for IID Bernoulli selected-case errors, not clustered/shifted data.
    """
    if type(k) is not int or type(n) is not int or not 0<=k<=n:
        raise Refusal('S6 invalid risk count')
    if type(alpha) is not float or not 0<alpha<1 or not math.isfinite(alpha):
        raise Refusal('S6 invalid confidence')
    if n==0 or k==n:return 1.0
    value=float(beta.ppf(1-alpha,k+1,n-k))
    if not 0<=value<=1 or not math.isfinite(value):raise Refusal('S6 invalid CP upper')
    return value


def _guard_pass(reference: dict, mode: str) -> bool:
    if not isinstance(reference,dict) or reference.get('status')!='NOT_REJECTED_FINITE_REFERENCE_MODEL':return False
    if mode=='BASE':return True
    if mode!='STRICT':raise Refusal('S6 guard unknown')
    try:
        c=float(reference['reference_only_last_corrupt_probability'])
        boundary=max(float(reference['reference_only_last_minimum_probe_gain_probability']),
                     float(reference['reference_only_last_minimum_environment_gain_probability']))
        refs=reference['reference_marks_per_instrument']
        wits=reference['independent_witness_marks_per_instrument']
    except (KeyError,ValueError,TypeError) as exc:raise Refusal('S6 missing reference diagnostics') from exc
    if not all(math.isfinite(x) for x in (c,boundary)) or not 0<=c<=1 or not 0<=boundary<=1:
        raise Refusal('S6 invalid reference diagnostics')
    return c<=0.20 and boundary<=0.75 and min(refs)>=12 and min(wits)>=12


def decide(p: float, reference: dict, candidate: dict) -> str:
    if not isinstance(candidate,dict) or set(candidate)!={'id','guard','threshold'} or candidate not in CANDIDATES:
        raise Refusal('S6 candidate outside predeclared family')
    if type(p) not in (int,float) or not math.isfinite(p) or not 0<=p<=1:
        raise Refusal('S6 invalid class posterior')
    if not _guard_pass(reference,candidate['guard']):return 'ABSTAIN_CALIBRATION_OR_REFERENCE'
    threshold=candidate['threshold']
    if p>=threshold:return 'DETECT_FIELD'
    if p<=1-threshold:return 'NO_STRONG_FIELD_EVIDENCE'
    return 'ABSTAIN_MECHANISM_UNCERTAINTY'


def features(observations):
    """Inference-only: mechanism label and sensor truth unavailable."""
    posterior=compare_s5(observations)
    return {'physical_field_probability':posterior['physical_field_class_probability'],
            'reference_guard':posterior['reference_guard'],
            'observation_digest':posterior['observation_digest'],
            'model_alias_attribution':posterior['equivalent_alias_attribution'],
            'claim':'SOFT_ONLY'}


def metrics(rows: list, candidate: dict):
    """Rows from oracle-only scoring; no hidden source in inference API."""
    if not isinstance(rows,list) or len(rows)==0:raise Refusal('S6 empty scoring rows')
    n=len(rows); npos=sum(int(r['positive']) for r in rows)
    decisions=[decide(r['physical_field_probability'],r['reference_guard'],candidate) for r in rows]
    covered=[(r,d) for r,d in zip(rows,decisions) if d in ('DETECT_FIELD','NO_STRONG_FIELD_EVIDENCE')]
    ncovered=len(covered)
    errors=sum((d=='DETECT_FIELD')!=bool(r['positive']) for r,d in covered)
    tp=sum(bool(r['positive']) and d=='DETECT_FIELD' for r,d in zip(rows,decisions))
    fp=sum((not bool(r['positive'])) and d=='DETECT_FIELD' for r,d in zip(rows,decisions))
    return {'total':n,'positive_total':npos,'negative_total':n-npos,
            'definite':ncovered,'errors_among_definite':errors,
            'coverage':ncovered/n, 'selective_error':errors/ncovered if ncovered else None,
            'tp':tp,'fp':fp,'sensitivity':tp/npos if npos else None,
            'false_positive_rate':fp/(n-npos) if n>npos else None,
            'positive_abstentions':sum(bool(r['positive']) and d.startswith('ABSTAIN') for r,d in zip(rows,decisions)),
            'negative_abstentions':sum(not bool(r['positive']) and d.startswith('ABSTAIN') for r,d in zip(rows,decisions)),
            'decision_counts':{key:decisions.count(key) for key in sorted(set(decisions))},
            'mean_Brier':math.fsum((r['physical_field_probability']-int(bool(r['positive'])))**2 for r in rows)/n}


def select_policy(rows: list):
    """Predeclared finite-family selection with Bonferroni-adjusted CP risk.

    Simultaneous in-model (1-alpha) upper risk coverage holds under IID
    SELECT examples for the fixed candidate rules; no shift guarantee.
    A candidate must meet minimum coverage and count, else abstain-all.
    """
    evaluated=[]
    for candidate in CANDIDATES:
        m=metrics(rows,candidate)
        upper=upper_cp(m['errors_among_definite'],m['definite'],float(ALPHA/len(CANDIDATES)))
        eligible=bool(upper<=TARGET_ERROR and m['coverage']>=MIN_SELECT_COVERAGE
                      and m['definite']>=MIN_SELECTED)
        evaluated.append({'candidate':candidate,'metrics':m,'simultaneous_upper_error':upper,
                          'admissible':eligible})
    eligible=[x for x in evaluated if x['admissible']]
    selected=sorted(eligible,key=lambda x:(-x['metrics']['coverage'],x['simultaneous_upper_error'],x['candidate']['id']))[0]['candidate'] if eligible else None
    return {'selected':selected,'candidate_results':evaluated,
            'status':'POLICY_SELECTED' if selected else 'ABSTAIN_ALL_NO_ADMISSIBLE_POLICY',
            'per_candidate_alpha':ALPHA/len(CANDIDATES),
            'simultaneous_confidence':1-ALPHA,
            'target_selected_risk':TARGET_ERROR,
            'minimum_development_coverage':MIN_SELECT_COVERAGE,
            'minimum_selected_count':MIN_SELECTED,
            'IID_same_environment_required':True,
            'selection_does_not_certify_sensitivity':True,
            'OOD_distribution_shift_breaks_risk_claim':True,
            'finite_sample_local_synthetic_not_external_calibration':True}


def audit_features(rows, selected):
    if selected is None:
        return {'status':'ABSTAIN_ALL_NO_ADMISSIBLE_POLICY',
                'metrics':{'total':len(rows),'definite':0,'coverage':0.0},
                'claim':'SOFT_ONLY'}
    return {'status':'E7_S6_SELECTIVE_AUDIT', 'selected':selected,
            'metrics':metrics(rows,selected),
            'claim':'SOFT_ONLY','no_automatic_transfer_of_SELECT_bound_to_OOD':True}


def main(argv=None):
    import argparse
    from .e7_mechanism_reference import canonical
    p=argparse.ArgumentParser(description='Observation-only S6 finite selective decisions')
    p.add_argument('--observations-json',required=True)
    p.add_argument('--candidate-id',required=True,choices=[x['id'] for x in CANDIDATES])
    p.add_argument('--out',required=True)
    args=p.parse_args(argv)
    candidate=next(c for c in CANDIDATES if c['id']==args.candidate_id)
    obj=json.loads(Path(args.observations_json).read_text())
    if not isinstance(obj,list):raise Refusal('S6 expects observation epoch list only')
    feats=features(obj)
    feats['decision']=decide(feats['physical_field_probability'],feats['reference_guard'],candidate)
    feats['candidate']=candidate
    Path(args.out).write_text(canonical(feats)+'\n',encoding='utf-8')
    return 0

if __name__=='__main__':
    raise SystemExit(main())
