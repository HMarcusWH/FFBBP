"""Normalized conditional Poisson/multi-object model with finite physical states.

There is no hard-coded scan, state, mark, or field dimension. Populations have
unbounded Poisson cardinality. Continuous marks are Gaussian; field links affect
birth, survival, motion, detection and emission. Conditional independence is part
of this model, not a claim about real observations.
"""
from __future__ import annotations
import copy, math, json
import numpy as np
from scipy.special import expit, logit, softmax
from .common import Refusal, NumericInconclusive, check_rows, digest, canonical

MEASURE='FINITE_SET_LEBESGUE_1_OVER_N_FACTORIAL_V1'

class Model:
    def __init__(self,specification:dict):
        self._spec_bytes=canonical(specification)
        required={'id','version','observation_measure','birth','survival','detection','transition','means','covariances','field_response','birth_response','survival_response','detection_response','motion_response','clutter_rate','clutter_weights','clutter_means','clutter_covariances','field_prior','clip_scale'}
        if set(specification)!=required:raise Refusal(f'model fields: {sorted(set(specification)^required)}')
        if specification['observation_measure']!=MEASURE:raise Refusal('observation measure mismatch')
        self.id=str(specification['id']);self.version=str(specification['version'])
        if not self.id or not self.version:raise Refusal('model id/version')
        self._field_prior_bytes=canonical(specification['field_prior'])
        for n in required-{'id','version','observation_measure','field_prior','clip_scale','clutter_rate'}:
            a=np.asarray(specification[n],float).copy()
            if not np.all(np.isfinite(a)):raise Refusal(n+': nonfinite')
            a=np.frombuffer(a.tobytes(),dtype=a.dtype).reshape(a.shape);setattr(self,n,a)
        if self.means.ndim!=2 or min(self.means.shape)<1:raise Refusal('means shape')
        self.D,self.M=self.means.shape
        if self.field_response.ndim!=3:raise Refusal('field_response shape')
        self.K=self.field_response.shape[-1]
        if self.K<1:raise Refusal('field dimension')
        shapes={'survival':(self.D,),'detection':(self.D,),'transition':(self.D,self.D),'covariances':(self.D,self.M,self.M),'field_response':(self.D,self.M,self.K),'birth_response':(self.D,self.K),'survival_response':(self.D,self.K),'detection_response':(self.D,self.K),'motion_response':(self.D,self.D,self.K)}
        for n,s in shapes.items():
            if getattr(self,n).shape!=s:raise Refusal(f'{n}: expected {s}')
        if self.birth.ndim!=2 or self.birth.shape[1]!=self.D or len(self.birth)<1 or np.any(self.birth<0):raise Refusal('birth: one stationary row or one row per scan')
        for n in ('survival','detection'):
            if np.any((getattr(self,n)<0)|(getattr(self,n)>1)):raise Refusal(n)
        check_rows(self.transition,'transition')
        self.clutter_rate=float(specification['clutter_rate']);self.clip_scale=float(specification['clip_scale'])
        if not (math.isfinite(self.clutter_rate) and self.clutter_rate>=0 and math.isfinite(self.clip_scale) and self.clip_scale>0):raise Refusal('clutter/clip')
        c=len(self.clutter_weights)
        if c<1 or self.clutter_means.shape!=(c,self.M) or self.clutter_covariances.shape!=(c,self.M,self.M):raise Refusal('clutter shapes')
        check_rows(self.clutter_weights,'clutter weights')
        for n in ('covariances','clutter_covariances'):
            for a in getattr(self,n):
                if not np.allclose(a,a.T,atol=1e-14):raise Refusal('asymmetric covariance')
                try:np.linalg.cholesky(a)
                except np.linalg.LinAlgError as e:raise Refusal('non-positive covariance') from e
        self._validate_prior()
        self.digest=digest(self.to_dict())
        self._sealed=True

    def __setattr__(self,name,value):
        if getattr(self,'_sealed',False):raise Refusal('model is frozen; construct a new version')
        object.__setattr__(self,name,value)
    def __deepcopy__(self,memo):return self
    @property
    def field_prior(self):return json.loads(self._field_prior_bytes)

    def _validate_prior(self):
        p=self.field_prior
        if p.get('kind')=='gaussian_ar':
            if set(p)!={'kind','mean','covariance','transition','drift','process_covariance'}:raise Refusal('field prior schema')
            for n,s in [('mean',(self.K,)),('covariance',(self.K,self.K)),('transition',(self.K,self.K)),('drift',(self.K,)),('process_covariance',(self.K,self.K))]:
                a=np.asarray(p[n],float)
                if a.shape!=s or not np.all(np.isfinite(a)):raise Refusal('field prior '+n)
            for n in ('covariance','process_covariance'):
                a=np.asarray(p[n],float)
                if not np.allclose(a,a.T):raise Refusal('field covariance asymmetric')
                try:np.linalg.cholesky(a)
                except np.linalg.LinAlgError as e:raise Refusal('field covariance not positive') from e
        elif p.get('kind')=='finite_markov':
            if set(p)!={'kind','values','initial','transition'}:raise Refusal('finite prior schema')
            v=np.asarray(p['values'],float);a=np.asarray(p['initial'],float);q=np.asarray(p['transition'],float)
            if v.ndim!=2 or v.shape[1]!=self.K or a.shape!=(len(v),) or q.shape!=(len(v),len(v)) or not np.all(np.isfinite(v)):raise Refusal('finite prior shapes')
            if len({tuple(row) for row in v})!=len(v):raise Refusal('finite field values must be distinct')
            check_rows(a,'initial');check_rows(q,'field transition')
        else:raise Refusal('unsupported field prior')

    def to_dict(self):return json.loads(self._spec_bytes)

    def parameters(self,t:int,field,active:bool=True,detection_scale:float=1.0,clutter_scale:float=1.0):
        f=np.asarray(field,float)
        if f.shape!=(self.K,) or not np.all(np.isfinite(f)):raise Refusal('field value')
        if not 0<=detection_scale<=1 or not math.isfinite(clutter_scale) or clutter_scale<0:raise Refusal('sensor probability/intensity scale')
        b=0 if len(self.birth)==1 else t
        if b>=len(self.birth):raise Refusal('explicit birth schedule exhausted')
        h=self.clip_scale*np.tanh(f/self.clip_scale)
        with np.errstate(over='raise',invalid='raise'):
            try:beta=self.birth[b]*np.exp(self.birth_response@h)
            except FloatingPointError as e:raise NumericInconclusive('birth link overflow') from e
        def link(base,response):
            z=np.zeros_like(base);mask=(base>0)&(base<1)
            z[base==1]=1;z[mask]=expit(logit(base[mask])+response[mask]@h)
            if np.any((z[mask]==0)|(z[mask]==1)):raise NumericInconclusive('binary64 sigmoid saturation; strengthen numeric backend')
            return z
        survival=link(self.survival,self.survival_response)
        detection=link(self.detection,self.detection_response)*detection_scale*(1 if active else 0)
        with np.errstate(divide='ignore'):logs=np.log(self.transition)
        transition=softmax(logs+np.einsum('ijk,k->ij',self.motion_response,h),axis=1)
        means=self.means+np.einsum('imk,k->im',self.field_response,f)
        if np.any((self.birth[b]>0)&(beta==0)) or np.any((self.transition>0)&(transition==0)) or not np.all(np.isfinite(means)) or not np.all(np.isfinite(transition)):raise NumericInconclusive('binary64 link range exhausted')
        return beta,survival,transition,detection,means,self.clutter_rate*clutter_scale*(1 if active else 0)

    @staticmethod
    def density(y,mean,cov):
        d=np.asarray(y,float)-mean
        sign,logdet=np.linalg.slogdet(cov)
        if sign<=0:raise Refusal('covariance')
        log_density=-.5*(len(d)*math.log(2*math.pi)+logdet+float(d@np.linalg.solve(cov,d)))
        if not math.isfinite(log_density):raise NumericInconclusive('nonfinite Gaussian log density')
        try:value=math.exp(log_density)
        except OverflowError as e:raise NumericInconclusive('Gaussian density overflow') from e
        if value<=0 or not math.isfinite(value):raise NumericInconclusive('Gaussian density range exhausted; not a zero-support observation')
        return value

    def emission(self,y,means,extra_cov=None):
        y=np.asarray(y,float)
        if y.shape!=(self.M,) or not np.all(np.isfinite(y)):raise Refusal('mark dimension or nonfinite')
        extra=np.zeros((self.M,self.M)) if extra_cov is None else np.asarray(extra_cov,float)
        return np.array([self.density(y,means[x],self.covariances[x]+extra) for x in range(self.D)])

    def clutter_density(self,y,rate,extra_cov=None):
        extra=np.zeros((self.M,self.M)) if extra_cov is None else np.asarray(extra_cov,float)
        return rate*math.fsum(float(w)*self.density(y,m,c+extra) for w,m,c in zip(self.clutter_weights,self.clutter_means,self.clutter_covariances))

    def sample_field(self,rng,previous=None):
        p=self.field_prior
        if p['kind']=='gaussian_ar':
            if previous is None:mean=np.asarray(p['mean']);cov=p['covariance']
            else:mean=np.asarray(p['transition'])@previous+np.asarray(p['drift']);cov=p['process_covariance']
            return rng.multivariate_normal(mean,cov)
        v=np.asarray(p['values'])
        if previous is None:weights=p['initial']
        else:
            i=np.where(np.all(v==previous,axis=1))[0]
            if len(i)!=1:raise Refusal('nonunique/unknown finite field value')
            weights=p['transition'][int(i[0])]
        return v[int(rng.choice(len(v),p=weights))].copy()


def example_model(D=2,M=1,K=1,finite=True):
    if min(D,M,K)<1:raise Refusal('dimension')
    q=np.full((D,D),.2/D);q+=np.eye(D)*.8
    spec=dict(id='shared_field',version='2.0-runtime.1',observation_measure=MEASURE,
      birth=[[.25/D]*D],survival=[.82]*D,detection=[.75]*D,transition=q.tolist(),
      means=[[float(x)+.2*j for j in range(M)] for x in range(D)],
      covariances=[(np.eye(M)*.2).tolist() for _ in range(D)],
      field_response=np.full((D,M,K),.5/K).tolist(),birth_response=np.full((D,K),.15/K).tolist(),
      survival_response=np.full((D,K),.12/K).tolist(),detection_response=np.full((D,K),.2/K).tolist(),
      motion_response=np.zeros((D,D,K)).tolist(),clutter_rate=.15,clutter_weights=[1.],
      clutter_means=[[0.]*M],clutter_covariances=[(np.eye(M)*4).tolist()],clip_scale=2.)
    if finite:spec['field_prior']={'kind':'finite_markov','values':[[-.7]*K,[.7]*K],'initial':[.5,.5],'transition':[[.8,.2],[.2,.8]]}
    else:spec['field_prior']={'kind':'gaussian_ar','mean':[0.]*K,'covariance':np.eye(K).tolist(),'transition':(np.eye(K)*.8).tolist(),'drift':[0.]*K,'process_covariance':(np.eye(K)*.3).tolist()}
    return Model(spec)
