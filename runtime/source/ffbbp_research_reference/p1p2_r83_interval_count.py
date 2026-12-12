"""R8.3: bounded, separately implemented conditional Poisson--Gaussian integral.

This module does NOT certify R8.0's upstream Gaussian conditioning, source law,
H-origin enumeration, floating-point matrix algebra or whole posterior. It gives
analytic upper bounds for Gaussian-tail and composite Simpson truncation errors
and interval-evaluated Simpson sums for *fixed binary64* mu/variance/coefficients.

The interval claim is conditional on mpmath.iv's outward-rounded operations.
The proof of the Simpson fourth-derivative bound is in the accompanying contract.
"""
from __future__ import annotations
from fractions import Fraction as Q
from math import factorial, isqrt, isfinite
from mpmath import iv

SCHEMA='FFBBP_P1P2_R83_SCALAR_POISSON_GAUSSIAN_INTERVAL_V1'
RELEASE='DENY_FULL_RELEASE'
class Refusal(ValueError):pass

def _add(*arrays):
    result=[Q(0)]*max(len(x) for x in arrays)
    for arr in arrays:
        for k,z in enumerate(arr):result[k]+=z
    return result

def _mul(a,b):
    out=[Q(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):out[i+j]+=x*y
    return out

def _scale(a,x):return [Q(x)*t for t in a]

def _upper_sqrt_exact_binary64(v,scale=10000):
    if type(v) is not float or not isfinite(v) or v<=0:raise Refusal('R83_VARIANCE_NONPOSITIVE_OR_NONBINARY64')
    q=Q(*v.as_integer_ratio()); k=isqrt((q.numerator*scale*scale)//q.denominator)
    if Q(k*k,scale*scale)<q:k+=1
    result=Q(k,scale)
    assert result*result>=q
    return result

def _fourth_derivative_bound(k,n,s_upper,T=10):
    """Rational bound for sup_{|t|<=T}|(t^k*phi(t)*Pois(n|E*exp(a+s*t)))''''|.

    Uses phi(t) < 2/5 and Pois(n|lambda)*lambda^j <= (n+j)^j
    for any lambda>=0, valid independent of exposure and offset.
    """
    if k not in (0,1,2) or not (type(n) is int and 0<=n<=5):raise Refusal('R83_BAD_MOMENT_OR_COUNT')
    S=Q(s_upper); T=Q(T)
    A=[T+S*n,S];B=[Q(1),S*S]; C=[Q(0),S**3]; D=[Q(0),S**4]
    A2=_mul(A,A)
    G2=_add(A2,B)
    G3=_add(_mul(A2,A),_scale(_mul(A,B),3),C)
    G4=_add(_mul(A2,A2),_scale(_mul(A2,B),6),_scale(_mul(B,B),3),_scale(_mul(A,C),4),D)
    P=[G4,_add(_scale(G4,T),_scale(G3,4)),_add(_scale(G4,T*T),_scale(G3,8*T),_scale(G2,12))][k]
    return Q(2,5)*sum(coef*(n+j)**j for j,coef in enumerate(P))

def _tail_upper(k,T=10):
    # e^50 >= sum_{j=0}^{100} 50^j/j!, and phi(10)<exp(-50)/2.
    if T!=10:raise Refusal('R83_ONLY_CERTIFIED_T_10')
    e50lower=sum((Q(50)**j)/factorial(j) for j in range(101))
    if k==0:return Q(1,10)/e50lower
    if k==1:return Q(1)/e50lower
    if k==2:return Q(101,10)/e50lower
    raise Refusal('R83_BAD_MOMENT')

def _mpf_endpoint_to_q(a):
    sign,mantissa,exponent,bitcount=a
    if bitcount<0:raise Refusal('R83_NONFINITE_INTERVAL_ENDPOINT')
    n=-mantissa if sign else mantissa
    return Q(n*(2**exponent)) if exponent>=0 else Q(n,2**(-exponent))

def _iv_q(q):
    q=Q(q)
    return iv.mpf(q.numerator)/iv.mpf(q.denominator)

def _bounds_of_iv(x):
    a,b=x._mpi_
    return (_mpf_endpoint_to_q(a),_mpf_endpoint_to_q(b))

def _to_iv_interval(pair):
    lo,hi=pair
    if lo>hi:raise Refusal('R83_REVERSED_ENCLOSURE')
    # Using | on interval objects is not defined; constructor from rational endpoints
    # constructed by evaluating the ratio directly with outward rounding.
    return iv.mpf([str(float(lo)),str(float(hi))])

def integrate(*,mu:float,variance:float,exposure:float,log_rate:float,field_offset:float,count:int,
              N:int=16384,dps:int=55,tail_T:int=10,max_normalized_width:float=0.00001):
    """Compute enclosure for E[t^k Pois(n|exposure exp(log_rate+offset+mu+sqrt(v)t))].

    Inputs are taken as *exact binary64 floats*. The Simpson central sum is
    interval-evaluated with mpmath.iv at >=40 decimal digits. A rational,
    analytically proven Simpson-remainder bound and Gaussian tail are added.
    """
    values=(mu,variance,exposure,log_rate,field_offset,max_normalized_width)
    if any(type(x) is not float or not isfinite(x) for x in values):raise Refusal('R83_REQUIRES_FINITE_BINARY64_INPUTS')
    if not (0<variance<=16 and 0<exposure<=3 and -25<=mu<=25 and -3<=log_rate<=1.5 and -1<=field_offset<=1):
        raise Refusal('R83_BOUND_INPUT_SUPPORT')
    if type(count) is not int or not(0<=count<=5):raise Refusal('R83_BAD_COUNT')
    if type(N) is not int or N not in (2048,4096,8192,16384,32768,65536):raise Refusal('R83_UNSUPPORTED_MESH')
    if type(dps) is not int or not(40<=dps<=100):raise Refusal('R83_PRECISION_SUPPORT')
    if not(0<max_normalized_width<=1):raise Refusal('R83_BAD_WIDTH_GATE')
    iv.dps=dps
    T=tail_T
    if T!=10:raise Refusal('R83_UNSUPPORTED_TAIL_CUTOFF')
    S=_upper_sqrt_exact_binary64(variance)
    simpson_error=[Q(2*T,180)*Q(2*T,N)**4*_fourth_derivative_bound(k,count,S,T) for k in range(3)]
    tail_error=[_tail_upper(k,T) for k in range(3)]
    v=iv.mpf(variance); sq=iv.sqrt(v)
    shift=iv.mpf(log_rate)+iv.mpf(field_offset)+iv.mpf(mu)
    exp=iv.mpf(exposure)
    denom=iv.sqrt(2*iv.pi)
    norm=factorial(count)
    factors=[iv.mpf(0),iv.mpf(0),iv.mpf(0)]
    step=Q(2*T,N)
    for i in range(N+1):
        t=-T+float(step*i)
        if Q(*t.as_integer_ratio())!=Q(-T)+step*i:
            raise Refusal('R83_NONEXACT_MESH_NODE')
        z=iv.mpf(t)
        lam=exp*iv.exp(shift+sq*z)
        kernel=iv.exp(-z*z/2)/denom *iv.exp(-lam)*(lam**count)/norm
        w=1 if i==0 or i==N else (4 if i%2 else 2)
        v0=kernel*w
        factors[0]+=v0
        factors[1]+=v0*z
        factors[2]+=v0*z*z
    hscale=_iv_q(Q(2*T,3*N))
    moment_intervals=[];rational_bounds=[]
    for k in range(3):
        error=simpson_error[k]+tail_error[k]
        interval=factors[k]*hscale
        # error bounds are themselves represented outward via iv.
        interval+=iv.mpf([-1,1])*_iv_q(error)
        lo,hi=_bounds_of_iv(interval)
        rational_bounds.append((lo,hi))
        moment_intervals.append(interval)
    if rational_bounds[0][0]<=0:raise Refusal('R83_LOWER_EVIDENCE_NONPOSITIVE')
    m0,m1,m2=moment_intervals
    mean_t=m1/m0
    variance_t=m2/m0-mean_t*mean_t
    if _bounds_of_iv(variance_t)[0]<=0:raise Refusal('R83_VARIANCE_NOT_CERTIFIED_POSITIVE')
    normalized=[mean_t,variance_t]
    maxwidth=max(float(hi-lo) for lo,hi in (_bounds_of_iv(x) for x in normalized))
    if maxwidth>max_normalized_width:raise Refusal('R83_CERTIFIED_WIDTH_OVER_GATE')
    def pack(x):
        lo,hi=_bounds_of_iv(x)
        return {'lo':str(lo.numerator)+'/'+str(lo.denominator),
                'hi':str(hi.numerator)+'/'+str(hi.denominator),
                'approx_mid':float((lo+hi)/2),'width':float(hi-lo)}
    return {
        'schema':SCHEMA,'release':RELEASE,'scope':'FIXED_BINARY64_GAUSSIAN_PROJECTION_SCALAR_POISSON_TILT_ONLY',
        'upstream_matrix_certified':False,'whole_hgco_posterior_certified':False,'real_sensor_calibration_certified':False,
        'input_hex':{k:v.hex() for k,v in [('mu',mu),('variance',variance),('exposure',exposure),('log_rate',log_rate),('field_offset',field_offset)]},
        'count':count,'N':N,'T':T,'dps':dps,'s_upper_rational':str(S),
        'moments':{str(k):pack(val) for k,val in enumerate(moment_intervals)},
        'normalized_t_mean':pack(mean_t),'normalized_t_variance':pack(variance_t),
        'analytic_bounds':{str(k):{'simpson':str(simpson_error[k]),'tail':str(tail_error[k])} for k in range(3)},
        'accepted_max_normalized_width':max_normalized_width,
    }
