"""R8.4 conditional *whole represented finite mixture* numerical propagation.

Proves downstream interval inclusions GIVEN upstream source-origin masses,
Gaussian base means/covariances, and R8.3 scalar M_0/1/2 enclosures.
Does not prove those upstream enclosures or the R8.3 interval-library
assumptions: a numerical source- or scientific-qualification is NOT conferred.

All downstream operations are exact integer operations on an outward grid.
Proof: for X~N(m,P), L=b^T X, T=(L-b^T m)/sqrt(b^T P b),
E_h[X]=m+(Pb/s)E_h[T], and
E_h[XX^T]=P+mm^T+(mc^T+cm^T)E_h[T]+cc^T(E_h[T^2]-1).
The component mass is the H/G/O pre-C contribution times M_0.
Across all origin components, E[X] and E[XX^T] are probability-weighted,
then Cov=E[XX^T]-E[X]E[X]^T.  Interval arithmetic retains cross terms.

For f(w)=Pois(n|exposure exp(offset+w)), |f'(w)| <= 2n+1 by
Poisson_pmf(n)<=1 and lambda*Poisson_pmf(n)<=(n+1)*pmf(n+1)<=n+1.
Thus |delta M_k| <= (2n+1)*(|delta mu| E|T|^k +
|delta sqrt(v)| E|T|^(k+1)), with rational upper bounds
(E|T|^0, E|T|, E|T|^2, E|T|^3) <= (1,1,1,2).
"""
from __future__ import annotations
import math
from fractions import Fraction
from math import isqrt

SCHEMA='FFBBP_P1P2_R84_CONDITIONAL_FULL_ORIGIN_MIXTURE_INTERVAL_V1'
S=10**28
MAX_COMPONENTS=64
MAX_COORDS=20
class Refusal(ValueError):pass

def _f(x):
    if type(x) is str:
        a=Fraction(x)
    elif type(x) is float:
        if not math.isfinite(x):raise Refusal('R84_NONFINITE_INPUT')
        a=Fraction.from_float(x)
    elif type(x) is int:a=Fraction(x)
    elif type(x) is Fraction:a=x
    else:raise Refusal('R84_UNSUPPORTED_NUMBER')
    return a

def _ceil(a,b):return -(-a//b)

def _ilo(q):
    z=_f(q)*S
    return z.numerator//z.denominator

def _ihi(q):
    z=_f(q)*S
    return _ceil(z.numerator,z.denominator)

class I:
    __slots__=('l','u')
    def __init__(self,l,u):
        if type(l) is not int or type(u) is not int or l>u:raise Refusal('R84_BAD_INTERVAL')
        self.l,self.u=l,u
    @staticmethod
    def x(x):return I(_ilo(x),_ihi(x))
    @staticmethod
    def bounds(lo,hi):
        if _f(lo)>_f(hi):raise Refusal('R84_REVERSED_UPSTREAM_INTERVAL')
        return I(_ilo(lo),_ihi(hi))
    @staticmethod
    def radius(center,r):
        if _f(r)<0:raise Refusal('R84_NEGATIVE_RADIUS')
        return I.bounds(_f(center)-_f(r),_f(center)+_f(r))
    def __add__(a,b):
        b=as_i(b);return I(a.l+b.l,a.u+b.u)
    __radd__=__add__
    def __neg__(a):return I(-a.u,-a.l)
    def __sub__(a,b):return a+(-as_i(b))
    def __rsub__(a,b):return as_i(b)+(-a)
    def __mul__(a,b):
        b=as_i(b);p=[x*y for x in (a.l,a.u) for y in (b.l,b.u)]
        return I(min(p)//S,_ceil(max(p),S))
    __rmul__=__mul__
    def __truediv__(a,b):
        b=as_i(b)
        if b.l<=0<=b.u:raise Refusal('R84_DIVISION_BY_NONPOSITIVE_ENCLOSURE')
        if b.u<0:return -a/(-b)
        p=[(x*S,y) for x in (a.l,a.u) for y in (b.l,b.u)]
        return I(min(n//d for n,d in p),max(_ceil(n,d) for n,d in p))
    def __rtruediv__(a,b):return as_i(b)/a
    def sqrt(a):
        if a.l<=0:raise Refusal('R84_SQRT_NOT_STRICTLY_POSITIVE')
        lo=isqrt(a.l*S);hi=isqrt(a.u*S)
        if hi*hi<a.u*S:hi+=1
        return I(lo,hi)
    def max_abs(a):return I.x(Fraction(max(abs(a.l),abs(a.u)),S))
    def intersect(a,b):
        b=as_i(b);lo=max(a.l,b.l);hi=min(a.u,b.u)
        if lo>hi:raise Refusal('R84_INCOMPATIBLE_UPSTREAM_SCALAR')
        return I(lo,hi)
    def widen(a,r):
        t=as_i(r)
        if t.l<0:raise Refusal('R84_BAD_EXPANSION_RADIUS')
        return I(a.l-t.u,a.u+t.u)
    def contains_float(a,v):
        q=_f(v)*S
        return a.l*q.denominator<=q.numerator<=a.u*q.denominator
    def width(a):return float(Fraction(a.u-a.l,S))
    def mid(a):return float(Fraction(a.l+a.u,2*S))
    def report(a):return {'lower':str(a.l),'upper':str(a.u),'scale':str(S),'mid':a.mid(),'width':a.width()}

def as_i(v):return v if isinstance(v,I) else I.x(v)

def matrix_symmetry(M):
    d=len(M)
    for i in range(d):
        for j in range(i+1,d):
            if M[i][j].u<M[j][i].l or M[j][i].u<M[i][j].l:
                raise Refusal('R84_COVARIANCE_ASYMMETRIC_DISJOINT')

def _check_interval_spd(P):
    """Conservative rational interval LDL: proves *every symmetric matrix* in
    the supplied box is positive definite (not merely the binary64 midpoint).
    If dependencies widen any pivot across zero, fail closed.
    """
    n=len(P)
    L=[[I.x(0) for _ in range(n)] for _ in range(n)]
    D=[]
    for j in range(n):
        pivot=P[j][j]-sum((L[j][k]*L[j][k]*D[k] for k in range(j)),I.x(0))
        if pivot.l<=0:raise Refusal('R84_GAUSSIAN_UPSTREAM_SPD_NOT_PROVEN')
        D.append(pivot)
        L[j][j]=I.x(1)
        for i in range(j+1,n):
            numerator=P[i][j]-sum((L[i][k]*L[j][k]*D[k] for k in range(j)),I.x(0))
            L[i][j]=numerator/pivot
    return D

def _outer(a,b):return [[x*y for y in b] for x in a]

def _maxabsdiff(a,b):return (a-b).max_abs()

def _require_cert(cert):
    if type(cert) is not dict or cert.get('schema')!='FFBBP_P1P2_R83_SCALAR_POISSON_GAUSSIAN_INTERVAL_V1' or cert.get('scope')!='FIXED_BINARY64_GAUSSIAN_PROJECTION_SCALAR_POISSON_TILT_ONLY' or cert.get('release')!='DENY_FULL_RELEASE':
        raise Refusal('R84_MISSING_OR_WRONG_R83_CERTIFICATE')
    if cert.get('upstream_matrix_certified') is not False or cert.get('whole_hgco_posterior_certified') is not False:
        raise Refusal('R84_FORGED_CERTIFICATE_PROMOTION')
    if type(cert.get('count')) is not int or cert['count'] not in range(6):raise Refusal('R84_BAD_COUNT')
    if set(cert.get('moments',{}))!={'0','1','2'}:raise Refusal('R84_BAD_MOMENT_SET')
    for k in ('mu','variance','exposure','log_rate','field_offset'):
        if type(cert.get('input_hex',{}).get(k)) is not str:raise Refusal('R84_MISSING_R83_FLOAT_PIN')

def _r83_upstream_robust_moments(cert,muI,vI):
    _require_cert(cert)
    m0=I.x(float.fromhex(cert['input_hex']['mu']))
    v0=I.x(float.fromhex(cert['input_hex']['variance']))
    if v0.l<=0:raise Refusal('R84_R83_NEGATIVE_CENTER_VARIANCE')
    s=vI.sqrt();s0=v0.sqrt()
    du=_maxabsdiff(muI,m0);ds=_maxabsdiff(s,s0)
    n=cert['count']
    result=[]
    abs_t=(1,1,1,2)
    for k in range(3):
        e=cert['moments'][str(k)]
        if type(e) is not dict or type(e.get('lo')) is not str or type(e.get('hi')) is not str:
            raise Refusal('R84_BAD_R83_RATIONAL_ENDPOINTS')
        curr=I.bounds(e['lo'],e['hi'])
        bound=(2*n+1)*(du*abs_t[k]+ds*abs_t[k+1])
        result.append(curr.widen(bound))
    if result[0].l<=0:raise Refusal('R84_POSSIBLE_ZERO_COUNT_EVIDENCE')
    return result

def _array(raw,d,label):
    if type(raw) is not list or len(raw)!=d:raise Refusal('R84_BAD_SHAPE_'+label)
    return [I.bounds(x['lo'],x['hi']) for x in raw]

def _covariance(raw,d):
    if type(raw) is not list or len(raw)!=d:raise Refusal('R84_COVARIANCE_SHAPE')
    P=[]
    for row in raw:
        if type(row) is not list or len(row)!=d:raise Refusal('R84_COVARIANCE_SHAPE')
        P.append([I.bounds(x['lo'],x['hi']) for x in row])
    matrix_symmetry(P)
    for k in range(d):
        if P[k][k].l<=0:raise Refusal('R84_COVARIANCE_NONPOSITIVE_DIAGONAL')
    _check_interval_spd(P)
    return P

def propagate(data,*,maximum_width=0.01):
    """Return rigorous conditional downstream enclosures, not a full certificate.

    Every input interval is an ASSUMED enclosure of the exact upstream
    source-origin/Gaussian computation.  The only certified part is the
    deterministic interval propagation conditional on those assumptions.
    """
    if type(data) is not dict or set(data)!={'schema','provenance','parent_profile','source_case_sha256','common_coordinates','count_coefficients','r83_certificate','components'}:
        raise Refusal('R84_WRONG_INPUT_SCHEMA')
    if data['schema']!=SCHEMA or data['provenance']!='ASSUMED_UPSTREAM_ENCLOSURES_NOT_CERTIFIED':
        raise Refusal('R84_UPSTREAM_PROOF_NOT_ESTABLISHED')
    if data['parent_profile']!='P1P2_R80_JOINT_HGCO_CONTINUOUS_FIELD_POISSON_TILT_SYNTHETIC':
        raise Refusal('R84_WRONG_PARENT_MODEL')
    if type(maximum_width) is not float or not math.isfinite(maximum_width) or not (0<maximum_width<=1):
        raise Refusal('R84_BAD_WIDTH_GATE')
    if type(data['source_case_sha256']) is not str or len(data['source_case_sha256'])!=64:
        raise Refusal('R84_MISSING_SOURCE_PIN')
    common=data['common_coordinates']
    if common!=['F0','F1','Z','B0','B1','Q_OPERATOR_E1']:
        raise Refusal('R84_MISMATCHED_COMMON_COORDINATES')
    rows=data['components'];nrows=len(rows)
    if type(rows) is not list or not (1<=nrows<=MAX_COMPONENTS):raise Refusal('R84_COMPONENT_LIMIT_OR_MISSING')
    c=data['r83_certificate'];_require_cert(c)
    seen=set();enriched=[]
    for row in rows:
        if type(row) is not dict or set(row)!={'id','coordinates','precount_mass','mean_base','covariance_base'}:
            raise Refusal('R84_COMPONENT_SCHEMA')
        if type(row['id']) is not str or not row['id'] or row['id'] in seen:raise Refusal('R84_DUPLICATE_ORIGIN')
        seen.add(row['id'])
        names=row['coordinates'];d=len(names)
        if type(names) is not list or not (6<=d<=MAX_COORDS) or len(set(names))!=d or names[:5]!=common[:5] or names[-1]!=common[-1]:
            raise Refusal('R84_BAD_GAUSSIAN_COORDINATES')
        m=_array(row['mean_base'],d,'MEAN');P=_covariance(row['covariance_base'],d)
        b=[I.x(0) for _ in range(d)]
        co=data['count_coefficients']
        if type(co) is not dict or set(co)!={'F1','Z','Q_OPERATOR_E1'}:raise Refusal('R84_BAD_PROJECTION_BASIS')
        b[1]=I.x(co['F1']);b[2]=I.x(co['Z']);b[-1]=I.x(co['Q_OPERATOR_E1'])
        mu=sum((b[i]*m[i] for i in range(d)),I.x(0))
        u=[sum((P[i][j]*b[j] for j in range(d)),I.x(0)) for i in range(d)]
        v=sum((b[i]*u[i] for i in range(d)),I.x(0))
        if v.l<=0:raise Refusal('R84_UNCERTIFIED_POSITIVE_PROJECTION')
        mom=_r83_upstream_robust_moments(c,mu,v)
        s=v.sqrt();direction=[t/s for t in u]
        z0,z1,z2=mom
        tmean=z1/z0;tsecond=z2/z0
        if (tsecond-tmean*tmean).l<=0:raise Refusal('R84_UNCERTIFIED_TILT_VARIANCE')
        mass=I.bounds(row['precount_mass']['lo'],row['precount_mass']['hi'])
        if mass.l<=0:raise Refusal('R84_UNCERTIFIED_PRECOUNT_MASS')
        W=mass*z0
        sel=[0,1,2,3,4,d-1]
        em=[m[j]+direction[j]*tmean for j in sel]
        e2=[]
        for i in sel:
            cells=[]
            for j in sel:
                second=P[i][j]+m[i]*m[j]+(m[i]*direction[j]+direction[i]*m[j])*tmean+direction[i]*direction[j]*(tsecond-1)
                cells.append(second)
            e2.append(cells)
        enriched.append((row['id'],W,em,e2,mom))
    evidence=sum((t[1] for t in enriched),I.x(0))
    if evidence.l<=0:raise Refusal('R84_EVIDENCE_NOT_POSITIVE')
    weights=[r[1]/evidence for r in enriched]
    posterior_mean=[sum((weights[k]*enriched[k][2][j] for k in range(nrows)),I.x(0)) for j in range(6)]
    rawsecond=[[sum((weights[k]*enriched[k][3][i][j] for k in range(nrows)),I.x(0)) for j in range(6)] for i in range(6)]
    posterior_cov=[[rawsecond[i][j]-posterior_mean[i]*posterior_mean[j] for j in range(6)] for i in range(6)]
    for i in range(6):
        if posterior_cov[i][i].l<=0:raise Refusal('R84_POSTERIOR_VARIANCE_UNCERTIFIED')
    widths=[evidence.width(),* [v.width() for v in posterior_mean],*[t.width() for row in posterior_cov for t in row]]
    if max(widths)>maximum_width:raise Refusal('R84_MIXTURE_WIDTH_GATE')
    return {'schema':'FFBBP_P1P2_R84_CONDITIONAL_MIXTURE_PROPAGATION_REPORT_V1',
            'qualification':'CONDITIONAL_DOWNSTREAM_BOUNDS_ONLY',
            'upstream_gaussian_conditioning_certified':False,
            'upstream_origin_mass_certified':False,
            'r83_scalar_integral_scope':'FIXED_GAUSSIAN_PROJECTION_PLUS_LIPSCHITZ_UPSTREAM_ENVELOPE',
            'complete_hgco_error_certified':False,'real_sensor_calibration_certified':False,
            'production_authorized':False,'programme_release':'DENY_FULL_RELEASE',
            'source_case_sha256':data['source_case_sha256'],
            'common_coordinates':common,'component_count':nrows,
            'evidence_density':evidence.report(),
            'components':[{'id':r[0],'mass':r[1].report(),'posterior_probability':weights[i].report(),
                           'common_mean':[v.report() for v in r[2]]} for i,r in enumerate(enriched)],
            'common_posterior_mean':[v.report() for v in posterior_mean],
            'common_posterior_covariance':[[v.report() for v in row] for row in posterior_cov],
            'max_output_width':max(widths),'accepted_max_output_width':maximum_width}
