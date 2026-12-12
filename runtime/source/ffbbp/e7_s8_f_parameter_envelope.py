"""E7-S8-F — exact rational *bounded miniature* uncertainty envelopes.

This is deliberately NOT an S5 source-float or real physical calibration
certificate. The reference uses a two-state gain HMM, a shared uncertainty
box for the five S8-E selection parameters, and up to four scheduled/unscheduled
reference/witness pairs per epoch. Exact interval extension rigorously encloses
all likelihoods within the box, despite repeated parameter reuse. Optional
box subdivision can sharpen, never weaken, those bounds.

The existing S5/S6 and S8-A..E likelihoods/gates are not modified. Output
always abstains; robust likelihood ordering means only ordering between the
TWO SPECIFIED mathematical miniature rivals, not field identification.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import hashlib,json,re
from .common import Refusal

SCHEMA='FFBBP_E7_S8_F_EXACT_RATIONAL_TWO_GAIN_PARAMETER_ENVELOPE_V1'
PARAM_KEYS=('rho','reference_report_if_correct','reference_report_if_wrong',
            'witness_report_if_correct','witness_report_if_wrong')
SENSORS=('physical_probe','environment_probe')
ALPHABET=(0,1,'M',None)
# An independent rational SMALL-WORLD model, not S5's 18-state nuisance law.
PRIOR=(F(2,5),F(3,5))
TRANS=((F(3,4),F(1,4)),(F(1,3),F(2,3)))
ACC={'RATIONAL_GAIN_A':(F(3,4),F(7,8)),
     'RATIONAL_GAIN_B':(F(5,8),F(3,4))}
WITNESS=F(4,5)
FLIP=F(2,5)


def _fraction(obj):
    if type(obj) is int:return F(obj)
    if type(obj) is not str or not re.fullmatch(r'(?:0|[1-9]\d*)(?:/([1-9]\d*)|\.\d+)?',obj):
        raise Refusal('S8F parameters must be nonnegative exact rational or decimal STRINGS')
    try:return F(obj)
    except (ValueError,ZeroDivisionError):raise Refusal('S8F invalid rational input')

@dataclass(frozen=True)
class Interval:
    lo:F
    hi:F
    def __post_init__(self):
        if not isinstance(self.lo,F) or not isinstance(self.hi,F) or self.lo<0 or self.hi<self.lo:
            raise Refusal('S8F invalid nonnegative interval')
    def __add__(self,other):return Interval(self.lo+other.lo,self.hi+other.hi)
    def __mul__(self,other):
        # ALL mass terms in this construction are nonnegative.
        return Interval(self.lo*other.lo,self.hi*other.hi)
    @staticmethod
    def at(x):return Interval(x,x)
    def as_list(self):return [str(self.lo),str(self.hi)]

ZERO=Interval.at(F(0));ONE=Interval.at(F(1))


def parse_box(obj):
    if type(obj) is not dict or set(obj)!=set(PARAM_KEYS):
        raise Refusal('S8F exactly five selection/correlation envelopes required')
    box={}
    for k in PARAM_KEYS:
        v=obj[k]
        if type(v) not in (list,tuple) or len(v)!=2:
            raise Refusal('S8F each parameter must have exact [lower,upper] bounds')
        a,b=(_fraction(t) for t in v)
        if b>1 or a>b:raise Refusal('S8F probability box outside [0,1]')
        box[k]=Interval(a,b)
    return box


def parse_epochs(epochs):
    if type(epochs) is not list or not 1<=len(epochs)<=4:
        raise Refusal('S8F bounded miniature requires 1..4 epochs')
    result=[]
    for idx,item in enumerate(epochs):
        if type(item) is not dict or set(item)!={'epoch','pairs'} or item['epoch']!=idx:
            raise Refusal('S8F exact consecutive epoch and pairs fields required')
        if type(item['pairs']) is not list or len(item['pairs'])!=4:
            raise Refusal('S8F exactly four nominal standard pairs each epoch')
        pairs=[]
        for j,v in enumerate(item['pairs']):
            sensor=SENSORS[j//2];nominal=j%2
            if type(v) is not dict or set(v)!={'sensor','nominal','reference','witness'} or \
               v['sensor']!=sensor or type(v['nominal']) is not int or v['nominal']!=nominal:
                raise Refusal('S8F wrong pair order/role/nominal or unexpected oracle field')
            r,w=v['reference'],v['witness']
            if not (r is None or r=='M' or (type(r) is int and r in (0,1))) or \
               not (w is None or w=='M' or (type(w) is int and w in (0,1))):
                raise Refusal('S8F unexpected mark: scheduled missing M vs unscheduled null')
            pairs.append((nominal,r,w))
        result.append(tuple(pairs))
    return tuple(result)


def _joint_mass(p,w,rho,cr,cw):
    # rho is exact F; same marginals at all rho and nonnegative.
    indep=(p if cr else 1-p)*(w if cw else 1-w)
    shared={ (True,True):min(p,w), (True,False):max(F(0),p-w),
             (False,True):max(F(0),w-p), (False,False):1-max(p,w)}[cr,cw]
    return (1-rho)*indep+rho*shared


def _report_interval(mark,actual,correct,c,w):
    if mark is None:return ONE
    rate=c if correct else w
    if mark=='M':return Interval(1-rate.hi,1-rate.lo)
    if mark==(actual if correct else 1-actual):return rate
    return ZERO


def pair_enclosure(nominal,ref,wit,accuracy_ref,box):
    rho=box['rho'];output=ZERO
    for actual in (0,1):
        pa=(1-FLIP) if nominal==actual else FLIP
        for cr,cw in product((False,True),repeat=2):
            a=_joint_mass(accuracy_ref,WITNESS,rho.lo,cr,cw)
            b=_joint_mass(accuracy_ref,WITNESS,rho.hi,cr,cw)
            mass=Interval(min(a,b),max(a,b))
            r=_report_interval(ref,actual,cr,box['reference_report_if_correct'],box['reference_report_if_wrong'])
            w=_report_interval(wit,actual,cw,box['witness_report_if_correct'],box['witness_report_if_wrong'])
            output=output + Interval.at(pa)*mass*r*w
    return Interval(output.lo,min(output.hi,F(1)))


def evidence_interval(epochs,box,model):
    acc=ACC[model];alpha=[Interval.at(PRIOR[i]) for i in range(2)]
    for t,ep in enumerate(epochs):
        if t:
            alpha=[sum_interval([alpha[k]*Interval.at(TRANS[k][j]) for k in range(2)]) for j in range(2)]
        alpha=[alpha[j]*product_interval(pair_enclosure(*pair,acc[j],box) for pair in ep) for j in range(2)]
    return sum_interval(alpha)


def sum_interval(values):
    out=ZERO
    for v in values:out=out+v
    return out


def product_interval(values):
    out=ONE
    for v in values:out=out*v
    return out


def posterior_interval(a,b):
    # Relative equal-prior probability of RATIONAL_GAIN_A, with safe zero cases.
    lo = a.lo/(a.lo+b.hi) if a.lo+b.hi>0 else F(0)
    hi = a.hi/(a.hi+b.lo) if a.hi+b.lo>0 else F(1)
    return Interval(lo,hi)


def leaf_certificate(epochs,box):
    a=evidence_interval(epochs,box,'RATIONAL_GAIN_A')
    b=evidence_interval(epochs,box,'RATIONAL_GAIN_B')
    return a,b,posterior_interval(a,b)


def _split_box(box):
    k=max(PARAM_KEYS,key=lambda n:box[n].hi-box[n].lo)
    if box[k].lo==box[k].hi:return None
    mid=(box[k].lo+box[k].hi)/2
    left=dict(box);right=dict(box)
    left[k]=Interval(box[k].lo,mid);right[k]=Interval(mid,box[k].hi)
    return left,right


def certificate(epochs,box,max_leaves=1):
    # Partition covers the WHOLE box. At every leaf the emission interval is
    # a proper superset despite repeated params, so union is a global enclosure.
    if type(max_leaves) is not int or not 1<=max_leaves<=64:
        raise Refusal('S8F leaf budget must be 1..64')
    leaves=[box]
    while len(leaves)<max_leaves:
        widths=[max(v.hi-v.lo for v in leaf.values()) for leaf in leaves]
        best=max(range(len(leaves)),key=lambda i:widths[i])
        if widths[best]==0:break
        halves=_split_box(leaves.pop(best));assert halves is not None
        leaves.extend(halves)
    estimates=[leaf_certificate(epochs,leaf) for leaf in leaves]
    a=Interval(min(t[0].lo for t in estimates),max(t[0].hi for t in estimates))
    b=Interval(min(t[1].lo for t in estimates),max(t[1].hi for t in estimates))
    # Union of leaf conditional posteriors is usually tighter than global ratio.
    post=Interval(min(t[2].lo for t in estimates),max(t[2].hi for t in estimates))
    if a.lo>b.hi: order='A_GREATER_THAN_B_FOR_ALL_ADMISSIBLE_PARAMETERS'
    elif b.lo>a.hi:order='B_GREATER_THAN_A_FOR_ALL_ADMISSIBLE_PARAMETERS'
    else:order='NOT_CERTIFIED'
    return {'enclosure_evidence_A':a,'enclosure_evidence_B':b,'enclosure_equal_prior_A_posterior':post,
            'order':order,'leaves':len(leaves)}


def emit_report(payload):
    if type(payload) is not dict or set(payload)!={'epochs','parameter_box','max_leaves'}:
        raise Refusal('S8F exact minimal schema required; no oracle fields')
    epochs=parse_epochs(payload['epochs']); box=parse_box(payload['parameter_box'])
    data=certificate(epochs,box,payload['max_leaves'])
    if data['enclosure_evidence_A'].hi + data['enclosure_evidence_B'].hi == 0:
        raise Refusal('S8F impossible observation under every parameter in box')
    digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','status':'RIGOROUS_EXACT_RATIONAL_MINIATURE_PARAMETER_ENVELOPE',
            'input_sha256':digest,'epochs':len(epochs),'pairs_per_epoch':4,
            'miniature_hidden_states':2,'number_of_subboxes':data['leaves'],
            'posterior_only_defined_where_total_evidence_positive':True,
            'zero_total_evidence_not_excluded_by_lower_bounds':(data['enclosure_evidence_A'].lo+data['enclosure_evidence_B'].lo==0),
            'A_evidence_interval':data['enclosure_evidence_A'].as_list(),
            'B_evidence_interval':data['enclosure_evidence_B'].as_list(),
            'equal_prior_A_conditional_posterior_interval':data['enclosure_equal_prior_A_posterior'].as_list(),
            'robust_evidence_order_only':data['order'],
            'decision':'ABSTAIN_UNQUALIFIED_PARAMETER_ENVELOPE_AND_SOURCE_AUTHENTICITY',
            'nonclaims':{'full_S5_18_state_or_7_mechanism_global_envelope':False,
              'IEEE754_rounding_certified':False,'rho_or_propensity_estimated_from_data':False,
              'physical_source_or_witness_authenticated':False,'realworld_detection_or_E3G_qualification':False},
            'proof_method':'NONNEGATIVE_EXACT_FRACTION_INTERVAL_EXTENSION_OVER_EXHAUSTIVE_BOX_PARTITION',
            'shared_parameters_reused_across_all_four_pairs_not_assumed_multiaffine':True}
