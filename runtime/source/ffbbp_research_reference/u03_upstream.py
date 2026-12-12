"""U03: exact-real upstream R8.0 masses and Gaussian conditioning.

Validated binary64 input values are interpreted as exact dyadic rationals.
All linear algebra is Fraction arithmetic. Only Gaussian densities and the
Janossy void need transcendental evaluation: bounded by explicit rational
Taylor/alternating series and the inherited integer outward interval algebra.
No binary64 posterior is used to construct an upstream bound.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
import math
from ffbbp import p1p2_r80_contract as C, p1p2_r74_ref_a as HA
from ffbbp import p1p2_r81_transaction as J
from ffbbp_research_reference import p1p2_r74_oracle_b as HB
from ffbbp_research_reference.p1p2_r84_mixture_bounds import I, S, _check_interval_spd

MAX_COMPONENTS = 64
MAX_COORDS = 20
class Refusal(ValueError): pass

def q(x):
    if type(x) is Q: return x
    if type(x) is int: return Q(x)
    if type(x) is float and math.isfinite(x): return Q.from_float(x)
    raise Refusal('U03_NONFINITE_OR_NONNUMERIC_INPUT')

def rationals(x):
    if type(x) in (int, float): return q(x)
    if type(x) is dict: return {k: rationals(v) for k,v in x.items()}
    if type(x) is list: return [rationals(v) for v in x]
    return x

def bounds(x):
    return {'lo': str(Q(x.l,S)), 'hi': str(Q(x.u,S))}

def atan_inverse(n, terms=100):
    """Alternating arctan(1/n): remainder between zero and next term."""
    x=Q(1,n); total=Q(0)
    for k in range(terms): total += (-1)**k*x**(2*k+1)/(2*k+1)
    nxt=(-1)**terms*x**(2*terms+1)/(2*terms+1)
    return I.bounds(min(total,total+nxt),max(total,total+nxt))

@lru_cache(maxsize=1)
def pi_interval():
    # Machin: pi = 16 atan(1/5) - 4 atan(1/239); principal branch.
    return 16*atan_inverse(5)-4*atan_inverse(239)

@lru_cache(maxsize=2048)
def _exp_point(value):
    """Exact series with geometric upper tail, followed by outward squaring.

    For 0<=z<=1/2, tail after degree N is <=
    z^(N+1)/(N+1)! / (1-z/(N+2)). Negative inputs use reciprocity.
    """
    value=q(value)
    if abs(value)>2048: raise Refusal('U03_EXPONENT_WORK_SUPPORT')
    z=abs(value); k=0
    while z>Q(1,2): z/=2; k+=1
    term=Q(1); total=term
    for n in range(1,81): term*=z/n; total+=term
    nxt=term*z/81
    tail=nxt/(1-z/82)
    out=I.bounds(total,total+tail)
    for _ in range(k): out=out*out
    return 1/out if value<0 else out

def exp_interval(value):
    # Outward projection of the exact rational argument before power series
    # evaluation avoids unbounded denominator growth. No assumed radius.
    value=q(value)
    if abs(value)>2048: raise Refusal('U03_EXPONENT_WORK_SUPPORT')
    a=I.x(value)
    lower=_exp_point(Q(a.l,S)); upper=_exp_point(Q(a.u,S))
    return I(lower.l,upper.u)

def zero(n): return [Q(0) for _ in range(n)]
def dot(a,b): return sum((x*y for x,y in zip(a,b,strict=True)),Q(0))
def mv(a,b): return [dot(r,b) for r in a]

def pattern(case,path,recs):
    if path=='NONE': return Q(1) if not recs else Q(0)
    selected={op for op,_ in recs}
    if len(selected)!=len(recs): return Q(0)
    out=Q(1)
    for op in C.H.OPPORTUNITIES:
        if C.H.EPOCH[op] not in C.H.PATH_EPOCHS[path]:
            if op in selected: return Q(0)
            continue
        s=case['opportunities'][op]
        p=s['detection_prob'] if s['status']=='ACTIVE' else Q(0)
        out*=p if op in selected else 1-p
    return out

def prior(case,groups,operator):
    """Direct exact covariance from the frozen physical trajectory equations."""
    f=case['field']; r=case['sensor_residual']; p=case['parameters']
    m0=f['initial_mean']; m1=f['transition_a']*m0+f['transition_offset']
    v=f['initial_sd']**2; a=f['transition_a']
    F=[[v,a*v],[a*v,a*a*v+f['transition_sd']**2]]
    names=['F0','F1','Z','B0','B1']; means=[m0,m1,Q(0),Q(0),Q(0)]
    rows=[]; noises=[]; recmap={}
    for origin,path,recs in sorted((g for g in groups if g[0] in ('B','P')),key=C.H.group_key):
        g=p['field_birth_gain']; ix=len(means)
        if path=='1':
            names.append(f'{origin}:{path}:{recs}:X1')
            means.append(p['ppp_late_mean1']+g*m1)
            rows.append([Q(0),g]); noises.append((ix,ix,p['ppp_late_sd1']**2)); ids={1:ix}
        else:
            mu=p['bernoulli_birth_mean0'] if origin=='B' else p['ppp_birth_mean0']
            v0=(p['bernoulli_birth_sd0'] if origin=='B' else p['ppp_birth_sd0'])**2
            names.append(f'{origin}:{path}:{recs}:X0'); means.append(mu+g*m0)
            rows.append([g,Q(0)]); noises.append((ix,ix,v0)); ids={0:ix}
            if path=='01':
                a=p['process_a']; h=p['field_transition_gain']; j=len(means)
                names.append(f'{origin}:{path}:{recs}:X1'); means.append(a*(mu+g*m0)+h*m1)
                rows.append([a*g,h]); noises.extend([(ix,j,a*v0),(j,j,a*a*v0+p['process_sd']**2)]); ids[1]=j
        for rec in recs: recmap[rec]=ids[C.H.EPOCH[rec[0]]]
    n=len(means); P=[zero(n) for _ in range(n)]
    for i in range(2):
        for j in range(2): P[i][j]=F[i][j]
    P[2][2]=p['shared_nuisance_sd']**2
    P[3][3]=r['sd_epoch0']**2; P[4][4]=r['sd_epoch1']**2
    P[3][4]=P[4][3]=r['cross_epoch_rho']*r['sd_epoch0']*r['sd_epoch1']
    for k,row in enumerate(rows):
        for i in range(2): P[i][5+k]=P[5+k][i]=dot(F[i],row)
        for j,other in enumerate(rows): P[5+k][5+j]=dot(row,mv(F,other))
    for i,j,vv in noises:
        P[i][j]+=vv
        if i!=j: P[j][i]+=vv
    names.append('Q_OPERATOR_E1'); means.append(operator['operator_mean'])
    for row in P: row.append(Q(0))
    P.append(zero(n+1)); P[-1][-1]=operator['operator_sd']**2
    if len(names)>MAX_COORDS: raise Refusal('U03_COORDINATE_BUDGET')
    return names,means,P,recmap

def condition(m,P,h,y,variance):
    u=mv(P,h); s=dot(h,u)+variance; residual=y-dot(h,m)
    if s<=0: raise Refusal('U03_NONPOSITIVE_EXACT_INNOVATION')
    return ([m[i]+u[i]*residual/s for i in range(len(m))],
            [[P[i][j]-u[i]*u[j]/s for j in range(len(m))] for i in range(len(m))],
            s,residual*residual/(2*s))

def _component(raw,case,bpath,groups):
    h=case['h_case'];p=h['parameters'];r=p['bernoulli_existence'];s=p['bernoulli_survival_prob']
    bern={'NONE':1-r,'0':r*(1-s),'01':r*s}
    rates={'0':p['ppp_initial_rate']*(1-p['ppp_survival_prob']),
           '01':p['ppp_initial_rate']*p['ppp_survival_prob'],'1':p['ppp_late_birth_rate']}
    bg=[g for g in groups if g[0]=='B']
    w=bern[bpath]*pattern(h,bpath,bg[0][2] if bg else ())
    exponent=-sum((v*(1-pattern(h,path,())) for path,v in rates.items()),Q(0))
    exponent-=sum((h['opportunities'][op]['clutter_rate'] for op in C.H.OPPORTUNITIES if h['opportunities'][op]['status']=='ACTIVE'),Q(0))
    determinant=Q(1); density_count=0
    for kind,path,recs in groups:
        if kind=='P': w*=rates[path]*pattern(h,path,recs)
        elif kind=='C':
            op,j=recs[0];sens=h['opportunities'][op];w*=sens['clutter_rate']
            v=sens['clutter_sd']**2;res=h['observations'][op][j]-sens['clutter_mean']
            determinant*=v;density_count+=1;exponent-=res*res/(2*v)
    if w==0: return None
    names,m,P,recmap=prior(h,groups,case['o']);n=len(m)
    prior_m=list(m);prior_P=[list(row) for row in P];measurements=[]
    for rec in sorted(recmap):
        op,j=rec; sens=h['opportunities'][op];e=C.H.EPOCH[op]
        row=zero(n);row[e]=sens['field_gain'];row[2]=sens['nuisance_gain'];row[3+e]=sens['residual_gain'];row[recmap[rec]]=sens['state_gain']
        measurements.append((row,h['observations'][op][j],sens['mark_sd']**2))
    # Frozen canonical H component order selects the first two detected live origins.
    chosen=[]
    for kind,path,recs in sorted(groups,key=C.H.group_key):
        if kind in ('B','P') and recs and path in ('01','1'):
            chosen.append(names.index(f'{kind}:{path}:{recs}:X1'))
    pair=chosen[:2] if len(chosen)>=2 else []
    g=case['g'];o=case['o'];c=case['c']
    if g['status']=='SCHEDULED_MISSING': w*=g['missing_prob']
    elif g['status']=='ACTIVE':
        prob=g['report_prob_pair'] if pair else g['report_prob_unpaired']
        w*=1-g['missing_prob']
        if not g['marks']: w*=1-prob
        else:
            w*=prob; row=zero(n);row[1]=g['field_gain'];row[2]=g['nuisance_gain']
            if pair: row[pair[0]]+=g['pair_gain'];row[pair[1]]-=g['pair_gain']
            measurements.append((row,g['marks'][0],g['noise_sd']**2))
    if o['status']=='SCHEDULED_MISSING': w*=o['missing_prob']
    elif o['status']=='ACTIVE':
        w*=1-o['missing_prob']
        if not o['marks']: w*=1-o['report_prob']
        else:
            w*=o['report_prob']
            for j,y in enumerate(o['marks']):
                row=zero(n);row[1]=o['field_gain'][j];row[2]=o['nuisance_gain'][j];row[4]=o['residual_gain'][j];row[-1]=o['operator_gain'][j]
                measurements.append((row,y,o['noise_sd'][j]**2))
    if c['status']=='SCHEDULED_MISSING': w*=c['missing_prob']
    elif c['status']=='ACTIVE': w*=1-c['missing_prob']
    if w==0:return None
    innovation_witness=[]
    for row,y,v in measurements:
        m,P,s,e=condition(m,P,row,y,v); determinant*=s;exponent-=e;density_count+=1
        innovation_witness.append({'variance':str(s),'half_standardized_square':str(e)})
    if w<0 or determinant<=0: raise Refusal('U03_EXACT_MASS_SUPPORT')
    norm=I.x(determinant)
    for _ in range(density_count):norm=norm*(2*pi_interval())
    mass=I.x(w)*exp_interval(exponent)/norm.sqrt()
    if mass.l<=0:raise Refusal('U03_MASS_UNDERFLOW_OR_NONPOSITIVE')
    mi=[I.x(x) for x in m];Pi=[[I.x(x) for x in row] for row in P]
    _check_interval_spd(Pi)
    b=zero(n);b[1]=c['field_gain'];b[2]=c['nuisance_gain'];b[-1]=c['operator_gain']
    mu=dot(b,m);v=dot(b,mv(P,b))
    return {'id':C.H.term_id(bpath,groups),'groups':[[k,p,[list(r) for r in rs]] for k,p,rs in sorted(groups,key=C.H.group_key)],
        'bernoulli_path':bpath,'coordinates':names,'paired_report_origins':bool(pair),
        'precount_mass':bounds(mass),'mean_base':[bounds(x) for x in mi],
        'covariance_base':[[bounds(x) for x in row] for row in Pi],
        'exact_mean':[str(x) for x in m], 'exact_covariance':[[str(x) for x in row] for row in P],
        'count_projection':{'mu':str(mu),'variance':str(v)},
        'mass_witness':{'rational_weight':str(w),'exponent':str(exponent),'variance_product':str(determinant),'gaussian_density_count':density_count},
        'conditioning_witness':{'prior_mean':[str(x) for x in prior_m],
          'prior_covariance':[[str(x) for x in row] for row in prior_P],
          'measurements':[{'linear':[str(x) for x in row],'y':str(y),'variance':str(v)} for row,y,v in measurements],
          'innovations':innovation_witness}}

def enclose(raw):
    J.math_lock();raw=C.validate(raw);case=rationals(raw)
    hypotheses=list(HA._hypotheses(raw['h_case']))
    if len(hypotheses)>15000: raise Refusal('U03_ENUMERATION_WORK_BUDGET')
    # Two unchanged, structurally independent enumeration routes must agree.
    a={C.H.term_id(bp,gs) for bp,gs in hypotheses}
    b={C.H.term_id(bp,gs) for bp in C.H.BERN_PATHS for gs in HB._assign(raw['h_case'],bp)}
    if len(a)!=len(hypotheses) or a!=b:raise Refusal('U03_ORIGIN_ENUMERATOR_DISAGREEMENT')
    rows=[]
    for bp,gs in hypotheses:
        v=_component(raw,case,bp,gs)
        if v is not None:rows.append(v)
        if len(rows)>MAX_COMPONENTS:raise Refusal('U03_POSITIVE_ORIGIN_BUDGET_NO_TRUNCATION')
    if not rows:raise Refusal('U03_NO_POSITIVE_ORIGINS')
    rows.sort(key=lambda x:x['id'])
    return {'schema':'FFBBP_U03_UPSTREAM_EXACT_RATIONAL_V1','source_case_sha256':C.sha(raw),
        'profile_id':C.PROFILE_ID,'model_identity':C.model_identity(raw),'observation_identity':C.observation_identity(raw),
        'input_semantics':'EXACT_REAL_LAW_AT_VALIDATED_BINARY64_INPUTS',
        'enumeration_raw_count':len(hypotheses),'components':rows,
        'gaussian_conditioning':'EXACT_RATIONAL_SCHUR_UPDATES_WITH_OUTWARD_ENDPOINTS',
        'origin_masses':'DIRECT_JANOSSY_AND_REPORT_FACTORS_NOT_POSTERIOR_BACKSOLVE',
        'production_authorized':False,'programme_release':'DENY_FULL_RELEASE'}
