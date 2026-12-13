"""Separate exact-rational Phase3 reviewer; no import from Phase3 producer.

An independently structured, COARSER Binet/gamma path checks every stored
sample interval against a distinct mathematical enclosure (48 shifts,
7 Stirling terms, 48 atanh terms, 128-bit dyadic). Source identity, operands,
claimed uniform cap and all nonpromotion flags are checked separately.
This is not a proof of original native libm accuracy or full history.
"""
from __future__ import annotations
import argparse,hashlib,json,math
from pathlib import Path
from fractions import Fraction as F
from functools import lru_cache

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
ORIGINAL_SHA='ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc'
PROTOCOL_SHA='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
PHASE2_SHA='4c056d3585c466aa1108662321d683eb6000508b6826e7627d8e939ae7d475c0'
D24BO_SHA='ae3bee37af39881a868e9ad11bad70b512cc6a5613c4d56273d3195e244487dc'
SHIFTS=48
BITS=128
DIV=1<<BITS
class Reject(ValueError):pass

def _source(root,case):
    if case not in CASES:raise Reject('not original C06/C08')
    targets={
      'ffbbp/continuous_influence.py':ORIGINAL_SHA,
      'ffbbp/d24bt_phase2_beta_shape_transport.py':PHASE2_SHA,
      'ffbbp/d24bo_uniform_beta_gamma.py':D24BO_SHA,
      'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':PROTOCOL_SHA,
    }
    for p,d in targets.items():
        f=root/p
        if not f.is_file() or f.is_symlink() or hashlib.sha256(f.read_bytes()).hexdigest()!=d:
            raise Reject('source identity mismatch: '+p)
    t=(root/'ffbbp/continuous_influence.py').read_text()
    if 'math.lgamma(a)+math.lgamma(b)-math.lgamma(a+b)' not in t or 'math.log1p(-x)' not in t:
        raise Reject('native scalar owner changed')
    doc=json.loads((root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_bytes())
    l=[z for z in doc['cases'] if z.get('id')==case]
    if len(l)!=1:raise Reject('ambiguous original case')
    group=l[0]['model']['group']
    if [[F(str(x)) for x in pair] for pair in group['beta_initial']]!=[[F(2),F(2)],[F(5,2),F(2)]]:
        raise Reject('changed source shape priors')
    if [F(str(x)) for x in group['persistence']]!=[F(9),F(8)]:
        raise Reject('changed source persistence')
    return targets

def _pow2(k):return F(2**k) if k>=0 else F(1,2**-k)

def _log_series(q,n=48):
    q=F(q)
    if not _pow2(-1074)<=q<=_pow2(128):raise Reject('log input out of domain')
    e=q.numerator.bit_length()-q.denominator.bit_length()
    if q<_pow2(e):e-=1
    if q>=_pow2(e+1):e+=1
    x=q/_pow2(e)
    def atanh(z):
        v=F(0);p=z
        for j in range(n):v+=2*p/F(2*j+1);p*=z*z
        return v,v+2*p/(F(2*n+1)*(1-z*z))
    a,b=atanh((x-1)/(x+1));c,d=atanh(F(1,3))
    return (a+e*c,b+e*d) if e>=0 else (a+e*d,b+e*c)

def _atan(q,N=32):
    s=sum((F((-1)**j,(2*j+1)*q**(2*j+1)) for j in range(N)),F(0))
    t=F(1,(2*N+1)*q**(2*N+1))
    return s,s+t  # N even

@lru_cache(maxsize=1)
def _ln_2pi():
    a,b=_atan(5),_atan(239)
    lo=16*a[0]-4*b[1];hi=16*a[1]-4*b[0]
    return _log_series(2*lo)[0],_log_series(2*hi)[1]

@lru_cache(maxsize=2048)
def _gamma(q):
    q=F(q)
    if not F(2)<=q<=F(16):raise Reject('gamma not admitted')
    z=q+SHIFTS
    l,h=_log_series(z);p,r=_ln_2pi()
    coeff=(F(1,12),-F(1,360),F(1,1260),-F(1,1680),
           F(1,1188),-F(691,360360),F(1,156))
    stir=sum((c/z**(2*j+1) for j,c in enumerate(coeff)),F(0))
    rem=F(3617,122400*z**15) # negative next term
    low=(z-F(1,2))*l-z+p/2+stir-rem
    hi=(z-F(1,2))*h-z+r/2+stir
    for j in range(SHIFTS):
        l,h=_log_series(q+j);low-=h;hi-=l
    if not low<=hi:raise Reject('bad independent Gamma enclosure')
    return low,hi

def _independent_beta(x,a,b):
    """Coarser, independent 7-term asymptotic evaluator."""
    xx=F.from_float(x);aa=F.from_float(a);bb=F.from_float(b)
    if not 0<xx<1 or not F(2)<=aa<=16 or not F(2)<=bb<=16:
        raise Reject('outside independent sample domain')
    cx=F.from_float(a-1.0);cy=F.from_float(b-1.0)
    ss=F.from_float(a+b)
    if not 2<=ss<=16:raise Reject('sum out of range')
    xl,xh=_log_series(xx);yl,yh=_log_series(1-xx)
    al,ah=_gamma(aa);bl,bh=_gamma(bb);sl,sh=_gamma(ss)
    return cx*xl+cy*yl+sl-ah-bh,cx*xh+cy*yh+sh-al-bl

def _width_bound():
    t=F(1,3)
    N=64
    tail=2*t**(2*N+1)/F((2*N+1)*(1-t*t))
    lg=1075*tail+F(2,2**160)
    lc=8*tail+F(2,2**160)
    a,b=_atan(5,40),_atan(239,40)
    piw=(16*a[1]-4*b[0])-(16*a[0]-4*b[1])
    gam=F(80)*lc+(lc+piw/3)/2+F(174611,125400*66**19)+F(2,2**160)+64*lc
    return 30*lg+3*gam+F(2,2**160)

def review(root,case,path):
    root=Path(root)
    pins=_source(root,case)
    doc=json.loads(Path(path).read_bytes())
    if doc.get('case')!=case or doc.get('schema')!='FFBBP_D24BT_PHASE3_CONTROLLED_LOGBETA_UNIFORM_INTERVAL_V1':
        raise Reject('case or schema altered')
    if doc.get('claim')!='SOFT_ONLY' or doc.get('classification')!='PRIVATE' or doc.get('source_native_original_history_gate')!='NUMERIC_INCONCLUSIVE' or doc.get('original_B001_B068_new_full_acceptances')!=0:
        raise Reject('scope or status promotion')
    for k in ('source_native_math_lgamma_log_log1p_rounding_qualified','source_native_inverse_Beta_quantiles_qualified',
              'source_native_exp_spatial_Janossy_and_fsum_qualified','source_native_full_history_rounding_error_bound_proved',
              'original_error_floor_and_all_history_recomposed','real_data_or_operational_authority'):
        if doc.get(k) is not False:raise Reject('unsupported native claim: '+k)
    if doc.get('controlled_reference_kind')!='EXACT_RATIONAL_REAL_EVALUATION_OF_ALREADY_NATIVE_BINARY64_OPERANDS':
        raise Reject('wrong replacement scope')
    if doc.get('source_owners_sha256')!=pins:raise Reject('wrong parent identity')
    claimed=F(doc['proved_uniform_logbeta_real_enclosure_width_upper_exact'])
    if claimed!=_width_bound() or claimed>=F(1,2**100) or F(doc['proved_uniform_logbeta_width_cap_exact'])!=F(1,2**100):
        raise Reject('unproved uniform envelope')
    if doc.get('series_terms')!={'log_atanh':64,'Machin_pi_arctan':40,'Stirling_Binet_terms':9,'Gamma_recurrence_shift':64}:
        raise Reject('series contract mutated')
    if doc.get('dyadic_interval_denominator_power')!=160:raise Reject('wrong rounding grid')
    if doc.get('selected_sample_count')!=5 or doc.get('selected_axis_samples')!=10 or len(doc.get('samples',[]))!=5:
        raise Reject('sample set incorrect')
    casesamples=((1/3,1/4),(0.1,0.9),(0.5,0.5),(math.nextafter(0.0,math.inf),math.nextafter(1.0,0.0)),(7/8,1/8))
    childsamples=((1/4,1/4),(0.3,0.7),(0.5,0.5),(math.nextafter(0.0,math.inf),math.nextafter(1.0,0.0)),(1/8,7/8))
    outside=0
    for sample,(parents,children) in zip(doc['samples'],zip(casesamples,childsamples)):
        if sample['parent_binary64_hex']!=[v.hex() for v in parents] or sample['child_binary64_hex']!=[v.hex() for v in children]:
            raise Reject('unregistered sample input')
        if len(sample.get('axes',[]))!=2:raise Reject('missing sample axis')
        for j,row in enumerate(sample['axes']):
            if row.get('axis')!=j:raise Reject('axis mutated')
            k=(9.,8.)[j];alpha=(2.,2.5)[j];beta=2.
            a=alpha+k*parents[j];b=beta+k*(1-parents[j]);x=children[j]
            if row['source_shape_a_hex']!=a.hex() or row['source_shape_b_hex']!=b.hex() or row['source_sum_native_binary64_hex']!=(a+b).hex():
                raise Reject('incorrect original source operand')
            if row['child_binary64_hex']!=x.hex() or row['old_parent_binary64_hex']!=parents[j].hex():
                raise Reject('incorrect source input')
            try:
                low=F(int(row['real_logbeta_interval_lower_dyadic_2_160']),1<<160)
                high=F(int(row['real_logbeta_interval_upper_dyadic_2_160']),1<<160)
                lo64=float.fromhex(row['outward_binary64_logbeta_bracket_hex'][0]);hi64=float.fromhex(row['outward_binary64_logbeta_bracket_hex'][1])
                native=float.fromhex(row['native_original_logbeta_diagnostic_hex'])
            except Exception as exc:raise Reject('invalid controlled numerical representation') from exc
            if not low<high or high-low>=F(1,2**100):raise Reject('invalid or too broad interval')
            independently_lower,independently_upper=_independent_beta(x,a,b)
            if not (independently_lower<=low<high<=independently_upper):
                raise Reject('claimed controlled interval escapes independent Binet mathematical enclosure')
            if F.from_float(lo64)>low or F.from_float(hi64)<high:
                raise Reject('invalid binary64 outward bracket')
            nfloat=(a-1)*math.log(x)+(b-1)*math.log1p(-x)-(
                    math.lgamma(a)+math.lgamma(b)-math.lgamma(a+b))
            if native.hex()!=nfloat.hex():raise Reject('false original-native sample trace')
            q=F.from_float(native)
            if F(row['native_sample_absolute_error_upper_exact'])!=max(abs(q-low),abs(q-high)):
                raise Reject('sample numerical residual changed')
            within=low<=q<=high
            if row['native_sample_inside_controlled_enclosure'] is not within:raise Reject('sample status forged')
            if row['uniform_native_math_lgamma_log1p_error_proved'] is not False:raise Reject('native proof forged')
            if not within:outside+=1
    return {'schema':'FFBBP_D24BT_PHASE3_SEPARATE_COARSE_BINET_REVIEW_V1',
      'case':case,'status':'PASS_SCOPED_ONLY','source_owners_sha256':pins,
      'bounded_witnesses_checked':10,'native_samples_outside_tiny_real_math_interval':outside,
      'independent_uniform_width_formula_verified':True,
      'alternate_48_shift_seven_stirling_term_enclosure_verified':True,
      'whole_source_native_lgamma_log1p_error_proved':False,
      'original_native_history_gate':'NUMERIC_INCONCLUSIVE','original_B001_B068_new_full_acceptances':0}

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--case',choices=CASES,required=True);p.add_argument('--certificate',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    out=review(Path(a.source),a.case,Path(a.certificate))
    f=Path(a.out);f.parent.mkdir(parents=True,exist_ok=True)
    f.write_bytes((json.dumps(out,indent=2,sort_keys=True)+'\n').encode())
    print(a.case,out['status'],'n=',out['bounded_witnesses_checked'],'original-native=INCONCLUSIVE')
if __name__=='__main__':main()
