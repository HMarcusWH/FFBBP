"""Continuous-object, conditionally linear-Gaussian PMBM model.

Field uncertainty affects Poisson births, Gaussian birth means, survival,
transition matrix/forcing, detection and observation offsets. Conditional on the
field path, survival and detection are spatially uniform; this restriction is
explicit and keeps the Gaussian trajectory component calculations exact. More
general state-dependent detection is handled only in the finite-state family.
"""
from __future__ import annotations
import copy,math,json
import numpy as np
from scipy.special import expit,logit
from .model import Model,MEASURE
from .common import Refusal,NumericInconclusive,check_rows,digest,canonical

class GaussianModel:
    object_space='continuous_gaussian'
    __setattr__=Model.__setattr__
    __deepcopy__=Model.__deepcopy__
    field_prior=Model.field_prior
    _validate_prior=Model._validate_prior
    sample_field=Model.sample_field
    density=staticmethod(Model.density)
    def __init__(self,specification):
        s=copy.deepcopy(specification);self._spec_bytes=canonical(s)
        needed={'model_family','id','version','observation_measure','birth','birth_means','birth_covariances','birth_response','birth_mean_response','survival','survival_response','detection','detection_response','transition','motion_response','motion_field_forcing','process_covariance','observation_matrix','observation_covariance','field_response','clutter_rate','clutter_weights','clutter_means','clutter_covariances','field_prior','clip_scale'}
        if set(s)!=needed or s['model_family']!='continuous_gaussian' or s['observation_measure']!=MEASURE:raise Refusal('continuous model schema')
        self.id=s['id'];self.version=s['version'];self._field_prior_bytes=canonical(s['field_prior'])
        for n in needed-{'id','version','model_family','observation_measure','field_prior','clip_scale','clutter_rate','survival','detection'}:
            a=np.asarray(s[n],float).copy()
            if not np.all(np.isfinite(a)):raise Refusal('nonfinite model '+n)
            a=np.frombuffer(a.tobytes(),dtype=a.dtype).reshape(a.shape);setattr(self,n,a)
        if self.birth_means.ndim!=2 or self.observation_matrix.ndim!=2:raise Refusal('continuous dimensions')
        B,self.X=self.birth_means.shape;self.M=self.observation_matrix.shape[0];self.D=self.X
        if self.field_response.ndim!=2:raise Refusal('observation field shape')
        self.K=self.field_response.shape[1]
        if min(B,self.X,self.M,self.K)<1:raise Refusal('zero dimension')
        shapes={'birth_covariances':(B,self.X,self.X),'birth_response':(B,self.K),'birth_mean_response':(B,self.X,self.K),
          'transition':(self.X,self.X),'motion_response':(self.X,self.X,self.K),'motion_field_forcing':(self.X,self.K),
          'process_covariance':(self.X,self.X),'observation_matrix':(self.M,self.X),'observation_covariance':(self.M,self.M),
          'field_response':(self.M,self.K),'survival_response':(self.K,),'detection_response':(self.K,)}
        for n,shape in shapes.items():
            if getattr(self,n).shape!=shape:raise Refusal('continuous shape '+n)
        if self.birth.ndim!=2 or self.birth.shape[1]!=B or len(self.birth)<1 or np.any(self.birth<0):raise Refusal('birth schedule')
        self.survival=float(s['survival']);self.detection=float(s['detection']);self.clip_scale=float(s['clip_scale']);self.clutter_rate=float(s['clutter_rate'])
        if not 0<=self.survival<=1 or not 0<=self.detection<=1 or not 0<self.clip_scale or not 0<=self.clutter_rate or not all(math.isfinite(x) for x in (self.survival,self.detection,self.clip_scale,self.clutter_rate)):raise Refusal('continuous scalar parameter')
        check_rows(self.clutter_weights,'clutter weights');C=len(self.clutter_weights)
        if self.clutter_means.shape!=(C,self.M) or self.clutter_covariances.shape!=(C,self.M,self.M):raise Refusal('clutter mixture shape')
        matrices=list(self.birth_covariances)+list(self.clutter_covariances)+[self.process_covariance,self.observation_covariance]
        for C in matrices:
            if not np.allclose(C,C.T,atol=1e-14):raise Refusal('covariance symmetry')
            try:np.linalg.cholesky(C)
            except np.linalg.LinAlgError as e:raise Refusal('positive definite covariance required') from e
        self._validate_prior();self.digest=digest(s);self._sealed=True
    def to_dict(self):return json.loads(self._spec_bytes)
    def parameters(self,t,f,active=True,detection_scale=1.,clutter_scale=1.):
        f=np.asarray(f,float)
        if f.shape!=(self.K,) or not np.all(np.isfinite(f)) or not 0<=detection_scale<=1 or not math.isfinite(clutter_scale) or clutter_scale<0:raise Refusal('continuous field/sensor parameter')
        h=self.clip_scale*np.tanh(f/self.clip_scale)
        def prob(p,g):
            if p in (0.,1.):return p
            q=float(expit(logit(p)+g@h))
            if q in (0.,1.) or not math.isfinite(q):raise NumericInconclusive('binary64 sigmoid saturation')
            return q
        b=0 if len(self.birth)==1 else t
        if b>=len(self.birth):raise Refusal('birth schedule exhausted')
        beta=self.birth[b]*np.exp(self.birth_response@h)
        if not np.all(np.isfinite(beta)) or np.any((self.birth[b]>0)&(beta==0)):raise NumericInconclusive('Gaussian-model birth numeric range')
        return {'beta':beta,'birth_means':self.birth_means+np.einsum('bxk,k->bx',self.birth_mean_response,f),
          'survival':prob(self.survival,self.survival_response),'detection':prob(self.detection,self.detection_response)*detection_scale*int(active),
          'A':self.transition+np.einsum('ijk,k->ij',self.motion_response,h),'u':self.motion_field_forcing@f,
          'observation_offset':self.field_response@f,'clutter_rate':self.clutter_rate*clutter_scale*int(active)}
    def clutter_density(self,y,rate,extra_cov=None):
        extra=np.zeros((self.M,self.M)) if extra_cov is None else np.asarray(extra_cov,float)
        return rate*math.fsum(float(w)*self.density(y,m,c+extra) for w,m,c in zip(self.clutter_weights,self.clutter_means,self.clutter_covariances))


def gaussian_example(X=2,M=1,K=1,finite=False):
    if M>X:raise Refusal('example M <= X')
    A=np.eye(X)
    if X>1:A[0,1]=1.
    spec={'model_family':'continuous_gaussian','id':'shared_field','version':'2.0-runtime.1','observation_measure':MEASURE,
      'birth':[[.2]],'birth_means':[[0.]*X],'birth_covariances':[(np.eye(X)*.5).tolist()],
      'birth_response':np.full((1,K),.1).tolist(),'birth_mean_response':np.zeros((1,X,K)).tolist(),
      'survival':.95,'survival_response':[.1]*K,'detection':.85,'detection_response':[.1]*K,
      'transition':A.tolist(),'motion_response':np.zeros((X,X,K)).tolist(),'motion_field_forcing':np.full((X,K),.1/K).tolist(),
      'process_covariance':(np.eye(X)*.08).tolist(),'observation_matrix':np.eye(X)[:M].tolist(),'observation_covariance':(np.eye(M)*.1).tolist(),
      'field_response':np.full((M,K),.25/K).tolist(),'clutter_rate':.1,'clutter_weights':[1.],'clutter_means':[[0.]*M],
      'clutter_covariances':[(np.eye(M)*9).tolist()],'clip_scale':2.,
      'field_prior':{'kind':'gaussian_ar','mean':[0.]*K,'covariance':np.eye(K).tolist(),'transition':(np.eye(K)*.8).tolist(),'drift':[0.]*K,'process_covariance':(np.eye(K)*.2).tolist()}}
    if finite:spec['field_prior']={'kind':'finite_markov','values':[[-.5]*K,[.5]*K],'initial':[.5,.5],'transition':[[.85,.15],[.15,.85]]}
    return GaussianModel(spec)


def gaussian_bank(base):
    original=base.to_dict();out=[base]
    def zero(s,names):
        for n in names:s[n]=np.zeros_like(np.asarray(s[n])).tolist()
    dynamics=('birth_response','birth_mean_response','survival_response','detection_response','motion_response','motion_field_forcing')
    s=copy.deepcopy(original);s['id']='independent_agents';zero(s,dynamics+('field_response',));out.append(GaussianModel(s))
    s=copy.deepcopy(original);s['id']='common_nuisance_shock';zero(s,dynamics);out.append(GaussianModel(s))
    s=copy.deepcopy(s);s['id']='sensor_drift';K=base.K;s['field_prior']={'kind':'gaussian_ar','mean':[0.]*K,'covariance':np.eye(K).tolist(),'transition':(np.eye(K)*.97).tolist(),'drift':[0.]*K,'process_covariance':(np.eye(K)*.03).tolist()};out.append(GaussianModel(s))
    s=copy.deepcopy(original);s['id']='structured_clutter';zero(s,dynamics+('field_response',));M=base.M
    s['clutter_rate']=max(.02,2*base.clutter_rate);s['clutter_weights']=[.5,.5];s['clutter_means']=[[-1.]*M,[1.]*M];s['clutter_covariances']=[(np.eye(M)*.4).tolist(),(np.eye(M)*.4).tolist()];out.append(GaussianModel(s))
    s=copy.deepcopy(original);s['id']='switching_response';s['field_prior']={'kind':'finite_markov','values':[[-1.]*K,[0.]*K,[1.]*K],'initial':[.25,.5,.25],'transition':[[.8,.15,.05],[.1,.8,.1],[.05,.15,.8]]};out.append(GaussianModel(s))
    s=copy.deepcopy(original);s['id']='contaminated_background';s['clutter_rate']=max(.02,2*base.clutter_rate);s['clutter_weights']=[.85,.15];s['clutter_means']=[[0.]*M,[0.]*M];s['clutter_covariances']=[(np.eye(M)*9).tolist(),(np.eye(M)*100).tolist()];out.append(GaussianModel(s))
    return out
