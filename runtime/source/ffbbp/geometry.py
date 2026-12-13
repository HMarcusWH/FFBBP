"""TRAIN-only response geometry, uncertainty propagation and sparse field bases.

Pointwise transformed features yield an ordinary ARD Euclidean metric. Similarity
nominates neighbours; it is never multiplied into the measurement likelihood.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
import math
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from .common import Refusal,digest,plain
from .model import Model

@dataclass(frozen=True)
class SignatureMap:
    center:tuple
    scale:tuple
    projection:tuple
    lengthscales:tuple
    clip:float
    train_digest:str
    def transform(self,x,covariance=None):
        x=np.asarray(x,float);center=np.asarray(self.center);scale=np.asarray(self.scale);P=np.asarray(self.projection);ell=np.asarray(self.lengthscales)
        if x.shape!=center.shape or not np.all(np.isfinite(x)):raise Refusal('signature input')
        u=(x-center)/scale;z=self.clip*np.tanh(u/self.clip);out=P@(z/ell)
        cov=None
        if covariance is not None:
            C=np.asarray(covariance,float)
            if C.shape!=(len(x),len(x)) or not np.allclose(C,C.T) or np.linalg.eigvalsh(C).min()<-1e-12:raise Refusal('signature covariance')
            J=P@np.diag((1-np.tanh(u/self.clip)**2)/(scale*ell));cov=J@C@J.T
        return out,cov
    @property
    def digest(self):return digest(asdict(self))


def fit_signatures(records,dimension=None,clip=5.,pairs=None):
    train=[r for r in records if r.get('partition')=='TRAIN']
    if len(train)<3 or len({r['record_id'] for r in train})!=len(train):raise Refusal('at least three unique TRAIN records')
    train=sorted(train,key=lambda r:r['record_id']);X=np.asarray([r['features'] for r in train],float)
    if X.ndim!=2 or not X.size or not np.all(np.isfinite(X)) or clip<=0:raise Refusal('feature training')
    n,p=X.shape;dimension=p if dimension is None else dimension
    if not 1<=dimension<=min(n,p):raise Refusal('projection dimension exceeds fitted rank support')
    center=np.median(X,axis=0);scale=np.subtract(*np.percentile(X,[75,25],axis=0))/1.349;scale=np.maximum(scale,1e-6)
    Z=clip*np.tanh((X-center)/scale/clip);ell=np.ones(p)
    if pairs:
        index={r['record_id']:i for i,r in enumerate(train)};dif=[];labels=[]
        for pair in pairs:
            if set(pair)!={'left','right','similar','partition'} or pair['partition']!='TRAIN' or pair['left'] not in index or pair['right'] not in index:raise Refusal('metric pair not TRAIN')
            if pair['similar'] not in (0,1):raise Refusal('pair label')
            dif.append((Z[index[pair['left']]]-Z[index[pair['right']]])**2);labels.append(pair['similar'])
        dif=np.asarray(dif);y=np.asarray(labels)
        def loss(par):
            distance=dif@np.exp(-2*par[:-1]);logits=par[-1]-distance
            return float(np.mean(np.logaddexp(0,logits)-y*logits)+.01*np.sum(par[:-1]**2))
        opt=minimize(loss,np.zeros(p+1),method='L-BFGS-B',bounds=[(-3,3)]*p+[(-10,10)])
        if not opt.success:raise Refusal('metric fitting did not converge')
        ell=np.exp(opt.x[:-1])
    _,_,V=np.linalg.svd(Z/ell,full_matrices=False);P=V[:dimension]
    # Deterministic SVD sign convention.
    for r in P:
        if r[np.argmax(np.abs(r))]<0:r*=-1
    return SignatureMap(tuple(center),tuple(scale),tuple(map(tuple,P)),tuple(ell),clip,digest({'train':train,'pairs':pairs or []}))


def similarity_graph(signatures,k=8):
    X=np.asarray(signatures,float)
    if X.ndim!=2 or not np.all(np.isfinite(X)) or k<1:raise Refusal('similarity graph')
    edges=[]
    for i,x in enumerate(X):
        d=np.sum((X-x)**2,axis=1)
        for j in sorted((j for j in range(len(X)) if j!=i),key=lambda j:(d[j],j))[:k]:edges.append({'source':i,'target':j,'distance_squared':float(d[j]),'weight':math.exp(-.5*d[j]),'authority':'CANDIDATE_ONLY'})
    return edges


def spatial_basis_model(base,coordinates,inducing,lengthscale=1.,temporal_rho=.8,variance=1.):
    """Complete finite-rank spatial Gaussian field model on declared state sites.

z_t follows a vector Gaussian AR process; F(x)=Phi(x)z_t. This defines a finite-
rank GP, not an exact infinite-rank GP or a continuous-state object tracker.
"""
    X=np.asarray(coordinates,float);U=np.asarray(inducing,float)
    if X.ndim!=2 or U.ndim!=2 or len(X)!=base.D or X.shape[1]!=U.shape[1] or not len(U) or lengthscale<=0 or variance<=0 or not 0<=temporal_rho<1:raise Refusal('spatial GP basis')
    Phi=np.exp(-np.sum((X[:,None]-U[None,:])**2,axis=2)/(2*lengthscale**2));K=len(U)
    H=np.repeat(Phi[:,None,:],base.M,axis=1)
    s=base.to_dict();s['id']=base.id+'_spatial_gp';s['field_response']=H.tolist()
    s['birth_response']=(.1*Phi).tolist();s['survival_response']=(.1*Phi).tolist();s['detection_response']=(.1*Phi).tolist();s['motion_response']=np.zeros((base.D,base.D,K)).tolist()
    s['field_prior']={'kind':'gaussian_ar','mean':[0.]*K,'covariance':(np.eye(K)*variance).tolist(),'transition':(np.eye(K)*temporal_rho).tolist(),'drift':[0.]*K,'process_covariance':(np.eye(K)*variance*(1-temporal_rho**2)).tolist()}
    return Model(s)
