"""Bounded continuous-mark, same-epoch multi-sensor Janossy reference.

Two genuinely different constructions for a *declared* conditional H-family
model: (A) chronological first-detection recursion with sequential Gaussian
conditioning of sensor returns at each physical epoch, (B) complete birth/death
trajectory enumeration with dense joint Gaussian block likelihood. The two
sensors share one state and one survival/motion step per epoch, not independent
worlds or successive epochs. Independent target/clutter point sensors only.

This is a binary64, finite-horizon oracle; not a general multipath numerical
certificate, not a group-coupled posterior, and not an empirical sensor fit.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
from functools import lru_cache
import math
from typing import Any

import numpy as np
from scipy.linalg import block_diag

from .common import Budget, WorkMeter, Refusal, BudgetExceeded, digest
from .reference import assemble


def _id(s: str, name: str):
    if not isinstance(s, str) or not s or len(s) > 256 or '\x00' in s:
        raise Refusal(f'nonempty bounded {name} required')


def _number(x, name: str) -> float:
    if type(x) not in (float, int) or not math.isfinite(x):
        raise Refusal(f'{name} must be finite numeric')
    return float(x)


@dataclass(frozen=True)
class GaussianSensorOpportunity:
    epoch: int
    sensor_id: str
    event_id: str
    source_sha256: str
    event_time: float
    marks: tuple[tuple[float, ...], ...] = ()
    status: str = 'ACTIVE'
    revision: int = 0
    calibration_id: str = 'frozen-synthetic'
    detection_scale: float = 1.0
    clutter_scale: float = 1.0
    measurement_matrix: tuple[tuple[float, ...], ...] | None = None
    measurement_bias: tuple[float, ...] | None = None
    extra_covariance: tuple[tuple[float, ...], ...] | None = None
    clock_lower: float | None = None
    clock_upper: float | None = None
    partition: str = 'EXPERIMENT'
    independence: str = 'CONDITIONAL_ON_STATE_FIELD_INDEPENDENT'
    raw_origin_sha256: str | None = None

    def __post_init__(self):
        for key in ('sensor_id', 'event_id', 'calibration_id'):
            _id(getattr(self, key), key)
        if (not isinstance(self.source_sha256, str) or len(self.source_sha256) != 64
                or any(c not in '0123456789abcdef' for c in self.source_sha256)
                or self.source_sha256 == '0' * 64):
            raise Refusal('source_sha256 must be a real source-content digest')
        if self.raw_origin_sha256 is not None and (not isinstance(self.raw_origin_sha256,str)
                or len(self.raw_origin_sha256)!=64
                or any(c not in '0123456789abcdef' for c in self.raw_origin_sha256)
                or self.raw_origin_sha256 == '0'*64):
            raise Refusal('raw_origin_sha256 must identify actual underlying physical evidence')
        if type(self.epoch) is not int or self.epoch < 0 or type(self.revision) is not int or self.revision < 0:
            raise Refusal('invalid physical epoch or source revision')
        if self.status not in ('ACTIVE', 'UNAVAILABLE', 'UNKNOWN'):
            raise Refusal('invalid sensor availability')
        if self.partition not in ('EXPERIMENT', 'TRAIN', 'SELECT', 'CONFIRM', 'AUDIT'):
            raise Refusal('invalid data partition')
        if self.independence != 'CONDITIONAL_ON_STATE_FIELD_INDEPENDENT':
            raise Refusal('correlated sensor noise requires a separate likelihood')
        ds = _number(self.detection_scale, 'detection_scale')
        cs = _number(self.clutter_scale, 'clutter_scale')
        if not 0 <= ds <= 1 or cs < 0:
            raise Refusal('invalid sensor scales')
        event_time = _number(self.event_time, 'event_time')
        lower = event_time if self.clock_lower is None else _number(self.clock_lower, 'clock_lower')
        upper = event_time if self.clock_upper is None else _number(self.clock_upper, 'clock_upper')
        if lower > event_time or upper < event_time:
            raise Refusal('source clock interval must cover reported event time')
        object.__setattr__(self, 'clock_lower', lower)
        object.__setattr__(self, 'clock_upper', upper)
        rows = tuple(tuple(_number(v, 'mark value') for v in row) for row in self.marks)
        if rows and any(len(r) != len(rows[0]) or not len(r) for r in rows):
            raise Refusal('inconsistent mark dimensions')
        object.__setattr__(self, 'marks', tuple(sorted(rows)))
        if self.status != 'ACTIVE' and rows:
            raise Refusal('unavailable or unknown sensor cannot contain observed marks')
        for k in ('measurement_matrix', 'measurement_bias', 'extra_covariance'):
            v = getattr(self, k)
            if v is not None:
                a = np.asarray(v, dtype=float)
                if not np.all(np.isfinite(a)):
                    raise Refusal(f'{k} contains nonfinite values')
                if k == 'measurement_matrix' and a.ndim != 2:
                    raise Refusal('measurement_matrix rank')
                if k == 'measurement_bias' and a.ndim != 1:
                    raise Refusal('measurement_bias rank')
                if k == 'extra_covariance' and (a.ndim != 2 or a.shape[0] != a.shape[1]
                        or not np.allclose(a, a.T, atol=1e-13, rtol=0)
                        or np.linalg.eigvalsh(a).min() < -1e-12):
                    raise Refusal('extra covariance must be PSD')
                object.__setattr__(self, k, tuple(tuple(float(z) for z in row) for row in a) if a.ndim == 2 else tuple(map(float, a)))

    @property
    def digest(self):
        return digest(asdict(self))

    @classmethod
    def from_dict(cls, raw: dict[str, Any]):
        if not isinstance(raw, dict) or set(raw) - set(cls.__dataclass_fields__):
            raise Refusal('unknown Gaussian sensor-opportunity fields')
        try:
            return cls(**raw)
        except (TypeError, ValueError) as exc:
            raise Refusal('invalid Gaussian sensor opportunity') from exc


@dataclass(frozen=True)
class GaussianPhysicalEpoch:
    epoch: int
    time_start: float
    time_end: float
    opportunities: tuple[GaussianSensorOpportunity, ...] = ()

    def __post_init__(self):
        if type(self.epoch) is not int or self.epoch < 0:
            raise Refusal('invalid epoch index')
        if _number(self.time_start, 'epoch start') >= _number(self.time_end, 'epoch end'):
            raise Refusal('epoch requires positive interval')
        if any(not isinstance(o, GaussianSensorOpportunity) or o.epoch != self.epoch for o in self.opportunities):
            raise Refusal('sensor opportunity/epoch mismatch')
        if len({o.sensor_id for o in self.opportunities}) != len(self.opportunities):
            raise Refusal('one opportunity per physical sensor per epoch for this profile')
        object.__setattr__(self, 'opportunities', tuple(sorted(self.opportunities, key=lambda o: (o.sensor_id, o.event_id))))

    @classmethod
    def from_dict(cls, raw: dict[str, Any]):
        if not isinstance(raw, dict) or set(raw) - set(cls.__dataclass_fields__):
            raise Refusal('unknown Gaussian physical-epoch fields')
        try:
            return cls(epoch=raw['epoch'], time_start=raw['time_start'], time_end=raw['time_end'],
                       opportunities=tuple(GaussianSensorOpportunity.from_dict(x) for x in raw.get('opportunities', [])))
        except (KeyError,TypeError) as exc:
            raise Refusal('missing/malformed Gaussian physical-epoch data') from exc

    def to_dict(self):
        return asdict(self)


def validate_epochs(model, epochs, fields, *, clock_mode='FIXED'):
    if clock_mode not in ('FIXED', 'EXPLICIT_HYPOTHESIS'):
        raise Refusal('clock_mode not supported')
    if not isinstance(epochs, (tuple, list)) or not 1 <= len(epochs) <= 4:
        raise Refusal('bounded Gaussian epoch count 1..4 required')
    if np.shape(fields) != (len(epochs), model.K) or not np.all(np.isfinite(fields)):
        raise Refusal('field path shape/nonfinite')
    if len(model.birth) > 1 and len(model.birth) != len(epochs):
        raise Refusal('birth schedule must cover full horizon')
    event_ids, raw_hashes = set(), set()
    mark_count = 0
    last_end = -math.inf
    for t, ep in enumerate(epochs):
        if not isinstance(ep, GaussianPhysicalEpoch) or ep.epoch != t:
            raise Refusal('physical epochs must be contiguous starting at zero')
        if t and ep.time_start < last_end:
            raise Refusal('overlapping epoch intervals are unsupported')
        last_end = ep.time_end
        for opp in ep.opportunities:
            if opp.status == 'UNKNOWN':
                raise Refusal('unknown sensor availability requires an explicit missingness model')
            if clock_mode == 'FIXED':
                if not (ep.time_start <= opp.clock_lower <= opp.clock_upper < ep.time_end):
                    raise Refusal('ambiguous/outside epoch clock requires explicit joint clock hypotheses')
            elif not (opp.clock_lower < ep.time_end and opp.clock_upper >= ep.time_start):
                raise Refusal('clock hypothesis assigns event outside source time uncertainty')
            root_digest=opp.source_sha256 if opp.raw_origin_sha256 is None else opp.raw_origin_sha256
            if opp.event_id in event_ids or root_digest in raw_hashes:
                raise Refusal('duplicate event/raw input: use one dependency-aware observation factor')
            event_ids.add(opp.event_id)
            raw_hashes.add(root_digest)
            if any(len(row) != model.M for row in opp.marks):
                raise Refusal('mark dimension does not match Gaussian model')
            if opp.measurement_matrix is not None and np.shape(opp.measurement_matrix) != (model.M, model.X):
                raise Refusal('sensor measurement_matrix dimensions')
            if opp.measurement_bias is not None and np.shape(opp.measurement_bias) != (model.M,):
                raise Refusal('sensor measurement_bias dimensions')
            if opp.extra_covariance is not None and np.shape(opp.extra_covariance) != (model.M, model.M):
                raise Refusal('sensor extra_covariance dimensions')
            mark_count += len(opp.marks)
    if mark_count > 6 or any(len(ep.opportunities) > 6 for ep in epochs):
        raise BudgetExceeded('reference oracle requires <=6 marks and <=6 opportunities per epoch')


def prepared(model, epochs, fields, budget, *, clock_mode='FIXED'):
    validate_epochs(model, epochs, fields, clock_mode=clock_mode)
    params = [model.parameters(t, np.asarray(fields[t]), True, 1., 1.) for t in range(len(epochs))]
    opps = []
    by_time = [[] for _ in epochs]
    pts = []
    clutter = []
    for t, ep in enumerate(epochs):
        for op in ep.opportunities:
            if op.status == 'UNAVAILABLE':
                continue
            par = params[t]
            H = model.observation_matrix if op.measurement_matrix is None else np.asarray(op.measurement_matrix, float)
            bias = np.zeros(model.M) if op.measurement_bias is None else np.asarray(op.measurement_bias, float)
            extra = np.zeros((model.M, model.M)) if op.extra_covariance is None else np.asarray(op.extra_covariance, float)
            R = model.observation_covariance + extra
            try:
                np.linalg.cholesky(R)
            except np.linalg.LinAlgError as ex:
                raise Refusal('sensor covariance not positive definite') from ex
            rec = {'t':t,'op':op,'pd':par['detection']*op.detection_scale,
                   'clutter':par['clutter_rate']*op.clutter_scale,'H':H,'R':R,
                   'offset':par['observation_offset']+bias,'bias':bias,'extra':extra}
            k = len(opps)
            opps.append(rec)
            by_time[t].append(k)
            for row in op.marks:
                pts.append((k, row))
                clutter.append(model.clutter_density(np.asarray(row)-bias, rec['clutter'], extra))
    meter = WorkMeter(budget.max_reference_terms, budget.timeout_seconds)
    if len(pts) > 6:
        raise BudgetExceeded('mark cap')
    return params, opps, by_time, pts, clutter, meter


def legal_masks_multi(points, meter):
    """One physical object can emit once per opportunity, even at same time."""
    for mask in range(1, 1 << len(points)):
        meter.tick()
        idx = [i for i in range(len(points)) if mask >> i & 1]
        if len({points[i][0] for i in idx}) == len(idx):
            yield mask, idx


def likelihood_a(model, epochs, fields, budget=Budget(), *, clock_mode='FIXED'):
    """Chronological first-hit and Kalman conditioning on sequential sensor marks."""
    p, opps, by_time, pts, clutter, meter = prepared(model, epochs, fields, budget, clock_mode=clock_mode)
    T = len(epochs)
    allmiss = [math.prod(1-opps[i]['pd'] for i in per_t) for per_t in by_time]
    never = 0.; positive = 0.
    for t in range(T):
        never = never*p[t]['survival'] + sum(p[t]['beta']) if t else float(sum(p[t]['beta']))
        positive += never*(1-allmiss[t])
        never *= allmiss[t]
    tail = [1.] * T
    for t in range(T-2, -1, -1):
        tail[t] = 1-p[t+1]['survival'] + p[t+1]['survival']*allmiss[t+1]*tail[t+1]
    weights = {}
    for mask, idx in legal_masks_multi(pts, meter):
        selected = {pts[i][0]:np.asarray(pts[i][1], float) for i in idx}
        first = min(opps[k]['t'] for k in selected)
        last = max(opps[k]['t'] for k in selected)
        mass = 0.
        for birth in range(first+1):
            for c, beta in enumerate(p[birth]['beta']):
                if beta == 0:continue
                mu = p[birth]['birth_means'][c].copy()
                C = model.birth_covariances[c].copy()
                w = float(beta)
                for t in range(birth, last+1):
                    meter.tick()
                    if t > birth:
                        A = p[t]['A']
                        mu = A @ mu + p[t]['u']
                        C = A @ C @ A.T + model.process_covariance
                        w *= p[t]['survival']
                    for k in by_time[t]:
                        item = opps[k]
                        if k in selected:
                            y = selected[k]
                            H = item['H']
                            v = y-H@mu-item['offset']
                            S = H@C@H.T+item['R']
                            density = model.density(v,np.zeros(model.M),S)
                            w *= item['pd'] * density
                            K = np.linalg.solve(S, H@C).T
                            mu = mu+K@v
                            C = C-K@S@K.T
                            C = (C+C.T)/2
                        else:
                            w *= 1-item['pd']
                mass += w * tail[last]
        weights[mask] = float(mass)
    result=assemble(weights,clutter,positive+sum(item['clutter'] for item in opps),meter)
    result.update({'family':'CONTINUOUS_GAUSSIAN_MULTI_SENSOR_INDEPENDENT_POINT','construction':'FIRST_DETECTION_KALMAN_A',
                   'physical_epochs':T,'active_opportunities':len(opps),'mark_count':len(pts),
                   'opportunity_law_digest':digest([ep.to_dict() for ep in epochs]),'clock_mode':clock_mode})
    return result


def likelihood_b(model, epochs, fields, budget=Budget(), *, clock_mode='FIXED'):
    """Enumerate every physical life path and compute dense joint Gaussian mark laws."""
    p, opps, by_time, pts, clutter, meter = prepared(model, epochs, fields, budget, clock_mode=clock_mode)
    T = len(epochs)
    X = model.X
    masks = list(legal_masks_multi(pts, meter))
    weights = {mask:0. for mask,_ in masks}
    positive = 0.
    for b in range(T):
        for c,beta in enumerate(p[b]['beta']):
            if beta == 0:continue
            mu = p[b]['birth_means'][c].copy()
            C = model.birth_covariances[c].copy()
            intensity = float(beta)
            for end in range(b,T):
                meter.tick()
                if end > b:
                    A=p[end]['A']
                    cross = C[:, -X:]@A.T
                    C=np.block([[C,cross],[cross.T,A@C[-X:,-X:]@A.T+model.process_covariance]])
                    mu=np.concatenate([mu,A@mu[-X:]+p[end]['u']])
                    intensity *= p[end]['survival']
                physical=intensity*(1-p[end+1]['survival'] if end<T-1 else 1.)
                q0 = math.prod(1-opps[k]['pd'] for t in range(b,end+1) for k in by_time[t])
                positive += physical*(1-q0)
                for mask,idx in masks:
                    meter.tick()
                    selected = {pts[i][0]:np.asarray(pts[i][1],float) for i in idx}
                    if any(opps[k]['t'] < b or opps[k]['t'] > end for k in selected):
                        continue
                    pw=physical*math.prod(item['pd'] if k in selected else 1-item['pd']
                                          for t in range(b,end+1) for k in by_time[t]
                                          for item in (opps[k],))
                    if pw == 0:continue
                    HH=np.zeros((len(idx)*model.M,len(mu)))
                    yy=[]; offset=[]; R=[]
                    for j,i in enumerate(idx):
                        k=pts[i][0]
                        item=opps[k]
                        t=item['t']
                        HH[j*model.M:(j+1)*model.M,(t-b)*X:(t-b+1)*X]=item['H']
                        yy.extend(pts[i][1]);offset.extend(item['offset']);R.append(item['R'])
                    S=HH@C@HH.T+block_diag(*R)
                    predicted=HH@mu+np.asarray(offset)
                    weights[mask]+=pw*model.density(np.asarray(yy),predicted,S)
    result=assemble(weights,clutter,positive+sum(item['clutter'] for item in opps),meter)
    result.update({'family':'CONTINUOUS_GAUSSIAN_MULTI_SENSOR_INDEPENDENT_POINT','construction':'COMPLETE_HISTORY_DENSE_B',
                   'physical_epochs':T,'active_opportunities':len(opps),'mark_count':len(pts),
                   'opportunity_law_digest':digest([ep.to_dict() for ep in epochs]),'clock_mode':clock_mode})
    return result


def clock_mixture_evidence(model, hypotheses, fields, *, budget=Budget(), algorithm='A'):
    """Integrate a *complete predeclared joint* assignment of sensor events to epochs.

    Hypotheses are (prior, complete epoch tuple). Prior probabilities must be
    chosen from external clock calibration, not fitted after viewing marks.
    Sensor source bytes/event identity must be the same under every hypothesis.
    Each hypothesis must assign each event to an epoch intersecting its
    time-error interval. No independence between clock assignments is presumed.
    """
    from scipy.special import logsumexp
    if algorithm not in ('A','B') or not 1<=len(hypotheses)<=16:
        raise Refusal('clock mixture algorithm/hypothesis count')
    probs=[];logs=[];event_set=None
    for weight, epochs in hypotheses:
        w=_number(weight,'clock hypothesis prior')
        if not 0<=w<=1:raise Refusal('clock probability outside [0,1]')
        validate_epochs(model,epochs,fields,clock_mode='EXPLICIT_HYPOTHESIS')
        this={o.event_id:digest({k:v for k,v in asdict(o).items() if k!='epoch'})
              for ep in epochs for o in ep.opportunities}
        if event_set is None:event_set=this
        elif this!=event_set:raise Refusal('clock hypotheses must use identical raw sensor evidence and revision')
        result=(likelihood_a if algorithm=='A' else likelihood_b)(model,epochs,fields,budget,clock_mode='EXPLICIT_HYPOTHESIS')
        logs.append(result['log_evidence'])
        probs.append(w)
    if not math.isclose(math.fsum(probs),1.,rel_tol=0.,abs_tol=1e-12):
        raise Refusal('complete joint clock hypothesis probabilities must sum to one')
    z=float(logsumexp([math.log(p)+l if p else -math.inf for p,l in zip(probs,logs)]))
    return {'log_evidence':z,'posterior_clock_weights':[float(math.exp(math.log(p)+l-z)) if p else 0. for p,l in zip(probs,logs)],
            'prior_clock_weights':probs,'per_hypothesis_log_evidence':logs,
            'status':'BOUNDED_EXPLICIT_JOINT_CLOCK_HYPOTHESES','field_path_conditioned':True}


def finite_field_marginal(model,epochs,*,algorithm='A',budget=Budget()):
    """Sum bounded continuous-mark multisensor likelihood over finite field paths.

    The marginal field posterior is conditional on a declared finite Markov
    field prior. No general continuous-Gaussian field integration/certificate.
    """
    from scipy.special import logsumexp
    from .reference import finite_paths
    if algorithm not in ('A','B','PMBM'):
        raise Refusal('finite field multisensor algorithm')
    if algorithm == 'PMBM':
        from .gaussian_multisensor_pmbm import GaussianMultiSensorPMBM
    paths=[]; logs=[]
    for fields,w in finite_paths(model,len(epochs),budget):
        if algorithm=='PMBM':
            tr=GaussianMultiSensorPMBM(model,budget)
            tr.run_epochs(epochs,fields)
            evidence=tr.log_evidence
        else:
            fn=likelihood_a if algorithm=='A' else likelihood_b
            evidence=fn(model,epochs,fields,budget)['log_evidence']
        paths.append(fields)
        logs.append(math.log(w)+evidence)
    if not logs:raise Refusal('empty finite field prior support')
    z=float(logsumexp(logs));weights=np.exp(np.asarray(logs)-z)
    ff=np.asarray(paths)
    mu=np.einsum('n,ntk->tk',weights,ff)
    cov=np.einsum('n,ntk,ntl->tkl',weights,ff-mu,ff-mu)
    return {'log_evidence':z,'field_mean':mu.tolist(),'field_covariance':cov.tolist(),
            'field_paths':len(paths),'status':'FINITE_FIELD_EXHAUSTIVE_MULTISENSOR_BINARY64',
            'model_digest':model.digest,'algorithm':algorithm}
