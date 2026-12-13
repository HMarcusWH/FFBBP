#!/usr/bin/env python3
"""Source-INDEPENDENT exact Fraction witness for the bounded S8-F subprofile.

Different construction from production interval arithmetic:
- exact single parameter points only;
- correctness probabilities by enumerated independent Bernoulli OR shared U cells;
- two-epoch likelihood by enumerating full hidden paths.
This verifies sample points inside the global interval certificates but does NOT
by itself certify the continuum enclosure, which follows from the nonnegative
interval arithmetic proof in the separate S8-F document.
"""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import argparse,json,hashlib

PRIOR=(F(2,5),F(3,5))
T=((F(3,4),F(1,4)),(F(1,3),F(2,3)))
GAIN={'A':(F(3,4),F(7,8)),'B':(F(5,8),F(3,4))}
W=F(4,5);Q=F(2,5)
PARAMS=('rho','reference_report_if_correct','reference_report_if_wrong',
        'witness_report_if_correct','witness_report_if_wrong')

def exact_single(nominal,r,w,ref_accuracy,p):
    total=F(0)
    for true_standard in (0,1):
        flip=Q if true_standard!=nominal else 1-Q
        # Independent accuracy flags, enumerated separately from common-U.
        for shared in (False,True):
            mix=p['rho'] if shared else 1-p['rho']
            if shared:
                knots=sorted(set((F(0),ref_accuracy,W,F(1))))
                masses=[]
                for lo,hi in zip(knots[:-1],knots[1:]):
                    center=(lo+hi)/2
                    masses.append((center<ref_accuracy,center<W,hi-lo))
            else:
                masses=[(cr,cw,(ref_accuracy if cr else 1-ref_accuracy)*(W if cw else 1-W))
                        for cr,cw in product((False,True),repeat=2)]
            for cr,cw,mass in masses:
                factor=F(1)
                for mark,correct,good,bad in (
                        (r,cr,p['reference_report_if_correct'],p['reference_report_if_wrong']),
                        (w,cw,p['witness_report_if_correct'],p['witness_report_if_wrong'])):
                    if mark is None:continue
                    propensity=good if correct else bad
                    if mark=='M':factor*=1-propensity
                    elif mark==(true_standard if correct else 1-true_standard):factor*=propensity
                    else:factor=F(0);break
                total+=flip*mix*mass*factor
    return total

def path_likelihood(epochs,p,model):
    out=F(0)
    for history in product((0,1),repeat=len(epochs)):
        prob=PRIOR[history[0]]
        for idx,ep in enumerate(epochs):
            if idx:prob*=T[history[idx-1]][history[idx]]
            for pair in ep['pairs']:
                prob*=exact_single(pair['nominal'],pair['reference'],pair['witness'],GAIN[model][history[idx]],p)
        out+=prob
    return out

def evaluate(report,input_scenario):
    bounds={k:tuple(F(s) for s in input_scenario['parameter_box'][k]) for k in PARAMS}
    arr=[]
    for k in PARAMS:
        lo,hi=bounds[k]
        arr.append((lo,(lo+hi)/2,hi))
    tested=0; largest_gap=F(0)
    for setting in product(*arr):
        p=dict(zip(PARAMS,setting))
        a=path_likelihood(input_scenario['epochs'],p,'A')
        b=path_likelihood(input_scenario['epochs'],p,'B')
        la,ua=(F(x) for x in report['A_evidence_interval'])
        lb,ub=(F(x) for x in report['B_evidence_interval'])
        assert la<=a<=ua,(p,'A',a,la,ua)
        assert lb<=b<=ub,(p,'B',b,lb,ub)
        if a+b:
            lp,up=(F(x) for x in report['equal_prior_A_conditional_posterior_interval'])
            assert lp<=a/(a+b)<=up,(p,'posterior')
        tested+=1
    # Full four-pair normalization is 3^(8) per epoch and too large to
    # enumerate; check the independent ONE-pair normalized marginal instead.
    p=dict(zip(PARAMS,(F(1,2),F(3,4),F(1,4),F(4,5),F(1,5))))
    alphabet=(0,1,'M')
    for r,w in product(alphabet,repeat=2):
        assert exact_single(0,r,w,F(3,4),p)>=0
    assert sum(exact_single(0,r,w,F(3,4),p) for r,w in product(alphabet,repeat=2))==1
    # Observable rho alias for witness UNSCHEDULED: rho cancels exactly via
    # witness correctness marginalization, including nonignorable reference M.
    for ref_accuracy in (F(3,4),F(7,8)):
        for ref in (0,1,'M'):
            for nominal in (0,1):
                l=exact_single(nominal,ref,None,ref_accuracy,{**p,'rho':F(0)})
                h=exact_single(nominal,ref,None,ref_accuracy,{**p,'rho':F(1)})
                assert l==h
    # Full 2-epoch 81-word history, checked against INDEPENDENT forward DP.
    def forward(epochs,profile):
        alpha=list(PRIOR)
        for epoch,ep in enumerate(epochs):
            if epoch:alpha=[sum(alpha[k]*T[k][j] for k in (0,1)) for j in (0,1)]
            alpha=[alpha[j]*__import__('functools').reduce(
                lambda q,pair:q*exact_single(pair['nominal'],pair['reference'],pair['witness'],GAIN['A'][j],profile),
                ep['pairs'],F(1)) for j in (0,1)]
        return sum(alpha)
    words=0; rho_alias_records=0
    for first,second in product(product(alphabet,repeat=2),repeat=2):
        epochs=[]
        for j,mark in enumerate((first,second)):
            pairs=[{'nominal':k%2,'reference':None,'witness':None} for k in range(4)]
            pairs[0]['reference'],pairs[0]['witness']=mark
            epochs.append({'epoch':j,'pairs':pairs})
        a=path_likelihood(epochs,p,'A');b=forward(epochs,p)
        assert a==b,(epochs,a,b)
        words+=1
    assert words==81
    for first,second in product(alphabet,repeat=2):
        epochs=[]
        for j,mark in enumerate((first,second)):
            pairs=[{'nominal':k%2,'reference':None,'witness':None} for k in range(4)]
            pairs[0]['reference']=mark
            epochs.append({'epoch':j,'pairs':pairs})
        a=path_likelihood(epochs,{**p,'rho':F(0)},'A')
        b=path_likelihood(epochs,{**p,'rho':F(1)},'A')
        assert a==b
        rho_alias_records+=1
    assert rho_alias_records==9
    return {'schema':'FFBBP_E7_S8_F_SEPARATE_EXACT_FRACTION_POINT_REFERENCE_V1',
        'claim':'SOFT_ONLY','sampled_box_profiles_checked':tested,
        'reference_independent_of_FFBBP_imports':True,
        'one_pair_normalized':True,'rho_nonidentifiability_if_witness_never_scheduled':True,
        'two_epoch_point_word_diagnostics':words,'two_epoch_rho_alias_reference_only_histories':rho_alias_records,
        'continuum_proof_is_separate_nonnegative_interval_extension':True,
        'physical_sensor_authenticity':False,'field_detection_or_E3G_qualification':False}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--scenario',required=True);parser.add_argument('--report',required=True)
    parser.add_argument('--out',required=True)
    args=parser.parse_args()
    sc=json.loads(Path(args.scenario).read_text());rp=json.loads(Path(args.report).read_text())
    res=evaluate(rp,sc)
    dest=Path(args.out);dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(res,indent=2,sort_keys=True)+'\n')
    print('PASS',res['sampled_box_profiles_checked'],'exact independently enumerated parameter points')
if __name__=='__main__':main()
