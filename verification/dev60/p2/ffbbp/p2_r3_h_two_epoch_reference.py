"""P2-R3: exact, bounded synthetic TWO-EPOCH H Janossy/soft-history reference.

This is a *Bernoulli* population model containing at most one physical target.
It is intentionally not P2-R2's Poisson population reference, a PMBM filter,
a learned tracker, or a real-source/identity-admission endpoint.

For each physical epoch there are two simultaneous sensor opportunities.
A target generates at most one mark per sensor; clutter is an unrestricted
independent Poisson point process. The reference evaluates Janossy densities
only for <=2 marks per opportunity. The support restriction on what this
reference evaluates does NOT renormalize or truncate the underlying PPP law.

At most one target is present at each epoch. Its existence follows a Bernoulli
birth/survival law. A target surviving both epochs has a Gaussian Markov state;
a target born at epoch 1 has a separate Gaussian birth distribution. A SINGLE
Gaussian bias can be shared over all active target measurements across both
epochs, producing nonzero cross-sensor and cross-epoch covariance. Conditional
on state and bias, measurement noise is independent. Exactly ONE state
transition is applied between the two physical epochs, never per sensor.

The output retains full soft joint existence-origin components, conditional
Gaussian latent moments, history marginals and smoothed conditional moments.
No hard assignments or real-source permissions are produced.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
from typing import Any

import numpy as np

PROFILE = 'P2R3_H_BERNOULLI_TWO_EPOCH_SHARED_BIAS_V1'
CLAIM_CEILING = 'PRIVATE_SOFT_ONLY_SYNTHETIC_H_REFERENCE_DENY_FULL_RELEASE'
STATUSES = frozenset(('ACTIVE', 'SCHEDULED_MISSING', 'UNAVAILABLE'))
MAX_MARKS_PER_OPPORTUNITY = 2
MAX_COMPONENTS = 324


class HTwoEpochRefusal(ValueError):
    """Wrong/unsupported law, invalid acquisition or numerical failure."""


def _exact(d: Any, keys: set[str], what: str) -> None:
    if type(d) is not dict or set(d) != keys:
        raise HTwoEpochRefusal(what + ': exact fields required')


def _num(value: Any, name: str, lower: float, upper: float) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise HTwoEpochRefusal(name + ': finite real required')
    f = float(value)
    if not lower <= f <= upper:
        raise HTwoEpochRefusal(name + ': outside bounded support')
    return f


def _sha(value: Any) -> str:
    if type(value) is not str or len(value) != 64 or not all(c in '0123456789abcdef' for c in value) or value == '0'*64:
        raise HTwoEpochRefusal('synthetic source hash not canonical nonzero SHA-256')
    return value


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _normal(y: float, mean: float, var: float) -> float:
    return math.exp(-.5*(y-mean)**2/var)/math.sqrt(2*math.pi*var)


def _validate(case: Any) -> tuple[dict, list[dict]]:
    _exact(case, {'profile', 'provenance', 'selection_law', 'physical_epoch_times',
                  'model', 'opportunities'}, 'case')
    if (case['profile'] != PROFILE or case['provenance'] != 'SYNTHETIC'
            or case['selection_law'] != 'EXOGENOUS_FIXED' or type(case['physical_epoch_times']) is not list
            or case['physical_epoch_times'] != [0.0, 1.0]):
        raise HTwoEpochRefusal('wrong model law, source authority, selection or physical epochs')
    m = case['model']
    params = {'initial_exist': (0, 1), 'survival': (0, 1), 'late_birth': (0, 1),
              'x0_mean': (-5, 5), 'x0_variance': (.01, 8),
              'x1_birth_mean': (-5, 5), 'x1_birth_variance': (.01, 8),
              'transition_a': (-2, 2), 'transition_offset': (-5, 5),
              'process_variance': (.01, 8), 'bias_variance': (0, 5)}
    _exact(m, set(params), 'model')
    model = {k: _num(m[k], k, *v) for k, v in params.items()}
    obs = case['opportunities']
    if type(obs) is not list or len(obs) != 4:
        raise HTwoEpochRefusal('exactly four sensor opportunities, two per physical epoch')
    roots = []
    parsed = []
    for i, s in enumerate(obs):
        _exact(s, {'epoch', 'sensor_id', 'event_time', 'status', 'source_sha256', 'h',
                   'offset', 'noise_variance', 'detection', 'clutter_rate', 'clutter_mean',
                   'clutter_variance', 'marks'}, 'sensor')
        expected_epoch = i//2
        expected_sensor = 'AB'[i%2]
        if (type(s['epoch']) is not int or s['epoch'] != expected_epoch or
            s['sensor_id'] != expected_sensor or type(s['event_time']) not in (int, float) or
            float(s['event_time']) != float(expected_epoch) or s['status'] not in STATUSES):
            raise HTwoEpochRefusal('sensor index / same-time epoch mismatch or unsupported opportunity status')
        roots.append(_sha(s['source_sha256']))
        q = {k: _num(s[k], k, *limits) for k, limits in {
              'h': (-4, 4), 'offset': (-8, 8), 'noise_variance': (.01, 12),
              'detection': (0, 1), 'clutter_rate': (0, 3), 'clutter_mean': (-8, 8),
              'clutter_variance': (.01, 15)}.items()}
        if type(s['marks']) is not list or len(s['marks']) > MAX_MARKS_PER_OPPORTUNITY:
            raise HTwoEpochRefusal('at most two observed marks per opportunity in this reference')
        q['marks'] = [_num(y, 'mark', -15, 15) for y in s['marks']]
        if s['status'] != 'ACTIVE' and q['marks']:
            raise HTwoEpochRefusal('unavailable/missing opportunity cannot contain measurements')
        q.update({'epoch': expected_epoch, 'sensor_id': expected_sensor, 'status': s['status'],
                  'source_sha256': roots[-1]})
        parsed.append(q)
    if len(set(roots)) != 4:
        raise HTwoEpochRefusal('source evidence repeated or misbound')
    return model, parsed


def _prior(history: str, m: dict) -> tuple[list[str], np.ndarray, np.ndarray]:
    """Gaussian latent prior with only physically existing states plus global bias."""
    names = []
    mean = []
    if history[0] == '1':
        names.append('x0'); mean.append(m['x0_mean'])
    if history[1] == '1':
        names.append('x1')
        mean.append(m['transition_a']*m['x0_mean']+m['transition_offset']
                    if history[0] == '1' else m['x1_birth_mean'])
    if m['bias_variance'] > 0:
        names.append('bias'); mean.append(0.)
    C = np.zeros((len(names), len(names)), dtype=float)
    if 'x0' in names:
        i = names.index('x0'); C[i, i] = m['x0_variance']
    if 'x1' in names:
        i = names.index('x1')
        if 'x0' in names:
            C[i, i] = m['transition_a']**2*m['x0_variance'] + m['process_variance']
            j = names.index('x0'); C[i, j] = C[j, i] = m['transition_a']*m['x0_variance']
        else:
            C[i, i] = m['x1_birth_variance']
    if 'bias' in names:
        C[names.index('bias'), names.index('bias')] = m['bias_variance']
    return names, np.asarray(mean, dtype=float), C


def _normal_marginal(
        names: list[str], mean: np.ndarray, cov: np.ndarray,
        detected: list[tuple[dict, float]]) -> tuple[float, np.ndarray, np.ndarray]:
    if not detected:
        return 1.0, mean.copy(), cov.copy()
    H = np.zeros((len(detected), len(names)), dtype=float)
    obs = np.zeros(len(detected), dtype=float)
    predicted_offset = np.zeros(len(detected), dtype=float)
    r = np.zeros(len(detected), dtype=float)
    for i, (s, y) in enumerate(detected):
        xname = 'x' + str(s['epoch'])
        H[i, names.index(xname)] = s['h']
        if 'bias' in names:
            H[i, names.index('bias')] = 1.
        obs[i] = y; predicted_offset[i] = s['offset']; r[i] = s['noise_variance']
    S = H @ cov @ H.T + np.diag(r)
    sign, logdet = np.linalg.slogdet(S)
    if sign <= 0:
        raise HTwoEpochRefusal('target observation covariance not positive definite')
    residual = obs-predicted_offset-H@mean
    q = np.linalg.solve(S, residual)
    density = math.exp(-0.5*(len(obs)*math.log(2*math.pi)+logdet+float(residual@q)))
    K = np.linalg.solve(S, H@cov).T
    updated_mean = mean+K@residual
    updated_cov = cov-K@H@cov
    updated_cov = (updated_cov+updated_cov.T)*.5
    if np.any(np.diag(updated_cov) < -1e-9):
        raise HTwoEpochRefusal('invalid posterior covariance')
    return density, updated_mean, updated_cov


def two_epoch_reference(case: dict) -> dict:
    """Return the exact bounded two-epoch Janossy/soft-history Gaussian mixture."""
    m, opportunities = _validate(case)
    r, ps, pb = (m[k] for k in ('initial_exist', 'survival', 'late_birth'))
    prior_history = {
       '00': (1-r)*(1-pb), '01': (1-r)*pb,
       '10': r*(1-ps), '11': r*ps,
    }
    void = math.fsum(s['clutter_rate'] for s in opportunities if s['status'] == 'ACTIVE')
    components = []
    total = 0.0
    for history, hist_weight in prior_history.items():
        if hist_weight == 0:continue
        names, mu, cov = _prior(history, m)
        options = []
        for s in opportunities:
            # None = all marks are clutter and target (if alive) is missed.
            choices = [None]
            if s['status'] == 'ACTIVE' and history[s['epoch']] == '1':
                choices.extend(range(len(s['marks'])))
            options.append(choices)
        for assignment in itertools.product(*options):
            scalar = hist_weight
            target_observations = []
            origin = {}
            for s, selected in zip(opportunities, assignment):
                if s['status'] != 'ACTIVE':
                    continue
                is_alive = history[s['epoch']] == '1'
                scalar *= (s['detection'] if selected is not None else
                           (1-s['detection'] if is_alive else 1.))
                if not scalar:break
                for j, y in enumerate(s['marks']):
                    label = f"E{s['epoch']}_{s['sensor_id']}_{j}"
                    if selected == j:
                        origin[label] = 'TARGET'
                        target_observations.append((s, y))
                    else:
                        origin[label] = 'CLUTTER'
                        scalar *= s['clutter_rate']*_normal(y, s['clutter_mean'], s['clutter_variance'])
                if not scalar:break
            if not scalar:continue
            density, postmu, postcov = _normal_marginal(names, mu, cov, target_observations)
            w = scalar*density
            if w == 0:continue
            if not math.isfinite(w) or w < 0:
                raise HTwoEpochRefusal('invalid integrated component weight')
            components.append({'history': history,
                               'origin_map': origin,
                               'assignment': [x for x in assignment],
                               'latent_names': names,
                               'latent_mean': [float(x) for x in postmu],
                               'latent_covariance': postcov.tolist(),
                               'intensity': w})
            total += w
            if len(components) > MAX_COMPONENTS:
                raise HTwoEpochRefusal('maximum joint hypothesis budget exceeded')
    if not total > 0 or not math.isfinite(total):
        raise HTwoEpochRefusal('zero or nonfinite Janossy density: no possible explanation')
    history_probs = {k: 0.0 for k in ('00', '01', '10', '11')}
    origin_probs = {f"E{s['epoch']}_{s['sensor_id']}_{j}": {'TARGET': 0.0, 'CLUTTER': 0.0}
                    for s in opportunities for j in range(len(s['marks']))}
    conditional = {}
    for c in components:
        c['probability'] = c['intensity']/total
        history_probs[c['history']] += c['probability']
        for label, kind in c['origin_map'].items():
            origin_probs[label][kind] += c['probability']
    for ep in range(2):
        name = 'x'+str(ep)
        subset = [c for c in components if c['history'][ep] == '1']
        mass = math.fsum(c['probability'] for c in subset)
        mean_x = None; variance_x = None
        if mass > 0:
            mean_x = math.fsum(c['probability']*c['latent_mean'][c['latent_names'].index(name)]
                               for c in subset)/mass
            variance_x = math.fsum(c['probability']*(
                c['latent_covariance'][c['latent_names'].index(name)][c['latent_names'].index(name)] +
                (c['latent_mean'][c['latent_names'].index(name)]-mean_x)**2)
                for c in subset)/mass
            variance_x = max(0., variance_x)
        conditional[f'epoch{ep}'] = {
            'existence_probability': mass,
            'conditional_mean': mean_x,
            'conditional_variance': variance_x,
        }
    density = math.exp(-void)*total
    if density == 0 or not math.isfinite(density):
        raise HTwoEpochRefusal('underflowed/nonfinite evidence')
    return {'profile': PROFILE, 'provenance': 'SYNTHETIC',
            'case_sha256': _digest(case), 'physical_epochs': 2,
            'state_transitions': 1, 'source_sha256': [s['source_sha256'] for s in opportunities],
            'opportunity_statuses': [s['status'] for s in opportunities],
            'janossy_density': density, 'log_evidence': math.log(total)-void,
            'poisson_clutter_void_exponent': -void,
            'prior_history_probabilities': prior_history,
            'history_probabilities': history_probs,
            'soft_origin_probabilities': origin_probs,
            'smoothing': conditional,
            'components': components,
            'component_count': len(components),
            'janossy_support': 'FULL_PPP_CLUTTER_DENSITY_EVALUATED_AT_0_TO_2_MARKS_PER_OPPORTUNITY',
            'claim_ceiling': CLAIM_CEILING}
