"""Independent rational source-law reviewer for D24BH. No producer import.

Uses alternating e^{-t} enclosures and 26/27-term Machin arctangent,
not the producer's positive Taylor-plus-tail scheme. Reviews a bounded
source-law zero-birth subgraph; it does not prove floating-source accuracy.
"""
from __future__ import annotations
from fractions import Fraction as R
from math import factorial, isqrt, comb
from itertools import product
from pathlib import Path
from hashlib import sha256
import argparse, json

BITS=192
S=1<<BITS
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
class Invalid(ValueError):pass

def F(x):
    if isinstance(x,R):return x
    if type(x)==int:return R(x)
    if type(x)==float:return R.from_float(x)
    try:
        import numpy as np
        if type(x)==np.float64:return R.from_float(float(x))
    except ImportError:pass
    raise Invalid('coefficient not an exact binary64 input')

def floor(x):return x.numerator*S//x.denominator
def ceil(x):return -(-x.numerator*S//x.denominator)

class B:
    def __init__(self,l,u):
        if l>u:raise Invalid('inverted interval')
        self.l,self.u=l,u
    @classmethod
    def exact(cls,x):x=F(x);return cls(floor(x),ceil(x))
    @classmethod
    def endpoints(cls,a,b):return cls(floor(F(a)),ceil(F(b)))
    def __add__(self,x):return B(self.l+x.l,self.u+x.u)
    def __mul__(self,x):
        terms=[a*b for a in (self.l,self.u) for b in (x.l,x.u)]
        return B(min(terms)//S,-(-max(terms)//S))
    def inverse(self):
        if self.l<=0:raise Invalid('unproven positive inverse')
        return B((S*S)//self.u,-(-(S*S)//self.l))
    def numbers(self):return R(self.l,S),R(self.u,S)
    def inside(self,low,high):return F(low)<=R(self.l,S) and R(self.u,S)<=F(high)


def atan_partial(t,n):
    return sum(((-1)**k*t**(2*k+1)/R(2*k+1) for k in range(n)),R(0))

def pi_cert():
    a,b=R(1,5),R(1,239)
    lower=16*atan_partial(a,26)-4*atan_partial(b,27)
    upper=16*atan_partial(a,27)-4*atan_partial(b,26)
    assert 3<lower<upper<R(22,7)
    return B.endpoints(lower,upper)


def exp_down(x):
    """e^{-x} via alternating 48/49 terms on x/n <= 1/2."""
    x=F(x)
    if not 0<=x<=16:raise Invalid('exp range')
    count=max(1,(2*x.numerator+x.denominator-1)//x.denominator)
    t=x/count
    small_lower=sum(((-t)**k/factorial(k) for k in range(48)),R(0))
    small_upper=small_lower+t**48/factorial(48)
    if small_lower<=0 or small_upper<small_lower:raise Invalid('non-positive alternating series')
    enclosure=B.endpoints(small_lower,small_upper)
    out=B.exact(1)
    for _ in range(count):out=out*enclosure
    return out

def radical(x):
    if x.l<=0:raise Invalid('positive radical required')
    a=isqrt(x.l*S)
    b=isqrt(x.u*S)+1
    if a*a>x.l*S or b*b<x.u*S:raise Invalid('invalid integer radical')
    return B(a,b)

def scalar_density(mark,mu,variance,pi):
    d=F(mark)-F(mu);v=F(variance)
    if v<=0:raise Invalid('nonpositive variance')
    return exp_down(d*d/(2*v))*radical(B.exact(2*v)*pi).inverse()

def sensor_likelihood(sensor,p,op,status,sign,pi):
    if status=='UNAVAILABLE':
        if len(op.marks):raise Invalid('unavailable marks')
        return B.exact(1)
    g=1+sign*F(p.relative_count_gain)
    c=F(sensor['clutter_rate'])*g
    if not c>0:raise Invalid('positive clutter rate')
    z=exp_down(c)
    pe,pn=F(p.report_empty),F(p.report_nonempty)
    if status=='SCHEDULED_MISSING':
        if len(op.marks):raise Invalid('missing marks')
        return B.exact(1-pn)+B.exact(pn-pe)*z
    if status!='ACTIVE':raise Invalid('report status')
    if not op.marks:return B.exact(pe)*z
    if len(op.marks)!=1 or len(op.marks[0])!=1:raise Invalid('source mark dimension')
    mark=F(op.marks[0][0]);mean=F(sensor['clutter_mean'][0])+sign*F(p.mark_bias[0]);var=F(sensor['clutter_covariance'][0][0])
    return B.exact(pn*c)*scalar_density(mark,mean,var,pi)*z

def selected_null(model,profile,epoch,pi):
    r=F(profile.shared_state_probability)
    total=B.exact(0)
    for sign,p in ((1,r/2),(0,1-r),(-1,r/2)):
        acc=B.exact(p)
        for op in reversed(epoch.epoch.opportunities):
            acc=acc*sensor_likelihood(model.observation.sensors[op.sensor_id],profile.sensors[op.sensor_id],op,epoch.status(op.sensor_id),sign,pi)
        total=total+acc
    if total.l<=0:raise Invalid('epoch null impossible')
    return total

def zero_path(model,profile,epochs):
    base=model.group.base
    r=F(base.birth_rate)
    gamma=F(base.population_coupling)
    prob=B.exact(1)+(B.exact(r))+(B.exact(r*r/2)*exp_down(gamma).inverse())
    p0=prob.inverse()
    group=sum((F(x) for x in base.group_event_weights),R(0))
    field=sum((F(base.field_initial[f])*F(base.field_transition[f][g]) for g,f in product(range(2),range(2))),R(0))
    pi=pi_cert()
    # reverse all source factor assembly steps from producer
    joint=selected_null(model,profile,epochs[1],pi)
    joint=joint*selected_null(model,profile,epochs[0],pi)
    joint=joint*B.exact(group*group)
    joint=joint*B.exact(field)
    joint=joint*p0*p0
    return joint

def initial_beta(axis):
    # Integrals for Beta(2,2) and Beta(5/2,2) on [0,1/2].
    if axis==0:return B.exact(R(1,2))
    return B.exact(R(9,16))*radical(B.exact(R(1,2)))

def beta_survivor(axis,parent):
    # Independent finite polynomial antiderivative for original shape endpoints.
    parent=R(parent)
    a,b,r=(R(2),R(2),R(9)) if axis==0 else (R(5,2),R(2),R(8))
    a,b=a+r*parent,b+r*(1-parent)
    if a==b:return B.exact(R(1,2))
    if b.denominator!=1:raise Invalid('noninteger polynomial exponent')
    n=int(b)
    beta=R(factorial(n-1))
    for j in range(n):beta/=a+j
    cumulative=R(0)
    for j in range(n):
        cumulative+=(-1)**j*comb(n-1,j)*R(1,2)**j/(a+j)
    c=cumulative/beta
    if c<=0:raise Invalid('Beta antiderivative coefficient')
    # (1/2)^a: a integer or half integer
    if a.denominator==1:return B.exact(c*R(1,2)**int(a))
    if a.denominator==2:return B.exact(c*R(1,2)**(a.numerator//2))*radical(B.exact(R(1,2)))
    raise Invalid('unregistered beta shape')

def review(source_root:Path,case:str,certificate:dict):
    from ffbbp.b017_build3_source_bounds import admitted_case,PROTOCOL_SHA,CASE_SHAS
    from ffbbp.d24au_survivor_beta_cells import survivor_beta_half_cdf
    from ffbbp.d24at_birth_cell_envelopes import birth_cdf

    if case not in CASES:raise Invalid('case')
    p=source_root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if sha256(p.read_bytes()).hexdigest()!=PROTOCOL_SHA or certificate.get('protocol_sha256')!=PROTOCOL_SHA or certificate.get('case_sha256')!=CASE_SHAS[case]:
        raise Invalid('protocol/source case mismatch')

    # Check frozen audit surface against the carried manifest (the independent
    # release source validator also verifies those SHA-256 against parent ZIPs).
    for relative,digest in certificate['source_instruction_file_hashes'].items():
        obj=source_root/relative
        if obj.is_symlink() or sha256(obj.read_bytes()).hexdigest()!=digest:
            raise Invalid('source instruction file hash mismatch')
    _,model,profile,epochs=admitted_case(p,case)
    mass=zero_path(model,profile,epochs)
    low,hi=map(R,certificate['subgraph']['raw_zero_birth_history'])
    if not mass.inside(low,hi):raise Invalid('reviewer interval NOT contained in producer')
    # Independently rederive Beta source half-cell CDF for the six actual x endpoints.
    beta=[]
    for axis in (0,1):
        bb=initial_beta(axis)
        src=birth_cdf(R(1,2),axis)
        if not bb.inside(*src):raise Invalid('birth beta not enclosed by source')
        beta.append(dict(axis=axis,birth_half=[str(z) for z in bb.numbers()],source_birth=[str(z) for z in src]))
        for x in (R(0),R(1,2),R(1)):
            re=beta_survivor(axis,x)
            sr=survivor_beta_half_cdf(axis,x)
            if not re.inside(*sr):raise Invalid(f'survivor beta CDF failed for axis {axis}, x {x}')
            beta.append(dict(axis=axis,parent=str(x),review_cdf=[str(z) for z in re.numbers()],source_cdf=[str(z) for z in sr]))
    previous=source_root/'evidence/d24bg_joint_child_simplex'/f'{case}.D24BG_CERT.json'
    frozen=json.loads(previous.read_text())
    if sha256(previous.read_bytes()).hexdigest()!=certificate['parent_D24BG_certificate_sha256']:
        raise Invalid('parent archive certificate changed')
    if len(certificate['ten_history_intervals'])!=10:raise Invalid('history count')
    if [h['history'] for h in certificate['ten_history_intervals']]!=[h['history'] for h in frozen['history_intervals']]:
        raise Invalid('history names/order changed')
    for old,new in zip(frozen['history_intervals'],certificate['ten_history_intervals']):
        if old['history']!='0_births_0_late' and old!=new:raise Invalid('unmodified history changed')
        if old['history']=='0_births_0_late' and not (R(old['lower_exact'])<=R(new['lower_exact'])<=R(new['upper_exact'])<=R(old['upper_exact'])):
            raise Invalid('new history outside old parent interval')
    count=[sum((R(x['lower_exact']) for x in certificate['ten_history_intervals'] if x['terminal_count']==j),R(0)) for j in range(3)]
    count_hi=[sum((R(x['upper_exact']) for x in certificate['ten_history_intervals'] if x['terminal_count']==j),R(0)) for j in range(3)]
    if min(count)<=0:raise Invalid('positive evidence denominator not proved')
    q=list(map(R,certificate['q2_posterior_exact']))
    if sum(q)!=1:raise Invalid('finite comparator normalization')
    # Exhaustive 2^10 histories; reviewer shares no producer normalization routine.
    biggest=(R(-1),None,None)
    import itertools
    for bit_vector in itertools.product((0,1),repeat=10):
        history_mass=[R(h['upper_exact'] if b else h['lower_exact']) for h,b in zip(certificate['ten_history_intervals'],bit_vector)]
        z=sum(history_mass)
        if z<=0:raise Invalid('posterior denominator')
        posterior=[sum((v for v,h in zip(history_mass,certificate['ten_history_intervals']) if h['terminal_count']==j),R(0))/z for j in range(3)]
        tv=R(1,2)*sum((abs(posterior[j]-q[j]) for j in range(3)),R(0))
        if tv>biggest[0]:biggest=(tv,bit_vector,posterior)
    if biggest[0]!=R(certificate['count_TV_new_upper_exact']):raise Invalid('TV box mismatch')
    if not biggest[0]<=R(frozen['count_TV_new_upper_exact']):raise Invalid('numeric bound worsened')
    pi=pi_cert().numbers()
    return {'schema':'FFBBP_D24BH_INDEPENDENT_ALTERNATING_SERIES_AND_EXHAUSTIVE_REVIEW_V1',
        'case_id':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
        'reviewer_dyadic_bits':BITS,'reviewer_source_bound_contained_in_producer':True,
        'reviewer_zero_history':[str(z) for z in mass.numbers()],
        'pi_rational_alt_series':[str(z) for z in pi],
        'initial_and_survivor_beta_endpoint_checks':beta,
        'all_1024_history_vertices_reviewed':True,
        'count_TV_box_exact':str(biggest[0]),
        'count_TV_maximum_vertex':list(biggest[1]),
        'source_instruction_DAG_fully_proved':False,
        'full_binary64_executable_rounding_certified':False,
        'source_primitives_reviewed_are_bounded':True}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True)
    ap.add_argument('--cert-dir',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    for case in CASES:
        cert=json.loads((args.cert_dir/(case+'.D24BH_CERT.json')).read_text())
        ans=review(args.source,case,cert)
        (args.output/(case+'.INDEPENDENT_REVIEW.json')).write_text(json.dumps(ans,sort_keys=True,indent=2)+'\n')
        print(case, 'PASS',float(R(ans['count_TV_box_exact'])))
