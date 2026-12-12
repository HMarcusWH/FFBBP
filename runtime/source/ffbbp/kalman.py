"""Independent linear-Gaussian field reference with full RTS smoothing."""
import math
import numpy as np
from .common import Refusal


def filter_smooth(y,A,Q,H,R,mean0,cov0):
    y=np.asarray(y,float);A=np.asarray(A,float);Q=np.asarray(Q,float);H=np.asarray(H,float);R=np.asarray(R,float)
    mu=np.asarray(mean0,float);P=np.asarray(cov0,float);T=len(y);filtered=[];covs=[];preds=[];predcovs=[];ll=0.
    if T<1 or A.shape!=(len(mu),len(mu)) or Q.shape!=A.shape or H.shape[1]!=len(mu) or R.shape!=(H.shape[0],H.shape[0]) or y.shape!=(T,H.shape[0]):raise Refusal('state-space shapes')
    for t in range(T):
        if t:mu=A@mu;P=A@P@A.T+Q
        preds.append(mu.copy());predcovs.append(P.copy())
        mask=np.isfinite(y[t])
        if np.any(mask):
            h=H[mask];r=R[np.ix_(mask,mask)];v=y[t,mask]-h@mu;S=h@P@h.T+r
            L=np.linalg.cholesky(S);Sinvv=np.linalg.solve(L.T,np.linalg.solve(L,v));K=np.linalg.solve(S,h@P).T
            mu=mu+K@v;I=np.eye(len(mu));P=(I-K@h)@P@(I-K@h).T+K@r@K.T;P=(P+P.T)/2
            ll+=-.5*(len(v)*math.log(2*math.pi)+2*np.log(np.diag(L)).sum()+v@Sinvv)
        filtered.append(mu.copy());covs.append(P.copy())
    sm=np.asarray(filtered);sc=np.asarray(covs)
    for t in range(T-2,-1,-1):
        J=np.linalg.solve(predcovs[t+1],A@covs[t]).T
        sm[t]=filtered[t]+J@(sm[t+1]-preds[t+1]);sc[t]=covs[t]+J@(sc[t+1]-predcovs[t+1])@J.T
    return {'mean':sm,'covariance':sc,'filtered_mean':np.asarray(filtered),'log_evidence':float(ll)}
