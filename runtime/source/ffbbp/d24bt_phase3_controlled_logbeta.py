"""D24BT Phase3: uniform, mathematically enclosed *replacement* log-Beta.

For exact binary64 source operands, this evaluator returns dyadic rational
intervals containing the REAL log-Beta density at THOSE native operands. It
never calls native log/log1p/lgamma to construct its interval. This is NOT a
proof of the numeric error made by Python's original libm, nor a certification
of the original history posterior, inverse CDF or any Janossy factor.

The gamma bound uses Binet's arctan integral and its alternating expansion;
logarithms use the exact rational atanh expansion. All rounded outputs are
outward dyadic at 2**160. The source-owner SHA is immutable.
"""
from __future__ import annotations
import math
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

SOURCE_OWNER='ffbbp/continuous_influence.py'
SOURCE_OWNER_SHA='ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc'
CLAIM='PRIVATE_SOFT_ONLY_CONTROLLED_REPLACEMENT_LOGBETA_NOT_ORIGINAL_NATIVE_LIBM'
BITS=160
SCALE=1<<BITS
LOG_TERMS=64
ATAN_TERMS=40
SHIFT=64
# Bernoulli B_{2n} /(2n*(2n-1)), n = 1..9, through z**-17.
STIRLING_TERMS=(Q(1,12),-Q(1,360),Q(1,1260),-Q(1,1680),
                Q(1,1188),-Q(691,360360),Q(1,156),
                -Q(3617,122400),Q(43867,244188))
# The first *omitted* Stirling term is negative. The true remainder lies in [-R,0].
REMAINDER_COEFF=Q(174611,125400)
class Refusal(ValueError):pass

def check_owner(root):
    src=Path(root)/SOURCE_OWNER
    if not src.is_file() or src.is_symlink() or sha256(src.read_bytes()).hexdigest()!=SOURCE_OWNER_SHA:
        raise Refusal('frozen source-owned Beta function missing/changed')
    return SOURCE_OWNER_SHA

def real_binary64(v):
    if type(v) is not float or not math.isfinite(v):
        raise Refusal('expected finite source binary64 operand')
    return Q.from_float(v)

def _scale_pow2(k):
    return Q(1<<k) if k>=0 else Q(1,1<<(-k))

def _outward(a,b):
    if a>b:raise Refusal('invalid rational enclosure')
    # floor for lower, ceil for upper; exact integer arithmetic only.
    return Q((a.numerator*SCALE)//a.denominator,SCALE),Q(-((-b.numerator*SCALE)//b.denominator),SCALE)

def _atan_inv_int(q,n=ATAN_TERMS):
    if type(q) is not int or q<2 or type(n) is not int or n!=ATAN_TERMS:raise Refusal('unregistered Machin term')
    summation=sum((Q((-1)**j,(2*j+1)*q**(2*j+1)) for j in range(n)),Q(0))
    rem=Q(1,(2*n+1)*q**(2*n+1))
    return (summation,summation+rem) if n%2==0 else (summation-rem,summation)

@lru_cache(maxsize=1)
def _pi_interval():
    a,b=_atan_inv_int(5),_atan_inv_int(239)
    lo,hi=16*a[0]-4*b[1],16*a[1]-4*b[0]
    if not Q(3)<lo<hi<Q(22,7):raise Refusal('Machin pi enclosure invalid')
    return lo,hi

@lru_cache(maxsize=8192)
def log_positive(q):
    """Encloses log(q) uniformly for source-legal positive dyadic arguments.

    Includes x as small as the least positive binary64 subnormal 2**-1074,
    which is a possible source W-coordinate. Larger inputs are bound by 2**128.
    """
    q=Q(q)
    if not _scale_pow2(-1074)<=q<=_scale_pow2(128):
        raise Refusal('positive logarithm argument outside proved source domain')
    k=q.numerator.bit_length()-q.denominator.bit_length()
    if q<_scale_pow2(k):k-=1
    if q>=_scale_pow2(k+1):k+=1
    y=q/_scale_pow2(k)
    if not Q(1)<=y<Q(2):raise Refusal('invalid log power-of-two reduction')
    def _atanh(z):
        if not Q(0)<=z<=Q(1,3):raise Refusal('atanh argument outside certified domain')
        p=z;val=Q(0)
        for j in range(LOG_TERMS):
            val+=Q(2)*p/Q(2*j+1)
            p*=z*z
        return val,val+Q(2)*p/(Q(2*LOG_TERMS+1)*(Q(1)-z*z))
    lr,ur=_atanh((y-1)/(y+1))
    l2,u2=_atanh(Q(1,3))
    bounds=(lr+k*l2,ur+k*u2) if k>=0 else (lr+k*u2,ur+k*l2)
    return _outward(*bounds)

@lru_cache(maxsize=1)
def _log_two_pi():
    plo,phi=_pi_interval()
    return log_positive(2*plo)[0],log_positive(2*phi)[1]

@lru_cache(maxsize=8192)
def log_gamma_positive(q):
    """Mathematical log Gamma interval for a source-shape in [2,16].

    Gamma recurrence shifts q by 64. Alternating Binet/Stirling remainder
    after z**-17 lies between -174611/(125400*z**19) and zero for z>0.
    This statement is about *real Gamma*, not host math.lgamma.
    """
    q=Q(q)
    if not Q(2)<=q<=Q(16):raise Refusal('Gamma operand outside verified [2,16] source range')
    z=q+SHIFT
    lz,uz=log_positive(z)
    lp,up=_log_two_pi()
    stir=sum((c/z**(2*i+1) for i,c in enumerate(STIRLING_TERMS)),Q(0))
    err=REMAINDER_COEFF/z**19
    low=(z-Q(1,2))*lz-z+lp/2+stir-err
    high=(z-Q(1,2))*uz-z+up/2+stir
    a,b=_outward(low,high)
    for j in range(SHIFT):
        ll,lh=log_positive(q+j)
        a-=lh;b-=ll
    if a>=b:raise Refusal('empty gamma interval')
    return a,b

@lru_cache(maxsize=1)
def uniform_width_certificate():
    """Input-independent rational interval-width certificate.

    Each positive-source log input lies within [2**-1074,2**128].
    For gamma recurrence, q+j in [2,80), so |k|<=6, and z<=80.
    The rounded interval endpoints have at most two 2**-BITS losses.
    """
    t=Q(1,3)
    tail=Q(2)*t**(2*LOG_TERMS+1)/(Q(2*LOG_TERMS+1)*(1-t*t))
    lg=Q(1075)*tail+Q(2,SCALE)
    lc=Q(8)*tail+Q(2,SCALE) # power-of-2 k within 0..7 for [2,80]
    p_lo,p_hi=_pi_interval()
    # pi>3, log ratio<=delta_pi/pi_lo<delta_pi/3.
    pi_width=p_hi-p_lo
    gg=(Q(80)*lc + (lc+pi_width/Q(3))/2 +
        REMAINDER_COEFF/Q(66)**19 + Q(2,SCALE) + SHIFT*lc)
    b=Q(30)*lg+Q(3)*gg+Q(2,SCALE) # final log-Beta dyadic outward rounding
    # Any two native coefficient (a-1),(b-1) are positive <=15.
    if b>=Q(1,2**100):raise Refusal('uniform log-Beta interval width fails the 2**-100 admission bound')
    return {'ln_width_general':lg,'ln_width_gamma_region':lc,
            'pi_interval_width':pi_width,'gamma_width_upper':gg,
            'logbeta_width_upper':b,'declared_logbeta_width_cap':Q(1,2**100)}

def logbeta_interval(x,a,b):
    """Real logBeta(x|a,b), with ORIGINAL already-rounded binary64 operands.

    x,a,b are exactly the source values; e.g. source computes the native
    shapes, native (a-1), native (b-1), and native (a+b) before calling here.
    Thus the returned interval encloses an alternative controlled evaluation
    of those operands, not the original final native floating log-pdf.
    """
    xx,aa,bb=map(real_binary64,(x,a,b))
    if not (Q(0)<xx<Q(1) and Q(2)<=aa<=Q(16) and Q(2)<=bb<=Q(16)):
        raise Refusal('original source Beta density outside admitted interior/shape domain')
    coefficient_a=real_binary64(a-1.0)
    coefficient_b=real_binary64(b-1.0)
    source_sum=float(a+b)
    ss=real_binary64(source_sum)
    if not Q(2)<=ss<=Q(16):raise Refusal('source a+b Gamma operand outside admitted domain')
    xl,xh=log_positive(xx)
    yl,yh=log_positive(Q(1)-xx) # exact-real log1p(-source-x)
    al,ah=log_gamma_positive(aa)
    bl,bh=log_gamma_positive(bb)
    sl,sh=log_gamma_positive(ss)
    low=coefficient_a*xl+coefficient_b*yl+sl-ah-bh
    high=coefficient_a*xh+coefficient_b*yh+sh-al-bl
    low,high=_outward(low,high)
    if not low<high:raise Refusal('invalid controlled logBeta interval')
    if high-low>uniform_width_certificate()['declared_logbeta_width_cap']:
        raise Refusal('logBeta bound exceeded globally established cap')
    return low,high

def outward_binary64(low,high):
    if low>high:raise Refusal('reversed controlled output interval')
    a=float(low);b=float(high)
    if not math.isfinite(a) or not math.isfinite(b):raise Refusal('binary64 output overflow')
    while Q.from_float(a)>low:a=math.nextafter(a,-math.inf)
    while Q.from_float(b)<high:b=math.nextafter(b,math.inf)
    return a,b
