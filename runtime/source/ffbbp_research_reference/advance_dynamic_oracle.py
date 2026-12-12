"""Finite two-epoch comparison and synthetic predictive experiment.

Shares B016 transition enumeration and input validation, while using explicit
origin assignments, direct Poisson probabilities and a *batch* Gaussian solve
instead of the sequential innovations and graph proposals of the main engine.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.special import ndtr

from ffbbp.common import BudgetExceeded, NumericInconclusive, Refusal, digest
from ffbbp.advance_dynamic import Kernel, validate, LAW
from ffbbp.u05_joint import demo_model
from ffbbp.variable_group import epoch_likelihood
from ffbbp.variable_group_smc import VariableGTransitionSampler


def _population(model, world):
    field, _, live, partition = world
    amps = sum(sum(model.group.influence_options[v]) for _, _, v in live)
    first = model.group.field_values[field][0]
    group_pairs = len(live)-len(partition)
    rate = model.count_rate * math.exp(
        first*model.count_field_gain + len(live)*model.count_population_gain
        + group_pairs*model.count_group_gain + amps*model.count_influence_gain)
    mean = (model.operator_intercept + first*model.operator_field_gain
            + len(live)*model.operator_population_gain + group_pairs*model.operator_group_gain
            + amps*model.operator_influence_gain)
    x = sum(site for _, site, _ in live)/max(1, len(live))
    return rate, mean, x


def batch_reference(model, epochs, *, kernel=Kernel(), max_paths=20000):
    validate(model, epochs, kernel, 'SYNTHETIC_DEVELOPMENT')
    if model.continuous or model.base.max_ever_born > 2 or len(epochs) > 2:
        raise Refusal('bounded finite reference')
    if type(max_paths) is not int or not 1 <= max_paths <= 20000:
        raise BudgetExceeded('reference work cap')
    histories = [((), 1.)]
    for _ in epochs:
        children = []
        for path, prior in histories:
            old = path[-1][0] if path else None
            for state, tag, p in model.group.transition_events(old, max_terms=2000):
                if p > 0:
                    if len(children) >= max_paths:
                        raise BudgetExceeded('reference history cap')
                    children.append((path+((state, tag),), prior*p))
        histories = children
    if not math.isclose(math.fsum(p for _, p in histories), 1., rel_tol=0., abs_tol=1e-11):
        raise NumericInconclusive('reference prior normalization')
    n = len(epochs)
    times = np.array([e.event_time for e in epochs])
    which = [i for i, e in enumerate(epochs) if e.o.status == 'ACTIVE']
    noise = np.diag([epochs[i].o.variance for i in which])
    values = np.array([epochs[i].o.reading for i in which])
    logs, means, second = [], [], []
    for path, prior in histories:
        logmass = math.log(prior)
        xs, pred = [], []
        for (s, _), ep in zip(path, epochs):
            rate, mean, x = _population(model, s)
            xs.append(x)
            pred.append(mean)
            logmass += math.log(epoch_likelihood(model.group, s, ep.h, 'A'))
            if ep.c.status == 'ACTIVE':
                lam = rate * ep.c.exposure
                k = ep.c.count
                logmass += math.log(lam**k*math.exp(-lam)/math.factorial(k))
        G = kernel.variance * np.exp(-.5*((np.subtract.outer(times, times)/kernel.seconds)**2
                                        + (np.subtract.outer(xs, xs)/kernel.metres)**2))
        if which:
            resid = values - np.array(pred)[which]
            V = G[np.ix_(which, which)] + noise
            sign, logdet = np.linalg.slogdet(V)
            if sign <= 0:
                raise NumericInconclusive('invalid Gaussian determinant')
            A = np.linalg.inv(V)
            logmass -= .5*(len(which)*math.log(2*math.pi)+logdet+resid @ A @ resid)
            cross = G[:, which]
            mu = cross @ A @ resid
            cov = G-cross @ A @ cross.T
        else:
            mu, cov = np.zeros(n), G
        logs.append(float(logmass))
        means.append(mu)
        second.append(cov+np.outer(mu, mu))
    masses = np.exp(np.asarray(logs)-max(logs))
    if not np.all(masses > 0):
        raise NumericInconclusive('reference mass underflow')
    logz = max(logs) + math.log(float(masses.sum()))
    weights = masses / masses.sum()
    m = np.einsum('i,ij->j', weights, np.asarray(means))
    C = np.einsum('i,ijk->jk', weights, np.asarray(second))-np.outer(m, m)
    rows = []
    for t in range(n):
        def prob(test):
            return math.fsum(w for (path, _), w in zip(histories, weights) if test(*path[t]))
        rows.append(dict(
            cardinality={str(i): prob(lambda s, ev: len(s[2]) == i) for i in range(model.group.max_live+1)},
            field={str(i): prob(lambda s, ev: s[0] == i) for i in range(len(model.base.field_values))},
            group_events={v: prob(lambda s, ev: ev == v) for v in ('STAY','SPLIT','MERGE')},
            p_joined=prob(lambda s, ev: any(len(g)>1 for g in s[3]))))
    return dict(log_evidence=logz, smoothed=rows, model_sha256=digest([LAW, model, kernel]),
                observations_sha256=digest(epochs), gp_at_latent_centroids=dict(
        mean=m.tolist(), covariance=C.tolist()), paths=len(histories), shares_transition_law=True)


def differences(result, reference):
    """Report maximum absolute errors over actual coordinates, not full trajectory TV."""
    if any(result[key] != reference[key] for key in ('model_sha256','observations_sha256')):
        raise Refusal('different target or data')
    out = {'log_evidence' : abs(result['log_evidence']-reference['log_evidence'])}
    if len(result['smoothed']) != len(reference['smoothed']):
        raise Refusal('different horizons')
    for key in ('cardinality', 'field', 'group_events'):
        out[key] = max(abs(a[key][v]-b[key][v]) for a, b in zip(
            result['smoothed'], reference['smoothed']) for v in b[key])
    out['co_group'] = max(abs((a['group_pairs'][0]['p_present_and_cogroup']
                               if a['group_pairs'] else 0.)-b['p_joined'])
                          for a, b in zip(result['smoothed'], reference['smoothed']))
    for key in ('mean','covariance'):
        out['gp_'+key] = float(np.max(np.abs(np.asarray(result['gp_at_latent_centroids'][key])
                                           - reference['gp_at_latent_centroids'][key])))
    return out


def predictive_calibration():
    """Fixed 256 paired O-only simulations. No tuning or exclusions on outcomes.

    The conditional predictive law for O1 given O0 is a mixture over all 100
    possible one-ordinal histories. Evaluation simulates the population using
    the rejection sampler and draws bivariate O jointly with a Cholesky factor.
    """
    model = demo_model(continuous=False, max_live=1, max_ever_born=1)
    kernel = Kernel()
    seed, count, noise = 310031, 256, .5
    sampler = VariableGTransitionSampler(model.group, seed=seed)
    rng = np.random.default_rng(seed+1)
    scale = kernel.variance + noise

    def params(first, second):
        _, a, x = _population(model, first)
        _, b, y = _population(model, second)
        cov = kernel.variance * math.exp(-.5*(1/kernel.seconds**2 + ((x-y)/kernel.metres)**2))
        return a, b, cov

    histories = [(p*q, *params(u,v)) for u, _, p in model.group.transition_events(None)
                 for v, _, q in model.group.transition_events(u)]
    prior, y0, y1, offdiag = np.array(histories).T
    if len(histories) != 100 or not math.isclose(float(prior.sum()), 1., abs_tol=1e-12):
        raise Refusal('calibration world changed')
    deviations = np.sqrt(scale-offdiag**2/scale)
    pits, scores = [], []
    for _ in range(count):
        u, _, _ = sampler.sample(None)
        v, _, _ = sampler.sample(u)
        a, b, c = params(u, v)
        obs = [a, b]+np.linalg.cholesky([[scale, c], [c, scale]]) @ rng.standard_normal(2)
        w = prior * np.exp(-.5*(obs[0]-y0)**2/scale)
        w /= w.sum()
        z = (obs[1]-y1-offdiag*(obs[0]-y0)/scale)/deviations
        pits.append(float(w @ ndtr(z)))
        scores.append(math.log(float(w @ (np.exp(-.5*z*z)/(math.sqrt(2*math.pi)*deviations)))))
    hits = sum(.05 <= p <= .95 for p in pits)
    observed = hits/count
    # Wilson nominal 95%, repeated-simulation description only.
    z = 1.959963984540054
    den = 1+z*z/count
    centre = (observed+z*z/(2*count))/den
    half = z*math.sqrt(observed*(1-observed)/count+z*z/(4*count*count))/den
    return dict(seed=seed, unit='one synthetic two-epoch history', simulations=count,
                active='O only, independent H and C absent', scope='one ordinal, exact predictive mixture',
                nominal=.9, covered=hits, coverage=observed, wilson_95=[centre-half, centre+half],
                pit_deciles=np.histogram(pits, bins=np.linspace(0.,1.,11))[0].tolist(),
                mean_log_density=math.fsum(scores)/count, physical_validation=False,
                smc_calibration=False)
