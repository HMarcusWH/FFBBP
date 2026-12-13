"""S7-D: source-pinned ideal-real S5 temporal observation-law enclosure.

Independent deterministic reference equations. No imports from the production
S5 transition/likelihood/forward solver. All exp/sigmoid enclosures are inherited
from the verified Fraction/Taylor implementation, and all subsequent arithmetic
uses outward integer fixed-point intervals. The result is an interval for the
*mathematical real-valued S5 default model*, NOT a binary64 error certificate,
real-world mechanism claim, or calibration certificate.

The availability masks are fixed externally. Missing != observed zero; no
stochastic missingness process is inferred. The 8 reference/witness marks are
jointly marginalized over each actual standard and gain/integrity state.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from .e7_s7_real_interval import IR, exp_enclosure, sigmoid_enclosure, CertificateRefusal
from .e7_s7_s5_nonalias import check_nominal_parameters

SCALE=10**48
ONE=(SCALE,SCALE)
ZERO=(0,0)
FAMILIES=('independent','physical_field','interaction_only','sensor_nuisance',
          'field_plus_interaction','equiv_field','equiv_sensor')
LATENT=frozenset(('physical_field','sensor_nuisance','field_plus_interaction','equiv_field','equiv_sensor'))
PG=('0.15','1.10','2.65'); EG=('0.12','0.65','1.80')
GPR=('0.25','0.40','0.35');EPR=GPR
SOURCE_PARENT_SHA256='7b3805835fef1432f8b7f798766648016ad51fc5e2fd424c29b7a8ce61afdd76'


def _ceil(n,d): return -((-n)//d)

def q_interval(v):
    if isinstance(v,IR):
        return (v.low.numerator*SCALE//v.low.denominator,
                _ceil(v.high.numerator*SCALE,v.high.denominator))
    if isinstance(v,(str,int,Q)) and not isinstance(v,bool):
        f=Q(v);return (f.numerator*SCALE//f.denominator,_ceil(f.numerator*SCALE,f.denominator))
    raise CertificateRefusal('S7-D rejects unpinned floats and non-rational interval inputs')

def plus(*args):return (sum(x[0] for x in args),sum(x[1] for x in args))

def times(a,b):
    if min(a[0],b[0])<0:raise CertificateRefusal('S7-D nonnegative probability product required')
    return (a[0]*b[0]//SCALE,_ceil(a[1]*b[1],SCALE))

def quotient(a,b):
    if min(a[0],b[0])<0 or b[0]<=0:raise CertificateRefusal('S7-D denominator not certified positive')
    return (a[0]*SCALE//b[1],_ceil(a[1]*SCALE,b[0]))

def inverse01(a):return (SCALE-a[1],SCALE-a[0])

def outside(v,places=12):
    if type(places) is not int or not 8<=places<=18:raise CertificateRefusal('S7-D decimal precision refused')
    fac=10**places
    lo=v[0]*fac//SCALE;hi=_ceil(v[1]*fac,SCALE)
    def decimal(n):
        sign='-' if n<0 else ''
        seq=str(abs(n)).zfill(places+1)
        return sign+seq[:-places]+'.'+seq[-places:]
    return {'low':decimal(lo), 'high':decimal(hi),
            'low_fraction':f'{lo}/{fac}','high_fraction':f'{hi}/{fac}',
            'outward':True,'ideal_real_only':True}

def positive_gap(a,b):
    """Certified interval of |a-b|, lower zero if intervals overlap."""
    if a[0]>b[1]:return (a[0]-b[1],a[1]-b[0])
    if b[0]>a[1]:return (b[0]-a[1],b[1]-a[0])
    return (0,max(abs(a[0]-b[1]),abs(a[1]-b[0])))

@lru_cache(maxsize=256)
def logistic(value):
    return q_interval(sigmoid_enclosure(Q(value),terms=36))

@lru_cache(maxsize=64)
def exponential(value):
    return q_interval(exp_enclosure(Q(value),terms=36))

def mark(x,p):
    if x is None:return ONE
    if type(x) is not int or x not in (0,1):raise CertificateRefusal('S7-D mark must be 0, 1, or None')
    return p if x else inverse01(p)

@lru_cache(maxsize=8)
def states(family):
    if family not in FAMILIES:raise CertificateRefusal('S7-D unsupported model')
    u=(-1,1) if family in LATENT else (0,)
    if family.startswith('equiv_'):return tuple((None,None,v) for v in u)
    return tuple((a,b,v) for a,b,v in product((0,1),(0,1),u))

GRID=tuple(product(range(3),range(3),(0,1)))

@lru_cache(maxsize=4)
def _cal_prior():
    return tuple(q_interval(Q(GPR[p])*Q(EPR[e])*Q(('0.90','0.10')[z])) for p,e,z in GRID)

@lru_cache(maxsize=4)
def _cal_transition():
    out=[]
    for p,e,z in GRID:
        row=[]
        for pp,ee,zz in GRID:
            ap=Q('0.80') if pp==p else Q('0.10')
            ae=Q('0.80') if ee==e else Q('0.10')
            az=Q((('0.96','0.04'),('0.25','0.75'))[z][zz])
            row.append(q_interval(ap*ae*az))
        if not (sum(v[0] for v in row)<=SCALE<=sum(v[1] for v in row)):
            raise CertificateRefusal('S7-D unnormalized calibration transition')
        out.append(tuple(row))
    return tuple(out)

@lru_cache(maxsize=4096)
def _gibbs(family,old,u,a,b):
    if a is None:return ONE
    weights=[]
    for x,y in product((0,1),repeat=2):
        v=ONE
        for k,val in enumerate((x,y)):
            logit=Q(0) if old is None else Q(2*old[k]-1)
            if family in ('physical_field','field_plus_interaction'):logit+=Q('2.3')*u
            v=times(v,mark(val,logistic(str(logit))))
        if family in ('interaction_only','field_plus_interaction'):
            v=times(v,exponential(str(Q('1.35')*(2*x-1)*(2*y-1))))
        weights.append(v)
    den=plus(*weights)
    return quotient(weights[a*2+b],den)

@lru_cache(maxsize=8)
def _physical_prior(family):
    r=[]
    for a,b,u in states(family):
        p=_gibbs(family,None,u,a,b)
        if family in LATENT:p=times(p,q_interval('0.5'))
        r.append(p)
    return tuple(r)

@lru_cache(maxsize=8)
def _physical_transition(family):
    st=states(family);rows=[]
    for a,b,u in st:
        row=[]
        for aa,bb,uu in st:
            latent=(Q('0.84') if u==uu else Q('0.16')) if family in LATENT else Q(1)
            row.append(times(q_interval(latent),_gibbs(family,(a,b),uu,aa,bb)))
        if not sum(x[0] for x in row)<=SCALE<=sum(x[1] for x in row):
            raise CertificateRefusal('S7-D unnormalized physical transition')
        rows.append(tuple(row))
    return tuple(rows)


def record(t, marks=(None,)*13):
    """Canonical S5 record from 13 explicitly ordered marks: 2+2+1+4+4."""
    if type(t) is not int or not 0<=t<16:raise CertificateRefusal('invalid source epoch')
    if type(marks) not in (tuple,list) or len(marks)!=13:raise CertificateRefusal('13 marks mandatory')
    if any(v is not None and (type(v) is not int or v not in (0,1)) for v in marks):
        raise CertificateRefusal('S7-D values must be binary or explicit None')
    return {'epoch':t,'channels':list(marks[:2]),'physical_probes':list(marks[2:4]),
            'environment_probe':marks[4],
            'calibration_checks':{'physical_probe':list(marks[5:7]),'environment_probe':list(marks[7:9])},
            'reference_audits':{'physical_probe':list(marks[9:11]),'environment_probe':list(marks[11:13])}}


def validate(records):
    if type(records) not in (tuple,list) or not 1<=len(records)<=16:
        raise CertificateRefusal('S7-D temporal horizon requires 1..16 records')
    keys={'epoch','channels','physical_probes','environment_probe','calibration_checks','reference_audits'}
    marks=[]
    for t,r in enumerate(records):
        if type(r) is not dict or set(r)!=keys or r['epoch']!=t:
            raise CertificateRefusal('S7-D source observation schema mismatch')
        c=r['calibration_checks']; a=r['reference_audits']
        if type(c) is not dict or type(a) is not dict or set(c)!={'physical_probe','environment_probe'} or set(a)!={'physical_probe','environment_probe'}:
            raise CertificateRefusal('S7-D calibration/witness role mismatch')
        if (type(r['channels']) not in (tuple,list) or len(r['channels'])!=2 or
            type(r['physical_probes']) not in (tuple,list) or len(r['physical_probes'])!=2 or
            any(type(v) not in (tuple,list) or len(v)!=2 for v in (c['physical_probe'],c['environment_probe'],a['physical_probe'],a['environment_probe']))):
            raise CertificateRefusal('S7-D invalid fixed mark shape')
        v=tuple(r['channels'])+tuple(r['physical_probes'])+(r['environment_probe'],)+tuple(c['physical_probe'])+tuple(c['environment_probe'])+tuple(a['physical_probe'])+tuple(a['environment_probe'])
        if len(v)!=13 or any(x is not None and (type(x) is not int or x not in (0,1)) for x in v):
            raise CertificateRefusal('S7-D unsupported mark')
        marks.append(v)
    return tuple(marks)

@lru_cache(maxsize=50000)
def _reference_pair(ref,wit,nominal,gain,z):
    if ref is None and wit is None:return ONE
    q=Q('0.0') if z==0 else Q('0.40')
    total=ZERO
    for actual in (0,1):
        pn=q if actual!=nominal else 1-q
        p_ref=logistic(str(Q(gain)*(2*actual-1)))
        p_wit=q_interval('0.94' if actual==1 else '0.06')
        total=plus(total,times(q_interval(pn),times(mark(ref,p_ref),mark(wit,p_wit))))
    return total

@lru_cache(maxsize=200000)
def _emission(family,state,cal,marks):
    a,b,u=state; pg,eg,z=GRID[cal];prob=ONE
    for k,v in enumerate(marks[:2]):
        if v is None:continue
        if a is None:logit=Q('1.8')*u
        else:logit=Q('1.35')*(2*(a,b)[k]-1)+(Q('1.8')*u if family=='sensor_nuisance' else 0)
        prob=times(prob,mark(v,logistic(str(logit))))
    for k,v in enumerate(marks[2:4]):
        if v is not None:
            p=q_interval('0.5') if a is None else logistic(str(Q(PG[pg])*(2*(a,b)[k]-1)))
            prob=times(prob,mark(v,p))
    if marks[4] is not None:
        prob=times(prob,mark(marks[4],logistic(str(Q(EG[eg])*u)) if family in LATENT else q_interval('0.5')))
    for k,gi in enumerate((PG[pg],EG[eg])):
        first=5 if k==0 else 7
        wfirst=9 if k==0 else 11
        for nominal in (0,1):
            prob=times(prob,_reference_pair(marks[first+nominal],marks[wfirst+nominal],nominal,gi,z))
    return prob


def _forward(family,emit_profiles):
    """Unnormalized evidence enclosure for per-time conditional emission matrices.

    Profile is a sequence of shape (num_physical_states,18), not necessarily
    a point-observation. For a union/cylinder event it may be a sum of marks.
    """
    st=states(family); n=len(st);cal0=_cal_prior();p0=_physical_prior(family)
    tc=_cal_transition();ts=_physical_transition(family)
    alpha=[[times(p0[i],times(cal0[g],emit_profiles[0][i][g])) for g in range(18)] for i in range(n)]
    for emissions in emit_profiles[1:]:
        # Exact tensor-product transition of separately evolving physical and
        # calibration Markov states. Never insert two physical transitions.
        temp=[[plus(*(times(alpha[i][old],tc[old][g]) for old in range(18)))
                for g in range(18)] for i in range(n)]
        alpha=[[times(plus(*(times(temp[i][g],ts[i][j]) for i in range(n))),emissions[j][g])
                for g in range(18)] for j in range(n)]
    total=plus(*(alpha[i][g] for i in range(n) for g in range(18)))
    if total[0]<0 or total[1]<=0 or total[0]>SCALE or total[1]<SCALE and all(
            all(e==ONE for e in row) for profile in emit_profiles for row in profile):
        raise CertificateRefusal('S7-D invalid temporal interval normalization')
    return total


def probability(family,records):
    marks=validate(records)
    if family not in FAMILIES:raise CertificateRefusal('unsupported family')
    out=[];ss=states(family)
    for row in marks:
        out.append(tuple(tuple(_emission(family,s,g,row) for g in range(18)) for s in ss))
    return _forward(family,tuple(out))


def never_joint_probe_environment(family,horizon):
    """P(no epoch has P1=1 AND E=1); all other marks marginalized.

    Event uses a full chronological probability law, not T-fold iid multiplication.
    Model dynamics, gain drift, and shared latent u are propagated exactly
    under the pinned ideal-real finite model.
    """
    if type(horizon) is not int or horizon not in (1,2,4,8,16):
        raise CertificateRefusal('S7-D horizon must be 1,2,4,8,16')
    rows=[]
    for s in states(family):
        em=[]
        for g in range(18):
            base=(None,None,1,None,1)+(None,)*8
            event=_emission(family,s,g,base)
            em.append(inverse01(event))
        rows.append(tuple(em))
    return _forward(family,tuple(tuple(rows) for _ in range(horizon)))


def ever_joint_probe_environment(family,horizon):
    return inverse01(never_joint_probe_environment(family,horizon))


def masked_symbols(mask):
    if type(mask) is not tuple or len(mask)!=13 or any(type(v) is not bool for v in mask):
        raise CertificateRefusal('S7-D requires 13 Boolean availability entries')
    return tuple(product(*(((0,1) if v else (None,)) for v in mask)))


def tv_two_epochs(family_a,family_b,mask):
    """Exact interval for TWO-epoch TV on a fixed 2-mark-per-epoch submeasure.
    No reference/audit marks are included in this finite 16-outcome enumeration.
    """
    if not isinstance(mask,tuple) or len(mask)!=13 or sum(mask)!=2:
        raise CertificateRefusal('S7-D 2-epoch TV requires exactly two active signal marks')
    if any(mask[i] for i in range(5,13)):
        raise CertificateRefusal('S7-D TV small-enumeration excludes reference/audit marks')
    symbols=masked_symbols(mask);a=ZERO
    for left,right in product(symbols,repeat=2):
        pa=probability(family_a,[record(0,left),record(1,right)])
        pb=probability(family_b,[record(0,left),record(1,right)])
        a=plus(a,positive_gap(pa,pb))
    lo=a[0]//2;hi=_ceil(a[1],2)
    if lo>SCALE:raise CertificateRefusal('invalid two-epoch TV >1')
    return (max(0,lo),min(SCALE,hi))


def check_model_normalization():
    # All unavailable marks integrate to one for every possible temporal path.
    out={}
    for family in FAMILIES:
        records=[record(i) for i in range(4)]
        v=probability(family,records)
        if not v[0]<=SCALE<=v[1] or v[1]-v[0]>10**27:
            raise CertificateRefusal('S7-D temporal model not normalized '+family)
        out[family]=outside(v)
    return out

@lru_cache(maxsize=40)
def _overlap_matrix(family_a,family_b,mask):
    """Conditional maximal-equality probability of five signal marks.

    The nominal-reference+audit pair has an identical conditional law under
    both S5 mechanisms once their calibration/integrity paths are coupled to
    the SAME calibration path. Those marks may be attached identically and
    do not reduce the matching probability. We never multiply a witness and
    nominal instrument mark independently after marginalizing the standard.
    """
    if type(mask) is not tuple or len(mask)!=5 or any(type(v) is not bool for v in mask):
        raise CertificateRefusal('S7-D matching requires fixed five-mark mask')
    syms=tuple(product(*(((0,1) if v else (None,)) for v in mask)))
    A=states(family_a); B=states(family_b)
    rows=[]
    for a in A:
        for b in B:
            bycal=[]
            for g in range(18):
                ov=ZERO
                for y in syms:
                    r=y+(None,)*8
                    ea=_emission(family_a,a,g,r)
                    eb=_emission(family_b,b,g,r)
                    # Overlap is sum_y min(pA(y|a,g),pB(y|b,g)).
                    # Min is coordinatewise monotone, giving an enclosure.
                    ov=plus(ov,(min(ea[0],eb[0]),min(ea[1],eb[1])))
                if not 0<=ov[0]<=SCALE or ov[1]<ov[0]:
                    raise CertificateRefusal('S7-D invalid emission overlap')
                bycal.append((ov[0],min(SCALE,ov[1])))
            rows.append(tuple(bycal))
    return tuple(rows)


def total_variation_coupling_upper(family_a,family_b,horizon,mask):
    """Rigorous bounded-horizon TV UPPER from a constructed coupling.

    Couple the independent hidden physical chains under a product kernel,
    and couple the *identically distributed* S5 calibration/integrity path
    perfectly across the two models. At each t and conditional on the paired
    hidden states, maximally couple the five-mark signal emissions; attach
    the common calibration reference/witness marks identically. The chance
    ALL complete observations match is E[prod_t overlap_t] under that chosen
    coupling. Thus TV(full observable sequence) <= 1-P(all match).

    The resulting bound applies also when any/all 8 reference/witness marks
    are available, conditional on a FIXED externally given availability
    pattern for those marks. It does not apply to different calibration laws,
    outcome-dependent selection, unknown source-authenticity or sensor-model
    misspecification. A high bound near one is not useful detection evidence.
    """
    if type(horizon) is not int or horizon not in (1,2,4,8,16):
        raise CertificateRefusal('S7-D coupling horizon refused')
    if family_a not in FAMILIES or family_b not in FAMILIES:
        raise CertificateRefusal('S7-D invalid comparison family')
    if type(mask) is not tuple or len(mask)!=5 or any(type(b) is not bool for b in mask):
        raise CertificateRefusal('S7-D invalid coupling availability')
    st_a=states(family_a); st_b=states(family_b); na=len(st_a); nb=len(st_b)
    ia=_physical_prior(family_a);ib=_physical_prior(family_b)
    ta=_physical_transition(family_a);tb=_physical_transition(family_b)
    tg=_cal_transition();pg=_cal_prior()
    q=_overlap_matrix(family_a,family_b,mask)
    # Paired physical state indexed i*nb+j, preserving independence of
    # model-specific physical chains; identical calibration is common.
    npairs=na*nb
    tt=tuple(tuple(times(ta[i][ii],tb[j][jj]) for ii in range(na) for jj in range(nb))
             for i in range(na) for j in range(nb))
    alpha=[[times(times(ia[i],ib[j]),times(pg[g],q[i*nb+j][g]))
            for g in range(18)] for i in range(na) for j in range(nb)]
    for _ in range(1,horizon):
        temp=[[plus(*(times(alpha[k][gg],tg[gg][g]) for gg in range(18)))
               for g in range(18)] for k in range(npairs)]
        alpha=[[times(plus(*(times(temp[k][g],tt[k][kk]) for k in range(npairs))),q[kk][g])
                for g in range(18)] for kk in range(npairs)]
    matched=plus(*(alpha[k][g] for k in range(npairs) for g in range(18)))
    if not 0<=matched[0]<=SCALE or matched[1]<matched[0]:
        raise CertificateRefusal('S7-D invalid complete-match coupling probability')
    upper=max(0,min(SCALE,SCALE-matched[0]))
    return {'status':'RIGOROUS_IDEAL_REAL_TV_UPPER_BY_EXPLICIT_COUPLING',
            'horizon':horizon,'models':[family_a,family_b],
            'signal_availability_mask':[bool(x) for x in mask],
            'matching_probability_lower':outside((matched[0],matched[0])),
            'tv_upper':outside((upper,upper)),
            'bound_direction':'UPPER_ONLY','binary64_certified':False,
            'conditional_on_identical_calibration_law_and_exogenous_availability':True,
            'reference_witness_marginal_shared_exactly_once_given_calibration':True,
            'not_full_tv_or_sensor_authenticity_certificate':True,'claim':'SOFT_ONLY'}


def tv_one_epoch(family_a,family_b,mask):
    if not isinstance(mask,tuple) or len(mask)!=13 or sum(mask)!=2 or any(mask[5:]):
        raise CertificateRefusal('S7-D one-epoch 2-signal TV mask refused')
    totals=ZERO
    for sym in masked_symbols(mask):
        totals=plus(totals,positive_gap(probability(family_a,[record(0,sym)]),
                                      probability(family_b,[record(0,sym)])))
    return (totals[0]//2,_ceil(totals[1],2))
