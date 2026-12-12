"""Fixed-horizon, cluster-aware synthetic calibration and usefulness protocol."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from fractions import Fraction as Q
from math import factorial

from .advance_science import (
    CLASS_THRESHOLD, FALSE_ALARM_CAP, FIXTURE, PINS, PRIOR, ROOT, THETA, WORLDS,
    require, run_finite, sha,
)

# This calibration study has a different law from the six-rival study.
# 2 strata x 14 endpoints x 3 controls. Replicas never enter the effective n.
N = 4608
REPLICAS = 3
NUM_ENDPOINTS = 14
RADIUS = Q(1, 32)
ALPHA = Q(1, 20)
RULES = {'oracle': (1, 9), 'vacuous': (5, 5), 'reversed': (9, 1)}
SEED = 'FFBBP_BINARY_POSTERIOR_CONTROL_20261212_v1'
RECORDS = ROOT / 'records'
PROGRAMME = 'PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE'


def serialized(data):
    def exact(x):
        if type(x) is Q:
            return str(x)
        raise TypeError(type(x).__name__)
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False, default=exact) + '\n').encode()


def design():
    sources = ['ffbbp/advance_science.py', 'ffbbp/advance_science_design.py',
               'scripts/advance_science.py']
    return {
        'schema': 'FFBBP_PRIVATE_SCIENCE_DESIGN_2', 'programme': PROGRAMME,
        'kind': 'synthetic local regression protocol, not independent preregistration',
        'parents': {**PINS, 'science_r83_fixture.json': sha(FIXTURE)},
        'implementation': {name: sha(ROOT / 'source' / name) for name in sources},
        'finite': {
            'tasks': ['B030', 'B031', 'B032', 'B033', 'B034'],
            'worlds': WORLDS, 'field_target': THETA, 'id_prior': PRIOR,
            'predictors': ['independent','matched_rate','availability','high_only','complete'],
            'distribution_shift': 'fixed forecasts under 0, 1/4, 1/2, 3/4, 1 weight on independent law',
            'channel_control': 'hypothetical binary response gaps 0, 1/8, 1/4, 1/2 with no decision change',
            'claim': 'synthetic predictive law class only, abstain on causal attribution',
            'model': 'R83/R90 ordered-slot expansion plus five countermodels',
            'sample_unit': 'one complete three-epoch word in exactly one score mode',
            'support': {'all_scores': 1331, 'high_only': 125},
            'base_measure': 'finite counting in separate interfaces, unavailable is a random atom',
            'dependence': 'driver and informative availability linked across epochs',
            'tails': 'bounded three-slot support, enumerate every word, no clipping',
            'horizon_epochs': 3, 'filtration': 'observed prefix of length two for terminal prediction',
            'selection': 'none, exact enumeration of both alphabets',
            'stopping': 'fixed, no interim looks', 'evidence': 'exact rational finite sum',
            'comparison': 'terminal available with positive high count, binary Brier',
            'pair_direction': 'left alternative, right null, randomized size 1/20',
            'kernel_correspondence': {
                'FFBBP_public_baseline': '5bc31d47b95be6350804ead655ca6bb9ccb3dc5f',
                'initial': 'sum pi over each quotient fiber',
                'transitions': 'sum K(x,u) over q(u)=b equals Kbar(q(x),b)',
                'emissions': 'O(x,y) equals Obar(q(x),y)',
                'event_odds': 'FFBBP.ObservationEvidence.priorOddsOfCommonLaw',
                'factorization': 'FFBBP.ObservationEvidence.identifiableIffAttainedFactor',
                'data_processing': 'FFBBP.ChannelVariation.channelVariationBound',
                'risk': 'FFBBP.FiniteDecisionLaws.ruleEventPerturbation',
                'PermanssonLean': 'KernelIntertwines hypotheses checked by finite arithmetic only',
            },
            'comparator': 'independent slots', 'null_fpr_cap': FALSE_ALARM_CAP,
            'class_posterior_threshold': CLASS_THRESHOLD,
            'cross_interface_pooling': False, 'lean_instance_checked': False,
        },
        'calibration': {
            'tasks': ['G104', 'B034', 'B057'],
            'model': 'fair latent bit and 90 percent accurate binary signal',
            'estimands': ['conditional latent-set coverage', 'posterior calibration by signal',
                          'singleton frequency', 'Brier improvement against 1/2',
                          'power and false alarm for posterior >= 9/10',
                          'randomized posterior PIT bin frequencies'],
            'sample_unit': 'one independent synthetic cluster per stratum and index',
            'support': 'binary latent and signal with equal stratum weights, finite PIT bins',
            'dependence': 'arbitrary dependence within cluster copies, independent clusters assumed',
            'replicas': REPLICAS, 'effective_n_per_signal': N, 'signal_strata': [0, 1],
            'filtration': 'forecast fixed by signal before cluster label and tie draw',
            'selection': 'all planned clusters in order, same clusters and tie draws across controls',
            'stopping': 'fixed per stratum, no early stop, partial or extended panels refused',
            'tails': 'each mean has range width one, two-sided Hoeffding with union bound',
            'evidence': 'deterministic pseudorandom unit checks under declared conditional model',
            'seed_label': SEED, 'tie_rule': 'uniform in the posterior atom, ten equal PIT bins',
            'forecasts_in_tenths': RULES, 'credible_level': Q(9, 10),
            'family_alpha': ALPHA, 'simultaneous_half_width': RADIUS,
            'means_per_control_stratum': NUM_ENDPOINTS,
            'requirements': criteria(), 'physical_or_protected_study': False,
        },
    }


def criteria():
    return {'coverage_low': Q(17, 20), 'coverage_high': Q(19, 20),
            'conditional_calibration_abs_max': Q(1, 20), 'pit_abs_max': Q(1, 20),
            'singleton_min': Q(9, 10), 'gain_min': Q(1, 10),
            'sensitivity_min': Q(4, 5), 'false_alarm_max': Q(1, 5)}


def concentration_check(n=N, radius=RADIUS):
    """Use a lower bound for exp(x) to avoid certifying based on rounded logs."""
    require(type(n) is int and 1 <= n <= N and type(radius) is Q and 0 < radius < 1,
            'invalid design')
    count = 2 * len(RULES) * NUM_ENDPOINTS
    x = 2 * n * radius**2
    partial = sum((x**k / factorial(k) for k in range(25)), Q())
    bound = 2 * count / partial
    require(bound <= ALPHA, 'insufficient number of independent clusters')
    return {'simultaneous_means': count, 'family_error_bound': bound,
            'exponential_argument': x, 'terms': 25,
            'condition': 'independent clusters under declared design'}


def draw(index, signal, stream, width):
    """Deterministic pseudorandom test data. Reject excess byte values before modulo."""
    cutoff = 256 - 256 % width
    for attempt in range(16):
        data = f'{SEED}|{signal}|{index}|{stream}|{attempt}'.encode()
        for b in hashlib.sha256(data).digest():
            if b < cutoff:
                return b % width
    raise RuntimeError('deterministic draw budget exceeded')


def panel(signal):
    require(type(signal) is int and signal in (0, 1), 'signal stratum')
    for i in range(N):
        # Conditional draw of the fair latent bit given this fixed signal.
        label = signal if draw(i, signal, 'latent', 10) < 9 else 1 - signal
        # 45 is a common multiple of the only possible posterior atom widths.
        yield (signal, i), (label,) * REPLICAS, draw(i, signal, 'tie', 45)


def summarize(rows, signal, tenths):
    """Evaluate every frozen cluster once. No frame-level independence assumption."""
    require(type(signal) is int and signal in (0, 1), 'stratum')
    require(type(tenths) is int and tenths in (1, 5, 9), 'unregistered posterior')
    hist = Counter()
    coverage = positives = count = 0
    singleton = tenths != 5
    for identity, labels, tie in rows:
        require(count < N and type(identity) is tuple and len(identity) == 2 and
                all(type(i) is int for i in identity) and identity == (signal, count),
                'duplicate, extra, switched or missing cluster')
        require(type(labels) is tuple and len(labels) == REPLICAS and
                all(type(y) is int and y in (0, 1) for y in labels) and len(set(labels)) == 1,
                'altered dependent copies')
        require(type(tie) is int and 0 <= tie < 45, 'randomized PIT tie')
        y = labels[0]
        positives += y
        coverage += int(not singleton or y == int(tenths == 9))
        # Posterior probability column widths on the 10-bin grid.
        left, width = (0, 10 - tenths) if y == 0 else (10 - tenths, tenths)
        hist[left + tie % width] += 1
        count += 1
    require(count == N, 'incomplete fixed horizon')
    p, rate = Q(tenths, 10), Q(positives, N)
    loss = rate * (1 - p)**2 + (1 - rate) * p**2
    bins = [Q(hist[k], N) for k in range(10)]
    return {'posterior': p, 'positive_rate': rate, 'coverage': Q(coverage, N),
            'effective_n': N, 'rows': N * REPLICAS, 'singleton_rate': Q(int(singleton)),
            'brier_gain': Q(1, 4) - loss, 'pit_bins': bins,
            'absolute_bias': abs(rate - p), 'max_pit_deviation': max(abs(b - Q(1, 10)) for b in bins)}


def conditional_rates(strata):
    """Ratio bounds use the simultaneous band for each stratum's positive rate."""
    low = [max(Q(), s['positive_rate'] - RADIUS) for s in strata]
    high = [min(Q(1), s['positive_rate'] + RADIUS) for s in strata]
    alarms = [s['posterior'] >= Q(9, 10) for s in strata]
    require(sum(low) > 0 and sum(high) < 2, 'population rate denominator unresolved')
    tp_low = sum((lo for lo, a in zip(low, alarms) if a), Q())
    fn_high = sum((hi for hi, a in zip(high, alarms) if not a), Q())
    fp_high = sum((1 - lo for lo, a in zip(low, alarms) if a), Q())
    tn_low = sum((1 - hi for hi, a in zip(high, alarms) if not a), Q())
    return tp_low / (tp_low + fn_high), fp_high / (fp_high + tn_low)


def assessment(name):
    require(name in RULES, 'unknown decision rule')
    strata = [summarize(panel(s), s, t) for s, t in enumerate(RULES[name])]
    sensitivity, false_alarm = conditional_rates(strata)
    c = criteria()
    checks = {
        'coverage': all(c['coverage_low'] <= s['coverage'] - RADIUS and
                        s['coverage'] + RADIUS <= c['coverage_high'] for s in strata),
        'calibration': all(s['absolute_bias'] + RADIUS <= c['conditional_calibration_abs_max']
                           for s in strata),
        'pit': all(s['max_pit_deviation'] + RADIUS <= c['pit_abs_max'] for s in strata),
        'sharpness': all(s['singleton_rate'] - RADIUS >= c['singleton_min'] for s in strata),
        'gain': all(s['brier_gain'] - RADIUS >= c['gain_min'] for s in strata),
        'sensitivity': sensitivity >= c['sensitivity_min'],
        'false_alarm': false_alarm <= c['false_alarm_max'],
    }
    return {'strata': strata, 'sensitivity_lower': sensitivity, 'false_alarm_upper': false_alarm,
            'criteria': checks, 'result': 'CONTROL_PASS' if all(checks.values()) else 'CONTROL_FAIL'}


def run():
    frozen = serialized(design())
    require((RECORDS / 'science_design.json').read_bytes() == frozen,
            'frozen design, input or implementation changed')
    bound = concentration_check()
    controls = {name: assessment(name) for name in RULES}
    require([controls[k]['result'] for k in RULES] ==
            ['CONTROL_PASS', 'CONTROL_FAIL', 'CONTROL_FAIL'], 'calibration control regression')
    return {'schema': 'FFBBP_PRIVATE_SCIENCE_2', 'programme': PROGRAMME,
            'design_sha256': hashlib.sha256(frozen).hexdigest(),
            'finite': run_finite(), 'concentration': bound, 'synthetic_controls': controls,
            'population_claim': False, 'causal_claim': False, 'independent_study': False}
