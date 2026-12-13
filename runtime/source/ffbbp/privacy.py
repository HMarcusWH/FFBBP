"""Working privacy primitives with narrow, explicit threat models.

Encrypted recall uses additive Paillier, NOT CKKS: encrypted query plus encrypted
query norm against a plaintext prototype bank. This is a functional alternative
when a CKKS dependency is unavailable, not a claim to meet CKKS throughput or
production cryptographic qualification. No secret key reaches the server.

DP release is only a clipped, per-entity aggregate under add/remove-one-entity
adjacency. It does NOT claim DP for arbitrary posterior fitting or track release.
"""
from __future__ import annotations
from dataclasses import dataclass
import math,secrets,hashlib
import numpy as np
from cryptography.hazmat.primitives.asymmetric import rsa
from .common import Refusal,digest

@dataclass(frozen=True)
class PaillierPublic:
    n:int
    @property
    def n2(self):return self.n*self.n
    def validate_cipher(self,c):
        if type(c) is not int or not 0<c<self.n2 or math.gcd(c,self.n)!=1:raise Refusal('invalid Paillier ciphertext')
    def encrypt(self,m:int):
        if type(m) is not int or abs(m)>=self.n//3:raise Refusal('plaintext outside signed encoding range')
        while True:
            r=secrets.randbelow(self.n-1)+1
            if math.gcd(r,self.n)==1:break
        return ((1+self.n*(m%self.n))*pow(r,self.n,self.n2))%self.n2
    def mul_plain(self,c,k):
        self.validate_cipher(c);return pow(c,int(k),self.n2)

@dataclass
class PaillierPrivate:
    public:PaillierPublic
    lam:int
    mu:int
    @classmethod
    def generate(cls,bits=2048):
        if bits<2048:raise Refusal('minimum 2048-bit modulus')
        while True:
            numbers=rsa.generate_private_key(public_exponent=65537,key_size=bits).private_numbers()
            p,q=numbers.p,numbers.q;n=p*q;lam=math.lcm(p-1,q-1)
            if math.gcd(lam,n)==1:return cls(PaillierPublic(n),lam,pow(lam,-1,n))
    def decrypt(self,c):
        self.public.validate_cipher(c);n=self.public.n
        u=pow(c,self.lam,n*n);m=(((u-1)//n)*self.mu)%n
        return m-n if m>n//2 else m


def _recall_encoding(public, dimension, scale, bound):
    """Integer score cap following the same ties-to-even quantizer as both encoders."""
    if type(dimension) is not int or dimension < 1 or type(scale) is not int or scale < 1:
        raise Refusal('recall encoding')
    if type(bound) not in (float, int):
        raise Refusal('recall encoding')
    try:
        bound = float(bound)
        if not math.isfinite(bound) or bound <= 0:
            raise Refusal('recall encoding')
        extent = round(bound * scale)
    except OverflowError as exc:
        raise Refusal('recall encoding') from exc
    # round is monotone and odd. The largest per-coordinate difference is 2*extent.
    maximum = 4 * dimension * extent**2
    if maximum >= public.n//3:
        raise Refusal('distance overflow margin')
    return bound, maximum


class EncryptedRecallClient:
    def __init__(self,key:PaillierPrivate,dimension:int,scale=10000,bound=20.):
        self.bound,self.max_distance = _recall_encoding(key.public, dimension, scale, bound)
        self.key=key;self.dimension=dimension;self.scale=scale;self.pending=set()
    def query(self,vector):
        q=np.asarray(vector,float)
        if q.shape!=(self.dimension,) or not np.all(np.isfinite(q)) or np.max(np.abs(q))>self.bound:raise Refusal('query bound')
        z=[int(round(float(x)*self.scale)) for x in q]
        if len(self.pending)>=10000:raise Refusal('too many outstanding encrypted queries')
        nonce=secrets.token_hex(16);self.pending.add(nonce)
        return {'scheme':'PAILLIER_SIGNED_INTEGER_DISTANCE_V1','key_id':digest({'n':str(self.key.public.n)}),'nonce':nonce,
          'dimension':self.dimension,'scale':self.scale,'bound':self.bound,'ciphertext':[str(self.key.public.encrypt(x)) for x in z],
          'norm_ciphertext':str(self.key.public.encrypt(sum(x*x for x in z)))}
    def decrypt_scores(self,response,k):
        if response.get('scheme')!='PAILLIER_SIGNED_INTEGER_DISTANCE_V1' or response.get('nonce') not in self.pending:raise Refusal('unknown/replayed encrypted response context')
        if k<1 or k>len(response['scores']):raise Refusal('shortlist size')
        scores=[self.key.decrypt(int(c)) for c in response['scores']]
        if any(not 0<=s<=self.max_distance for s in scores):raise Refusal('malformed/out-of-range server score')
        idx=sorted(range(len(scores)),key=lambda i:(scores[i],i))[:k]
        self.pending.remove(response['nonce'])
        return {'indices':idx,'squared_distances':[scores[i]/self.scale**2 for i in idx],
          'quantization_distance_squared_error_bound':4*self.dimension*self.bound/self.scale+self.dimension/self.scale**2,
          'privacy_scope':'query content only; plaintext database; shortlist/access pattern not hidden; not DP'}


class EncryptedRecallServer:
    def __init__(self,public:PaillierPublic,prototypes,scale=10000,bound=20.,max_candidates=10000):
        Z=np.asarray(prototypes,float)
        if Z.ndim!=2 or not Z.size or len(Z)>max_candidates:raise Refusal('prototype bank')
        bound,_ = _recall_encoding(public, Z.shape[1], scale, bound)
        if not np.all(np.isfinite(Z)) or np.max(np.abs(Z))>bound:raise Refusal('prototype bank')
        self.public=public;self.Z=[[int(round(float(v)*scale)) for v in r] for r in Z];self.scale=scale;self.bound=bound;self.dimension=Z.shape[1];self.nonces=set()
    def evaluate(self,query):
        if query['scheme']!='PAILLIER_SIGNED_INTEGER_DISTANCE_V1' or query['key_id']!=digest({'n':str(self.public.n)}) or query['dimension']!=self.dimension or query['scale']!=self.scale or query['bound']!=self.bound:raise Refusal('encrypted query context mismatch')
        if query['nonce'] in self.nonces:raise Refusal('encrypted query replay')
        if len(self.nonces)>100000:raise Refusal('query epoch exhausted; rotate/restart under audited policy')
        c=[int(x) for x in query['ciphertext']];norm=int(query['norm_ciphertext'])
        if len(c)!=self.dimension:raise Refusal('ciphertext dimension')
        for x in c+[norm]:self.public.validate_cipher(x)
        scores=[]
        for z in self.Z:
            out=norm
            for cipher,v in zip(c,z):out=(out*self.public.mul_plain(cipher,-2*v))%self.public.n2
            out=(out*(1+self.public.n*(sum(v*v for v in z)%self.public.n)))%self.public.n2
            scores.append(str(out))
        self.nonces.add(query['nonce'])
        return {'nonce':query['nonce'],'scores':scores,'scheme':query['scheme']}


def private_entity_sum(contributions,clip_l1,epsilon,total_budget,store,budget_id,dimension=None):
    """Pure-epsilon Laplace mechanism, one vector per entity, sequential budget.

Sensitivity <=clip_l1 under add/remove-one-entity adjacency. Repeated records must
be aggregated per entity BEFORE this API. No pseudo-DP noise is added to arbitrary
posterior values. Exact real Laplace proof; finite-float sampling is not audited DP.
"""
    if clip_l1<=0 or epsilon<=0 or not np.isfinite(clip_l1+epsilon+total_budget):raise Refusal('DP parameters')
    if dimension is not None and (type(dimension) is not int or dimension<1):raise Refusal('public release dimension')
    values=np.asarray(list(contributions.values()),float) if contributions else np.zeros((0,dimension or 0))
    if values.ndim!=2 or values.shape[1]<1 or not np.all(np.isfinite(values)) or (dimension is not None and values.shape[1]!=dimension):raise Refusal('entity contribution matrix; empty input needs public dimension')
    norm=np.sum(np.abs(values),axis=1);factor=np.minimum(1.,clip_l1/np.maximum(norm,1e-300));total=(values*factor[:,None]).sum(axis=0)
    used=store.reserve_epsilon(budget_id,epsilon,total_budget)
    noise=[]
    for _ in range(values.shape[1]):
        # CSPRNG, never the deterministic inference RNG.
        u=(secrets.randbelow((1<<53)-1)+1)/2**53-.5
        noise.append(-clip_l1/epsilon*math.copysign(1.,u)*math.log1p(-2*abs(u)))
    return {'value':(total+noise).tolist(),'epsilon_this_release':epsilon,'epsilon_composed':used,'delta':0.,
      'adjacency':'add/remove one entity vector after per-entity L1 clipping','floating_sampling_audit':False}
