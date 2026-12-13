"""TRAIN-only model-scale fitting and affine sensor calibration.

Parameter learning is explicitly empirical-Bayes/maximum-likelihood estimation,
not integration over an unspecified hyperprior. A new model identity is created;
confirmation data cannot enter this fit. No latent truth columns are consumed.
"""
from __future__ import annotations
import numpy as np
from scipy.optimize import minimize
from .common import Refusal,Budget,digest
from .field import JointFilter,InferenceConfig
from .model import Model
from .gaussian_model import GaussianModel


def fit_model_scales(model,scans,config=InferenceConfig(),budget=Budget(),max_iterations=30):
    if not scans or any(s.partition!='TRAIN' for s in scans):raise Refusal('model fit requires TRAIN-only scans')
    original=model.to_dict();isgauss=getattr(model,'object_space','finite')=='continuous_gaussian';trace=[]
    def candidate(z):
        import copy
        s=copy.deepcopy(original);s['birth']=(np.asarray(s['birth'])*np.exp(z[0])).tolist()
        name='observation_covariance' if isgauss else 'covariances';s[name]=(np.asarray(s[name])*np.exp(z[1])).tolist();s['id']=model.id+'_trained'
        return GaussianModel(s) if isgauss else Model(s)
    def objective(z):
        m=candidate(z);result=JointFilter(m,config,budget).run(scans);loss=-result['log_evidence']
        trace.append({'parameters':list(map(float,z)),'negative_training_log_evidence':float(loss),'model_digest':m.digest});return loss
    # Finite differences use identical RNG/config on every evaluation.
    opt=minimize(objective,np.zeros(2),method='L-BFGS-B',bounds=[(-2.,2.),(-2.,2.)],options={'maxiter':max_iterations,'ftol':1e-8})
    if not opt.success:raise Refusal('training optimization did not converge; no fitted model promoted')
    fitted=candidate(opt.x)
    return fitted,{'status':'TRAIN_FIT_ONLY','method':'bounded empirical-Bayes scales','train_input_digest':digest([s.to_dict() for s in scans]),
      'original_model_digest':model.digest,'fitted_model_digest':fitted.digest,'optimizer_success':bool(opt.success),'trace':trace,
      'hyperparameter_uncertainty_integrated':False,'confirmation_evidence':False}


def fit_affine_sensor(records):
    if not records or any(r.get('partition')!='TRAIN' for r in records):raise Refusal('sensor calibration requires TRAIN-only records')
    if any(set(r)!={'id','partition','raw','calibrated_target'} for r in records):raise Refusal('calibration record schema')
    X=np.asarray([r['raw'] for r in records],float);Y=np.asarray([r['calibrated_target'] for r in records],float)
    if X.ndim!=2 or Y.ndim!=2 or len(X)!=len(Y) or len(X)<=X.shape[1]+1 or not np.all(np.isfinite(X)) or not np.all(np.isfinite(Y)):raise Refusal('calibration data')
    design=np.c_[X,np.ones(len(X))];coef,_,rank,_=np.linalg.lstsq(design,Y,rcond=None)
    if rank<design.shape[1]:raise Refusal('unidentified affine calibration')
    residual=Y-design@coef;cov=residual.T@residual/(len(X)-design.shape[1])
    return {'matrix':coef[:-1].T.tolist(),'offset':coef[-1].tolist(),'output_residual_covariance':cov.tolist(),'train_digest':digest(records),
      'rank':int(rank),'calibration_uncertainty_not_integrated':True}
