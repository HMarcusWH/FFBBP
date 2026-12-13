"""U07 shared-latent C/O functional target and bounded numerical reference owner.

Smooth quantities use Gauss-Hermite estimates. Registered positive events use
separate split integrals. Each export retains the full prior and all factors.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict,replace
from itertools import product
import copy,math
import numpy as np
from scipy.special import roots_hermitenorm,logsumexp
from ffbbp.common import Refusal,BudgetExceeded,NumericInconclusive,digest,plain
from ffbbp.u07_count_laws import CountFactor
from ffbbp.u07_operator_laws import OperatorFactor

MODEL_ID='U07_FINITE_CELL_CO_SHARED_GAUSSIAN_V1'
RESULT_SCHEMA='U07_JOINT_REFERENCE_RESULT_V2'
OBS_FIELDS={'source_id','revision','status','lower','upper','mark_counts','reading','event'}


def parameters(f):
    return {'kind':'C' if isinstance(f,CountFactor) else 'O',**{k:v for k,v in asdict(f).items() if k not in OBS_FIELDS}}


@dataclass(frozen=True)
class COModel:
    mean: tuple[float,...]
    covariance: tuple[tuple[float,...],...]
    axes: tuple[str,...]
    factors: tuple[CountFactor | OperatorFactor,...]
    domain_id: str='SYNTHETIC_STATIC_DOMAIN'
    source_class: str='SYNTHETIC_REFERENCE_ONLY'
    model_id: str=MODEL_ID

    def __post_init__(self):
        if self.model_id!=MODEL_ID or self.source_class!='SYNTHETIC_REFERENCE_ONLY':raise Refusal('unadmitted model or source authority')
        if type(self.mean)is not tuple or type(self.covariance)is not tuple or type(self.axes)is not tuple or not 1<=len(self.mean)<=3:raise Refusal('prior dimensions')
        d=len(self.mean)
        if len(self.axes)!=d or any(type(a)is not str or not a for a in self.axes) or len(set(self.axes))!=d:raise Refusal('latent axes')
        if len(self.covariance)!=d or any(type(row)is not tuple or len(row)!=d for row in self.covariance):raise Refusal('covariance dimensions')
        if any(type(v) not in (int,float) or not math.isfinite(v) for v in (*self.mean,*(v for row in self.covariance for v in row))):raise Refusal('prior nonfinite values')
        K=np.asarray(self.covariance,dtype=float)
        if not np.array_equal(K,K.T):raise Refusal('prior covariance must be explicitly symmetric')
        try:np.linalg.cholesky(K)
        except np.linalg.LinAlgError as exc:raise Refusal('positive definite prior required') from exc
        if np.linalg.cond(K)>1e8 or np.max(np.abs(self.mean))>10 or np.max(np.diag(K))>4:raise Refusal('bounded Gaussian reference range')
        if type(self.domain_id)is not str or not self.domain_id:raise Refusal('domain identity')
        if type(self.factors)is not tuple or len(self.factors)>16:raise Refusal('factor budget')
        if any(type(f) not in (CountFactor,OperatorFactor) for f in self.factors):raise Refusal('unknown factor class')
        if len({f.source_id for f in self.factors})!=len(self.factors):raise Refusal('duplicate original evidence source')
        cells={}
        for f in self.factors:
            if isinstance(f,CountFactor):
                descriptor=(f.axis,f.cell_measure,f.cell_measure_unit)
                if f.cell_id in cells and cells[f.cell_id]!=descriptor:raise Refusal("conflicting cell geometry/field identity")
                cells[f.cell_id]=descriptor
            if isinstance(f,CountFactor) and f.axis>=d:raise Refusal('count axis outside joint prior')
            if isinstance(f,OperatorFactor) and len(f.linear)!=d:raise Refusal('operator dimension outside joint prior')

    def spec(self):
        return {'schema':'U07_FUNCTIONAL_TARGET_V1','model_id':self.model_id,'source_class':self.source_class,
                'domain_id':self.domain_id,'mean':list(self.mean),'covariance':plain(self.covariance),'axes':list(self.axes),
                'factors':[{'kind':'C' if isinstance(f,CountFactor) else 'O','parameters':plain(asdict(f))} for f in self.factors]}

    @property
    def source_digest(self):return digest(self.spec())
    @property
    def model_digest(self):
        return digest({'model_id':self.model_id,'mean':self.mean,'covariance':self.covariance,'axes':self.axes,
                       'domain_id':self.domain_id,'factor_laws':[(f.source_id,parameters(f)) for f in self.factors]})

    def log_likelihood(self,x):
        a=np.asarray(x,dtype=float)
        if a.shape!=(len(self.mean),) or not np.all(np.isfinite(a)):raise Refusal('latent input')
        return math.fsum(f.log_likelihood(a) for f in self.factors)

    def log_joint(self,x):
        a=np.asarray(x,dtype=float)
        likelihood = self.log_likelihood(a)
        L=np.linalg.cholesky(self.covariance);v=np.linalg.solve(L,a-np.asarray(self.mean));d=len(v)
        return -.5*d*math.log(2*math.pi)-float(np.log(np.diag(L)).sum())-.5*float(v@v)+likelihood

    @classmethod
    def from_spec(cls,spec):
        keys={'schema','model_id','source_class','domain_id','mean','covariance','axes','factors'}
        if type(spec)is not dict or set(spec)!=keys or spec['schema']!='U07_FUNCTIONAL_TARGET_V1':raise Refusal('functional target schema')
        try:
            fs=[]
            for entry in spec['factors']:
                if set(entry)!={'kind','parameters'}:raise Refusal('factor schema')
                p=copy.deepcopy(entry['parameters'])
                if entry['kind']=='C':
                    p['mark_probabilities']=tuple(p['mark_probabilities'])
                    if p['mark_counts'] is not None:p['mark_counts']=tuple(p['mark_counts'])
                    fs.append(CountFactor(**p))
                elif entry['kind']=='O':
                    p['linear']=tuple(p['linear']);p['quadratic']=tuple(tuple(row) for row in p['quadratic'])
                    fs.append(OperatorFactor(**p))
                else:raise Refusal('unknown factor kind')
            return cls(tuple(spec['mean']),tuple(tuple(row) for row in spec['covariance']),tuple(spec['axes']),tuple(fs),spec['domain_id'],spec['source_class'],spec['model_id'])
        except (TypeError,KeyError,ValueError) as exc:raise Refusal('invalid target export') from exc


@dataclass(frozen=True)
class QuadraturePolicy:
    low_order: int=32
    high_order: int=48
    max_nodes: int=100000
    diagnostic_tolerance: float=1e-5
    max_scalar_terms: int=2000000

    def __post_init__(self):
        if type(self.low_order)is not int or type(self.high_order)is not int or not 8<=self.low_order<self.high_order<=160:raise Refusal('quadrature orders')
        if type(self.max_nodes)is not int or not 1<=self.max_nodes<=1000000:raise Refusal('quadrature work budget')
        if type(self.max_scalar_terms)is not int or not 1<=self.max_scalar_terms<=50000000:raise Refusal('scalar work budget')
        if type(self.diagnostic_tolerance) not in (int,float) or not math.isfinite(self.diagnostic_tolerance) or not 0<self.diagnostic_tolerance<=.1:raise Refusal('diagnostic tolerance')


def per_node_scalar_cost(model):
    # Conservative count of PMF/tail/PDF/CDF terms, including censor/selection sums.
    cost=0
    for f in model.factors:
        if f.status in ('UNAVAILABLE','WITHDRAWN'):continue
        if isinstance(f,OperatorFactor):cost+=5
        else:
            selection=1 if f.selected_upper is None else f.selected_upper-f.selected_lower+1
            lo,hi=(f.selected_lower,f.selected_upper) if f.status=='SCHEDULED_MISSING' else (f.lower,f.upper)
            event=1 if hi is None else hi-lo+1
            cost+=selection+event+2+len(f.mark_probabilities)
    return max(1,cost)


def _quadrature(model:COModel,order:int,*,max_nodes:int,max_scalar_terms:int,diagnostics:bool=False):
    if type(order)is not int or not 8<=order<=160:raise Refusal('quadrature order')
    if type(max_nodes)is not int or max_nodes<1:raise Refusal('node budget')
    d=len(model.mean);nn=order**d
    if nn>max_nodes:raise BudgetExceeded(f'{nn} quadrature nodes exceed {max_nodes}')
    if type(max_scalar_terms)is not int or max_scalar_terms<1:raise Refusal('scalar work budget')
    if nn*per_node_scalar_cost(model)>max_scalar_terms:raise BudgetExceeded('scalar factor-term budget exceeded before execution')
    nodes,weights=roots_hermitenorm(order);weights=weights/math.sqrt(2*math.pi)
    if not np.all(weights>0):raise NumericInconclusive('nonpositive quadrature weight')
    ix=np.array(list(product(range(order),repeat=d)),dtype=int)
    origin = np.asarray(model.mean, dtype=float)
    offsets = nodes[ix] @ np.linalg.cholesky(model.covariance).T
    x = origin + offsets
    logprior=np.log(weights[ix]).sum(axis=1)
    # Remove each factor's common log offset BEFORE adding quadrature weights
    # or other factors. An enormous constant must not swallow the prior or a
    # second, informative factor. The shifts remain explicit in the output.
    centered=np.zeros(nn);shifts=[]
    for factor in model.factors:
        logs=np.array([factor.log_likelihood(row) for row in x])
        if np.any(np.isnan(logs)) or np.any(logs==np.inf):raise NumericInconclusive('invalid factor log likelihood')
        shift=float(np.max(logs))
        if not math.isfinite(shift):raise NumericInconclusive('zero or unresolved evidence')
        centered+=logs-shift;shifts.append(shift)
    logmass=logprior+centered;relative_logz=float(logsumexp(logmass))
    if not math.isfinite(relative_logz):raise NumericInconclusive('zero or unresolved evidence')
    logz=math.fsum(shifts+[relative_logz])
    if not math.isfinite(logz):raise NumericInconclusive('evidence scale overflow')
    w=np.exp(logmass-relative_logz)
    if not np.all(np.isfinite(w)) or not math.isclose(float(w.sum()),1.,rel_tol=0.,abs_tol=1e-11):
        raise NumericInconclusive('quadrature weights are not normalized')
    # Keep small displacements before adding the prior mean rounds them away.
    # Switch frames when adding the mean costs over half the mantissa.
    sigma = np.sqrt(np.diag(model.covariance))
    if not model.factors:
        mu, cov = origin, np.asarray(model.covariance, dtype=float)
    else:
        if np.any(sigma < np.sqrt(np.finfo(float).eps) * np.abs(origin)):
            shift = w @ offsets
            mu, dx = origin + shift, offsets - shift
        else:
            mu = w @ x
            dx = x - mu
        cov = (dx*w[:,None]).T@dx
    if not np.all(np.isfinite(cov)) or np.linalg.eigvalsh(cov).min()<-1e-10:raise NumericInconclusive('invalid estimated covariance')
    summary = {'method':'TENSOR_GAUSS_HERMITE_PROBABILISTS','order':order,'node_evaluations':nn,
            'factor_evaluations':nn*len(model.factors),'log_evidence_estimate':logz,
            'factor_log_shifts':shifts,'shifted_log_normalizer':relative_logz,
            'posterior_mean_estimate':mu.tolist(),'posterior_covariance_estimate':cov.tolist(),
            'sum_normalized_node_weights':float(w.sum()),'certified_total_error':False}
    if diagnostics:
        summary['diagnostics'] = {
            'legacy_positive_node_sum': [float(w[x[:,i]>0].sum()) for i in range(d)]
        }
    return summary


def _attach_events(model, summary):
    from .advance_bounds import PANELS, split_axes
    axes = split_axes(model)
    # The Hermite budget counts only Hermite nodes. Report the logical cost
    # of the fixed sign integration separately, even on an in-process hit.
    work = {'scalar_panels': 0, 'tensor_pairs': 0}
    if axes[0]['use'] == 'SPLIT_INTERVAL_ONLY':
        if len(axes) == 1:
            work['scalar_panels'] = PANELS
        else:
            from .advance_bounds_pair import ORDER
            work['tensor_pairs'] = (16*ORDER)**2
    summary.update(positive_axes=axes, positive_axis_work=work)


def quadrature(model:COModel,order:int,*,max_nodes:int=100000,max_scalar_terms:int=2000000,
               diagnostics:bool=False):
    """Single-order moments plus separately bounded sign events where supported."""
    if type(diagnostics) is not bool:
        raise Refusal('diagnostics must be Boolean')
    summary = _quadrature(model, order, max_nodes=max_nodes, max_scalar_terms=max_scalar_terms,
                          diagnostics=diagnostics)
    _attach_events(model, summary)
    return summary


def solve(model:COModel,policy:QuadraturePolicy=QuadraturePolicy(),*,diagnostics:bool=False):
    """Return V2 moments and supported split intervals. Legacy sums require explicit opt-in."""
    if type(diagnostics) is not bool:
        raise Refusal('diagnostics must be Boolean')
    work=policy.low_order**len(model.mean)+policy.high_order**len(model.mean)
    if work>policy.max_nodes:raise BudgetExceeded('combined two-order node budget exceeded before execution')
    if work*per_node_scalar_cost(model)>policy.max_scalar_terms:raise BudgetExceeded('combined scalar factor-term budget exceeded before execution')
    a = _quadrature(model, policy.low_order, max_nodes=policy.max_nodes,
                    max_scalar_terms=policy.max_scalar_terms)
    b = _quadrature(model, policy.high_order, max_nodes=policy.max_nodes,
                    max_scalar_terms=policy.max_scalar_terms, diagnostics=diagnostics)
    diffs={'log_evidence':abs(a['log_evidence_estimate']-b['log_evidence_estimate']),
           'mean':float(np.max(np.abs(np.asarray(a['posterior_mean_estimate'])-b['posterior_mean_estimate']))),
           'covariance':float(np.max(np.abs(np.asarray(a['posterior_covariance_estimate'])-b['posterior_covariance_estimate'])))}
    if max(diffs.values())>policy.diagnostic_tolerance:raise NumericInconclusive('quadrature refinement diagnostic failed: '+repr(diffs))
    _attach_events(model, b)
    return {'schema':RESULT_SCHEMA,'model_id':MODEL_ID,'model_digest':model.model_digest,
            'source_digest':model.source_digest,'functional_target':model.spec(),'numerical_summary':b,
            'refinement_diagnostic':{'orders':[policy.low_order,policy.high_order],'differences':diffs,
              'tolerance':policy.diagnostic_tolerance,'passed':True,'is_rigorous_error_bound':False},
            'work':{'node_evaluations':work,'factor_evaluations':work*len(model.factors),'scalar_term_upper_bound':work*per_node_scalar_cost(model),'host_resource_enforcement':False},
            'scope':{'synthetic_reference_only':True,'retains_full_target_not_only_moments':True,
                     'physical_epochs_added':0,'counts_create_entity_ids':False,'certified_total_error':False,
                     'continuum_mesh_error_certified':False,'production_authorized':False,
                     'programme_release':'DENY_FULL_RELEASE'}}


class RevisionedCOReference:
    """In-memory transactional reference. NOT an authenticated or durable service."""
    def __init__(self,model:COModel,policy:QuadraturePolicy=QuadraturePolicy()):
        self.policy=policy;result=solve(model,policy)
        self._model=model;self._result=result;self._generation=0;self._history=[model.source_digest]
    @property
    def model(self):return self._model
    def export(self):
        return copy.deepcopy({'schema':'U07_REFERENCE_SNAPSHOT_V1','generation':self._generation,
                              'history':self._history,'result':self._result})
    def replace(self,source_id:str,new_factor,*,expected_source_digest:str):
        if expected_source_digest!=self._model.source_digest:raise Refusal('stale source snapshot')
        matches=[i for i,f in enumerate(self._model.factors) if f.source_id==source_id]
        if len(matches)!=1 or type(new_factor) not in (CountFactor,OperatorFactor) or new_factor.source_id!=source_id:raise Refusal('unknown source or replacement')
        old=self._model.factors[matches[0]]
        if type(new_factor)is not type(old) or new_factor.revision!=old.revision+1:raise Refusal('replacement type or revision')
        if parameters(new_factor)!=parameters(old):raise Refusal('model/calibration changes require a new model; not a source correction')
        fs=list(self._model.factors);fs[matches[0]]=new_factor;proposed=replace(self._model,factors=tuple(fs))
        # Equality of Python numbers does not imply equal serialized calibration.
        # Match the durable owner's decision before computing or committing.
        if proposed.model_digest != self._model.model_digest:
            raise Refusal('U08_MODEL_CALIBRATION_CHANGE_REQUIRES_NEW_OWNER')
        result=solve(proposed,self.policy) # Refusals leave all committed state unchanged.
        self._model=proposed;self._result=result;self._generation+=1;self._history.append(proposed.source_digest)
        return self.export()
