"""Finite spatial x extent-state Poisson Gaussian return-set reference.

An explicit *new* H-family profile. It does not rebrand the continuous
Gaussian-state Poisson-cluster filter: spatial and extent state are finite and
can evolve jointly. Conditional target return counts depend on BOTH state
coordinates; Gaussian return spreads depend on extent. One target may generate
several returns at the same active sensor opportunity. Clutter is an independent
Poisson point process. All physical histories, undetected targets and clutter
singletons are accounted for under a sorted-set Janossy convention.

Reference A: first-detection PPP and temporal dynamic programming.
Reference B: complete physical-life-history enumeration and legal partitions.
All results are finite binary64 calculations, NOT certified intervals.
"""
from __future__ import annotations
import copy
import math
from types import MappingProxyType
from typing import Any, Mapping
import numpy as np
from .common import Budget, BudgetExceeded, Refusal, NumericInconclusive, WorkMeter, check_rows, digest
from .gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity
from .reference import assemble


def _real(v: Any, label: str, *, lower: float | None = None, upper: float | None = None) -> float:
    if type(v) not in (int, float) or not math.isfinite(float(v)):
        raise Refusal(f'{label}: finite numeric value required')
    z=float(v)
    if lower is not None and z<lower or upper is not None and z>upper:
        raise Refusal(f'{label}: outside registered model range')
    return z


def _array(v: Any, shape: tuple[int, ...], name: str) -> np.ndarray:
    try:
        a=np.asarray(v,dtype=float)
    except (TypeError,ValueError) as exc:
        raise Refusal(name+' numeric array required') from exc
    if a.shape!=shape or not np.all(np.isfinite(a)):
        raise Refusal(f'{name} requires shape {shape} and finite entries')
    a=a.copy();a.flags.writeable=False
    return a


def _cov(v, size, name):
    a=_array(v,(size,size),name)
    if not np.allclose(a,a.T,atol=1e-13,rtol=0):raise Refusal(name+' must be symmetric')
    try:np.linalg.cholesky(a)
    except np.linalg.LinAlgError as exc:raise Refusal(name+' must be positive definite') from exc
    return a


class FiniteExtentModel:
    """Finite H-family spatial/extent population with joint Markov transitions.

    Joint state index is ``site * extent_count + extent``. State labels are
    gauges, not named identities. Survival uses the *outgoing* physical state.
    Newborn Poisson intensities are admitted once per physical epoch, and
    the terminal horizon factor is 1, not physical death.
    """
    model_kind='FINITE_EXTENT_POISSON_GAUSSIAN_JANOSSY_V1'

    def __setattr__(self,key,value):
        if getattr(self,'_sealed',False):
            raise Refusal('frozen finite-extent model cannot be mutated')
        object.__setattr__(self,key,value)

    def __deepcopy__(self,memo):
        # A fully validated source-locked law is immutable and may safely be
        # shared by conditional reference and temporary PMBM transactions.
        return self

    def __init__(self, specification: Mapping[str,Any]):
        required={'model_kind','id','site_centers','extent_covariances',
                  'birth_intensity','survival','transition','sensors'}
        if not isinstance(specification,dict) or set(specification)!=required or specification.get('model_kind')!=self.model_kind:
            raise Refusal('finite extent model has wrong family or unsupported fields')
        s=copy.deepcopy(specification)
        self.id=s['id']
        if not isinstance(self.id,str) or not self.id or len(self.id)>256:
            raise Refusal('finite extent model id required')
        sites=np.asarray(s['site_centers'],dtype=float)
        if sites.ndim!=2 or not 1<=sites.shape[0]<=3 or not 1<=sites.shape[1]<=2 or not np.all(np.isfinite(sites)):
            raise Refusal('bounded spatial sites (1..3) and mark dimension (1..2) required')
        self.S,self.M=sites.shape
        ext=np.asarray(s['extent_covariances'],dtype=float)
        if ext.ndim!=3 or not 1<=ext.shape[0]<=3 or ext.shape[1:]!=(self.M,self.M):
            raise Refusal('extent covariance catalog must contain 1..3 matrices')
        self.E=ext.shape[0];self.L=self.S*self.E
        if self.L>6:raise Refusal('finite joint site/extent state catalog maximum is six')
        self.sites=_array(s['site_centers'],(self.S,self.M),'site centers')
        self.extent_cov=tuple(_cov(m,self.M,'extent covariance') for m in s['extent_covariances'])
        self.birth=_array(s['birth_intensity'],(self.L,),'birth intensity')
        if np.any(self.birth<0) or float(self.birth.sum())>20:
            raise Refusal('birth intensities nonnegative and bounded')
        self.survival=_array(s['survival'],(self.L,),'survival probability')
        if np.any((self.survival<0)|(self.survival>1)):
            raise Refusal('survival rates outside [0,1]')
        self.transition=_array(s['transition'],(self.L,self.L),'joint state/extent transition')
        check_rows(self.transition,'joint site/extent transition')
        if not isinstance(s['sensors'],dict) or not 1<=len(s['sensors'])<=6:
            raise Refusal('one to six declared sensors required')
        self.sensors={}
        for sensor_id,config in s['sensors'].items():
            if not isinstance(sensor_id,str) or not sensor_id or len(sensor_id)>256:
                raise Refusal('invalid sensor id')
            needed={'return_rates','mark_offsets','measurement_covariance',
                    'clutter_rate','clutter_mean','clutter_covariance'}
            if not isinstance(config,dict) or set(config)!=needed:
                raise Refusal('sensor profile requires complete exact schema')
            rates=_array(config['return_rates'],(self.S,self.E),'state/extent return intensity').reshape(self.L)
            rates.flags.writeable=False
            if np.any(rates<0) or np.any(rates>12):
                raise Refusal('state/extent return intensities must lie in [0,12]')
            means=_array(config['mark_offsets'],(self.S,self.E,self.M),'site/extent mark offsets').reshape((self.L,self.M))
            means.flags.writeable=False
            sensor_cov=_cov(config['measurement_covariance'],self.M,'sensor measurement covariance')
            for ex in self.extent_cov:
                _cov(ex+sensor_cov,self.M,'combined state/extent return covariance')
            c=_real(config['clutter_rate'],'clutter rate',lower=0.,upper=40.)
            cm=_array(config['clutter_mean'],(self.M,),'clutter mean')
            cc=_cov(config['clutter_covariance'],self.M,'clutter covariance')
            loc=np.vstack([self.sites[z//self.E]+means[z] for z in range(self.L)])
            loc.flags.writeable=False
            self.sensors[sensor_id]=MappingProxyType({'rates':rates,'means':loc,
                                     'covariances':tuple(_cov(self.extent_cov[z%self.E]+sensor_cov,self.M,'return covariance') for z in range(self.L)),
                                     'clutter_rate':c,'clutter_mean':cm,'clutter_covariance':cc})
        if max(sum(self.sensors[k]['rates'][z] for k in self.sensors) for z in range(self.L))>40:
            raise Refusal('total conditional target return intensity too high')
        self._spec=s
        self.digest=digest(s)
        self.sensors=MappingProxyType(self.sensors)
        self._sealed=True

    def to_dict(self):return copy.deepcopy(self._spec)

    @classmethod
    def from_dict(cls,s):return cls(s)

    def site_extent(self,z):return divmod(z,self.E)

    @staticmethod
    def gaussian(y,mu,cov):
        delta=np.asarray(y)-mu
        try:
            L=np.linalg.cholesky(cov)
            v=np.linalg.solve(L,delta)
        except np.linalg.LinAlgError as exc:
            raise NumericInconclusive('Gaussian covariance lost positive definiteness') from exc
        d=len(delta)
        return math.exp(-0.5*float(v@v)-math.fsum(math.log(float(a)) for a in np.diag(L))-0.5*d*math.log(2*math.pi))


def _admit(model,epochs,budget):
    if not isinstance(model,FiniteExtentModel):raise Refusal('requires FiniteExtentModel')
    if not isinstance(epochs,(list,tuple)) or not 1<=len(epochs)<=4:
        raise Refusal('bounded finite-extent reference requires 1..4 epochs')
    records=[];by_epoch=[[] for _ in epochs];marks=[];clutter=[]
    event_ids=set();source_roots=set();last_end=-math.inf
    for t,ep in enumerate(epochs):
        if not isinstance(ep,GaussianPhysicalEpoch) or ep.epoch!=t or ep.time_start<last_end:
            raise Refusal('physical epochs must be contiguous and time-ordered')
        last_end=ep.time_end
        for op in ep.opportunities:
            if op.sensor_id not in model.sensors:raise Refusal('undeclared physical sensor')
            if op.status=='UNKNOWN':raise Refusal('unknown availability needs an explicit missingness model')
            if not(ep.time_start<=op.clock_lower<=op.event_time<=op.clock_upper<ep.time_end):
                raise Refusal('clock ambiguity requires explicit epoch-assignment model')
            if op.event_id in event_ids:raise Refusal('duplicated event identity')
            root=op.raw_origin_sha256 or op.source_sha256
            if root in source_roots:raise Refusal('raw evidence counted twice')
            event_ids.add(op.event_id);source_roots.add(root)
            if op.detection_scale!=1 or op.clutter_scale!=1:
                raise Refusal('independent sensor scaling unsupported by finite-extent model')
            if op.measurement_matrix is not None or op.measurement_bias is not None or op.extra_covariance is not None:
                raise Refusal('all measurement geometry and covariance must be in frozen sensor profile')
            if any(len(row)!=model.M for row in op.marks):raise Refusal('mark dimensionality')
            if op.status=='UNAVAILABLE':continue
            item={'t':t,'op':op,'sensor':model.sensors[op.sensor_id]}
            k=len(records);records.append(item);by_epoch[t].append(k)
            for j,row in enumerate(op.marks):
                marks.append((k,tuple(row),f'{op.event_id}:{j}'))
                sensor=item['sensor'];clutter.append(sensor['clutter_rate']*model.gaussian(row,sensor['clutter_mean'],sensor['clutter_covariance']))
        if len(ep.opportunities)>6:raise BudgetExceeded('at most six opportunities per epoch')
    if len(marks)>6:raise BudgetExceeded('at most six observed marks')
    # Zero active opportunities is a legitimate period of sensor unavailability.
    # It contributes no observation factor, not an active-empty factor.
    meter=WorkMeter(budget.max_reference_terms,budget.timeout_seconds)
    q=np.ones((len(epochs),model.L))
    for t,ks in enumerate(by_epoch):
        for k in ks:q[t,:]*=np.exp(-records[k]['sensor']['rates'])
    g=np.zeros((len(marks),model.L))
    for i,(k,row,_) in enumerate(marks):
        sensor=records[k]['sensor']
        for z in range(model.L):
            rate=sensor['rates'][z]
            g[i,z]=0. if rate==0. else rate*model.gaussian(row,sensor['means'][z],sensor['covariances'][z])
    if not np.all(np.isfinite(g)) or np.any(g<0) or not np.all(np.isfinite(q)):
        raise NumericInconclusive('nonfinite finite-extent Gaussian factors')
    clutter_void=math.fsum(item['sensor']['clutter_rate'] for item in records)
    return {'epochs':tuple(epochs),'records':records,'by_epoch':by_epoch,'marks':marks,'clutter':clutter,
            'q':q,'g':g,'clutter_void':clutter_void,'meter':meter,'budget':budget}


def _finish(model,parts,blocks,positive,label):
    result=assemble(blocks,parts['clutter'],positive+parts['clutter_void'],parts['meter'])
    result.update({'model_family':model.model_kind,'construction':label,
                   'model_digest':model.digest,'source_epochs_digest':digest([ep.to_dict() for ep in parts['epochs']]),
                   'site_count':model.S,'extent_count':model.E,'joint_states':model.L,
                   'physical_epochs':len(parts['epochs']),'opportunities':len(parts['records']),
                   'marks':len(parts['marks']), 'detected_object_void_intensity':positive,
                   'clutter_void_intensity':parts['clutter_void'],
                   'clutter_singleton_intensities':[float(z) for z in parts['clutter']],
                   'claim':'SOFT_ONLY','scope':'FINITE_STATE_EXTENT_POISSON_GAUSSIAN_BINARY64'})
    return result


def likelihood_a(model,epochs,budget=Budget()):
    """Temporal first-detection and forward marginalized trajectory recursion."""
    parts=_admit(model,epochs,budget);q=parts['q'];g=parts['g'];marks=parts['marks'];meter=parts['meter'];T=len(epochs)
    und=np.zeros(model.L);positive=0.
    for t in range(T):
        meter.tick()
        und=model.birth.copy() if t==0 else model.birth+(und*model.survival)@model.transition
        positive+=float(und@(1.-q[t]))
        und*=q[t]
    blocks={}
    for mask in range(1,1<<len(marks)):
        meter.tick();idx=[j for j in range(len(marks)) if mask>>j&1]
        timestamps=[parts['records'][marks[j][0]]['t'] for j in idx]
        first=min(timestamps);last=max(timestamps)
        total=0.
        for b in range(first+1):
            alpha=model.birth.copy()
            for t in range(b,T):
                meter.tick()
                alpha*=q[t]
                for j in idx:
                    if parts['records'][marks[j][0]]['t']==t:alpha*=g[j]
                if t>=last:
                    terminal=np.ones(model.L) if t==T-1 else (1.-model.survival)
                    total+=float(alpha@terminal)
                if t<T-1:alpha=(alpha*model.survival)@model.transition
        blocks[mask]=float(total)
    return _finish(model,parts,blocks,positive,'FORWARD_FIRST_DETECTION_A')


def _physical_histories(model,T,meter):
    """Full birth/death histories, including the terminal horizon, independent of A."""
    def descend(b,path,rho):
        meter.tick()
        t=b+len(path)-1;z=path[-1]
        if t==T-1:
            yield (b,path,rho);return
        if model.survival[z]<1:
            yield (b,path,rho*(1.-model.survival[z]))
        if model.survival[z]>0:
            for next_z,p in enumerate(model.transition[z]):
                if p>0:yield from descend(b,path+(next_z,),rho*model.survival[z]*p)
    for b in range(T):
        for z,rate in enumerate(model.birth):
            if rate>0:yield from descend(b,(z,),float(rate))


def likelihood_b(model,epochs,budget=Budget()):
    """Full physical life histories and independent block-mask summation."""
    parts=_admit(model,epochs,budget);q=parts['q'];g=parts['g'];marks=parts['marks'];meter=parts['meter'];T=len(epochs)
    blocks={mask:0. for mask in range(1,1<<len(marks))}
    positive=0.;physical_total=0.
    for b,path,rho in _physical_histories(model,T,meter):
        meter.tick();physical_total+=rho
        qpath=math.prod(float(q[b+i,z]) for i,z in enumerate(path))
        positive+=rho*(1.-qpath)
        for mask in blocks:
            meter.tick();v=rho*qpath
            for j,(k,_,_) in enumerate(marks):
                if not mask>>j&1:continue
                t=parts['records'][k]['t']
                if t<b or t>=b+len(path):
                    v=0.;break
                v*=g[j,path[t-b]]
                if v==0:break
            blocks[mask]+=v
    if not math.isclose(physical_total,T*float(model.birth.sum()),rel_tol=2e-11,abs_tol=1e-11):
        raise NumericInconclusive('complete physical path intensity does not normalize')
    return _finish(model,parts,blocks,positive,'COMPLETE_PHYSICAL_HISTORY_B')


def count_pgf(model, *, sensor_ids:tuple[str,...], max_count:int=12):
    """One-epoch *integrated-mark* count PGF coefficients (independent oracle).

    G(u)=exp(sum_z beta_z (exp(lambda_z(u-1))-1)+kappa(u-1)).
    Returns the exact binary64 Taylor coefficients through max_count without
    simulating marks. Probability above max_count is explicitly retained.
    """
    if not isinstance(model,FiniteExtentModel) or not isinstance(sensor_ids,(tuple,list)) or not sensor_ids or len(set(sensor_ids))!=len(sensor_ids):
        raise Refusal('unique active sensor IDs required')
    if type(max_count) is not int or not 0<=max_count<=200:raise Refusal('count truncation budget')
    if set(sensor_ids)-set(model.sensors):raise Refusal('undeclared sensor in count PGF')
    lambdas=np.array([sum(model.sensors[k]['rates'][z] for k in sensor_ids) for z in range(model.L)])
    kappa=math.fsum(model.sensors[k]['clutter_rate'] for k in sensor_ids)
    a0=math.fsum(float(b)*math.expm1(-float(lam)) for b,lam in zip(model.birth,lambdas))-kappa
    cumulants=[0.]*(max_count+1)
    for j in range(1,max_count+1):
        cumulants[j]=math.fsum(float(b)*math.exp(-float(lam)+j*math.log(float(lam))-math.lgamma(j+1))
                                for b,lam in zip(model.birth,lambdas) if b>0 and lam>0)
        if j==1:cumulants[j]+=kappa
    coeff=[math.exp(a0)]
    for n in range(1,max_count+1):
        coeff.append(math.fsum(j*cumulants[j]*coeff[n-j] for j in range(1,n+1))/n)
    return {'status':'FINITE_COMPOUND_POISSON_COUNT_PGF','count_pmf':coeff,
            'unrepresented_tail':max(0.,1.-math.fsum(coeff)),
            'expected_count':float(model.birth@lambdas)+kappa,
            'zero_count_probability':coeff[0], 'model_digest':model.digest,
            'claim':'SOFT_ONLY'}
