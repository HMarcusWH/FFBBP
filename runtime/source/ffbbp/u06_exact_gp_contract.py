"""U06-A: time-aware *torch* Gaussian-process reference; not native GPyTorch.

This exact small Gaussian regression is an independent numerical interface fixture,
not a replacement for U05's discrete/continuous group-field model and not a
qualified native worker. Its observations use explicit units and fixed roles.
"""
from __future__ import annotations
import math
from .common import Refusal


def _positive(v, label):
    if isinstance(v,bool) or type(v) not in (float,int) or not math.isfinite(v) or v<=0:
        raise Refusal('U06 invalid '+label)
    return float(v)


def _rows(rows, label, *, allow_empty=False):
    if not isinstance(rows,(tuple,list)) or (not rows and not allow_empty):
        raise Refusal('U06 invalid '+label+' rows')
    result=[]
    for row in rows:
        if not isinstance(row,(tuple,list)) or len(row)!=3 or any(isinstance(x,bool) or type(x) not in (float,int) or not math.isfinite(x) for x in row):
            raise Refusal('U06 requires finite (seconds,meters,meters) coordinates')
        if row[0]<0:raise Refusal('U06 physical times are nonnegative seconds')
        result.append(tuple(float(x) for x in row))
    if len(result)>24:raise Refusal('U06 bounded GP reference supports <=24 rows')
    return result


def exact_torch_gp(*,train_points,train_values,query_points,noise_variances,
                   time_lengthscale_seconds,spatial_lengthscale_meters,
                   kernel_variance,prior_mean=0.0, data_role='SYNTHETIC_TRAINING'):
    """Regression conditioned only on synthetic training observations.

    Outputs are binary64 numeric estimates, without rigorous rounding error bounds.
    Explicit time/spatial length scales prevent using a spatial unit as elapsed time.
    No held-out evaluator or confirmation outputs may be admitted as measurements.
    """
    if data_role != 'SYNTHETIC_TRAINING':raise Refusal('U06 training/confirmation partition isolation')
    x=_rows(train_points,'training'); q=_rows(query_points,'queries')
    n=len(x); m=len(q)
    if len(set(x))!=len(x):raise Refusal('U06 duplicate training measurement location')
    if not isinstance(train_values,(tuple,list)) or len(train_values)!=n:
        raise Refusal('U06 training scalar values mismatch')
    if not isinstance(noise_variances,(tuple,list)) or len(noise_variances)!=n:
        raise Refusal('U06 sensor noise variances mismatch')
    if any(isinstance(v,bool) or type(v) not in (int,float) or not math.isfinite(v) for v in train_values):
        raise Refusal('U06 nonfinite training value')
    variances=[_positive(v,'sensor variance') for v in noise_variances]
    t=_positive(time_lengthscale_seconds,'time scale')
    s=_positive(spatial_lengthscale_meters,'space scale')
    v=_positive(kernel_variance,'variance')
    if isinstance(prior_mean,bool) or type(prior_mean) not in (float,int) or not math.isfinite(prior_mean):
        raise Refusal('U06 mean must be finite')
    try:import torch
    except ImportError as e:raise Refusal('U06 torch CPU reference unavailable') from e
    ax=torch.tensor(x,dtype=torch.float64,device='cpu')
    aq=torch.tensor(q,dtype=torch.float64,device='cpu')
    def k(a,b):
        d=a[:,None,:]-b[None,:,:]
        d=d*torch.tensor([1./t,1./s,1./s],dtype=torch.float64)
        return float(v)*torch.exp(-0.5*torch.sum(d*d,dim=-1))
    K=k(ax,ax)+torch.diag(torch.tensor(variances,dtype=torch.float64))
    try:L=torch.linalg.cholesky(K)
    except RuntimeError as e:raise Refusal('U06 SPD conditioning failure') from e
    y=torch.tensor(train_values,dtype=torch.float64) - float(prior_mean)
    alpha=torch.cholesky_solve(y[:,None],L).flatten()
    cross=k(ax,aq)
    pred=float(prior_mean)+cross.T@alpha
    cov=k(aq,aq)-cross.T@torch.cholesky_solve(cross,L)
    cov=(cov+cov.T)/2
    eig=torch.linalg.eigvalsh(cov)
    if not bool(torch.all(torch.isfinite(cov))) or float(torch.min(eig))< -1e-9:
        raise Refusal('U06 invalid covariance projection')
    loge=-0.5*float(y@alpha)-float(torch.log(torch.diagonal(L)).sum())-n*math.log(2*math.pi)/2
    if not math.isfinite(loge):raise Refusal('U06 invalid log evidence')
    return {'schema':'U06_TORCH_EXACT_SMALL_GP_REFERENCE_V1',
            'input_units':{'time':'seconds','spatial':'meters'},
            'role':data_role,'train_n':n,'query_n':m,
            'posterior_mean':[float(w) for w in pred.tolist()],
            'posterior_covariance':cov.tolist(),
            'log_marginal_likelihood_estimate':loge,
            'native_gpytorch_qualification':False,
            'pointwise_gp_numerical_enclosure_certified':False,
            'full_U05_joint_model_law_unchanged':True}
