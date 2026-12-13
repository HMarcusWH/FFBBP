#!/usr/bin/env python3
"""Stand-alone exact reference for S8-E, no imports of FFBBP math.

The reference models correlation by enumerating common-U intervals and an
independent-correctness mixture. The production module instead computes its
closed-form joint correctness probabilities. Exact Fraction arithmetic checks
all 3x3 observable marks and all 81 two-epoch records of a tiny Markov model.
Passing does not establish any physical calibration or binary64 correctness.
"""
from fractions import Fraction as F
from itertools import product
import json,sys,math,argparse
from pathlib import Path

ALPHABET=(0,1,'M')
PARAM={'rho':F(1,2),'reference_report_if_correct':F(3,4),
       'reference_report_if_wrong':F(1,4),
       'witness_report_if_correct':F(4,5),
       'witness_report_if_wrong':F(1,5)}

def independent_pair(p_r,p_w):
    for cr,cw in product((False,True),repeat=2):
        yield cr,cw,(p_r if cr else 1-p_r)*(p_w if cw else 1-p_w)

def shared_uniform_pair(p_r,p_w):
    ends=sorted({F(0),p_r,p_w,F(1)})
    for lo,hi in zip(ends[:-1],ends[1:]):
        cr=(lo+hi)/2<p_r
        cw=(lo+hi)/2<p_w
        yield cr,cw,hi-lo

def report_factor(mark,actual,correct,if_correct,if_wrong):
    propensity=if_correct if correct else if_wrong
    if mark is None:return F(1)
    if mark=='M':return 1-propensity
    return propensity if mark==(actual if correct else 1-actual) else F(0)

def exact_pair(nominal,ref,wit,accuracy_ref,accuracy_wit,flip=F(2,5),p=PARAM):
    out=F(0)
    for actual in (0,1):
        pactual=(1-flip) if actual==nominal else flip
        for mixture_weight,generator in ((1-p['rho'],independent_pair),(p['rho'],shared_uniform_pair)):
            for cr,cw,pc in generator(accuracy_ref,accuracy_wit):
                out+=pactual*mixture_weight*pc*report_factor(
                     ref,actual,cr,p['reference_report_if_correct'],p['reference_report_if_wrong'])*\
                     report_factor(wit,actual,cw,p['witness_report_if_correct'],p['witness_report_if_wrong'])
    return out

# Independent 2-state gain Markov prior/transition, at most 2 epochs.
PRIOR=(F(2,5),F(3,5))
TRANS=((F(3,4),F(1,4)),(F(1,3),F(2,3)))
ACCURACY=(F(3,4),F(7,8))
WITNESS=F(4,5)

def forward(records):
    alpha=list(PRIOR)
    for idx,(ref,wit) in enumerate(records):
        if idx:alpha=[sum(alpha[k]*TRANS[k][j] for k in range(2)) for j in range(2)]
        alpha=[alpha[j]*exact_pair(0,ref,wit,ACCURACY[j],WITNESS) for j in range(2)]
    return sum(alpha)

def enumerated_histories(records):
    res=F(0)
    for hidden in product(range(2),repeat=len(records)):
        prob=PRIOR[hidden[0]]
        for t,(ref,wit) in enumerate(records):
            if t: prob*=TRANS[hidden[t-1]][hidden[t]]
            prob*=exact_pair(0,ref,wit,ACCURACY[hidden[t]],WITNESS)
        res+=prob
    return res

def run(*,compare_production=False):
    total=F(0)
    for x,y in product(ALPHABET,repeat=2):total+=exact_pair(0,x,y,F(3,4),WITNESS)
    assert total==1
    zero_flip=F(0)
    assert sum(exact_pair(0,x,y,F(3,4),WITNESS,zero_flip) for x,y in product(ALPHABET,repeat=2))==1
    assert exact_pair(0,None,None,F(3,4),WITNESS)==1
    checked=0;total_words=F(0)
    for first in product(ALPHABET,repeat=2):
        for second in product(ALPHABET,repeat=2):
            history=(first,second)
            a=forward(history);b=enumerated_histories(history)
            assert a==b,(history,a,b)
            checked+=1;total_words+=a
    assert total_words==1
    first_total=sum(forward([symbol]) for symbol in product(ALPHABET,repeat=2))
    assert first_total==1
    demo=exact_pair(0,0,0,F(3,4),WITNESS)
    independence=exact_pair(0,0,0,F(3,4),WITNESS,p={**PARAM,'rho':F(0)})
    assert demo!=independence
    # The exact total variation of 1-epoch *observation* models, not source truth.
    distance=sum(abs(exact_pair(0,x,y,F(3,4),WITNESS)-
                     exact_pair(0,x,y,F(3,4),WITNESS,p={**PARAM,'rho':F(0)}))
                  for x,y in product(ALPHABET,repeat=2))/2
    parity=[]
    if compare_production:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from ffbbp.e7_s8_e_joint_observation import pair_observation_probability,SelectionProfile
        gain=math.log(3)
        pp=SelectionProfile.from_dict({k:float(v) for k,v in PARAM.items()})
        for x,y in product(ALPHABET+(None,),repeat=2):
            # Production with S5 nominal corrupted state z=1 uses 2/5 flip.
            a=pair_observation_probability(0,x,y,gain,1,pp)
            b=exact_pair(0,x,y,F(3,4),F(47,50),F(2,5),PARAM)
            if abs(a-float(b))>=1e-12:raise AssertionError((x,y,a,b))
            parity.append(abs(a-float(b)))
    report={
      'schema':'FFBBP_E7_S8_E_INDEPENDENT_EXACT_REFERENCE_V1',
      'claim':'SOFT_ONLY',
      'arithmetic':'EXACT_FRACTION',
      'different_derivation':'COMMON_UNIFORM_INTERVAL_ENUMERATION_PLUS_EXPLICIT_HIDDEN_HISTORY',
      'one_epoch_normalization':'1',
      'one_epoch_ref_witness_joint_observation_00':str(demo),
      'one_epoch_independent_observation_00':str(independence),
      'one_epoch_tv_joint_vs_independent':str(distance),
      'two_epoch_full_observable_sequences':checked,
      'two_epoch_exact_history_matches_forward':checked,
      'two_epoch_probability_normalized':str(total_words),
      'max_original_source_float_vs_reference_discrepancy':max(parity) if parity else None,
      'parity_cases':len(parity),
      'source_authenticity':False,
      'independent_calibration_certified':False,
      'S5_temporal_full_law_exact_reference':False,
      'realworld_mechanism_detection_qualified':False,
      'E3G_qualification':False,
    }
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);parser.add_argument('--compare-production',action='store_true');args=parser.parse_args()
    r=run(compare_production=args.compare_production)
    Path(args.out).parent.mkdir(parents=True,exist_ok=True)
    Path(args.out).write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print('PASS',r['two_epoch_exact_history_matches_forward'],'two-epoch histories,',r['parity_cases'],'production parity cases, TV',r['one_epoch_tv_joint_vs_independent'])
