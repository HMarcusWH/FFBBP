"""Private, synthetic, exact finite observation laws for the three-epoch R90 interface.

The extra rivals are new countermodels. They do not inherit R90 product authority.
No empirical input, release authority or physical inference is accepted here.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from fractions import Fraction as Q
from itertools import combinations, product
from pathlib import Path

from . import r90_native_owner as native
from .common import Refusal
from ._resources import data_file
from .finite_quotient import check_quotient

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = data_file('records/science_r83_fixture.json')
PINS = {
    'r90_native_owner.py': '172a6469cef1bc061da2db7167683bf1c0ae0c609eb9044c6f7555958538b8fb',
    'finite_quotient.py': '7b2805ddf84e0738c9ea411265ba01627e3798f8c97c8739123536f0faa33eb4',
    'r90_native_contract.json': native.CONTRACT_SHA,
}
WORLDS = ('field', 'sensor', 'common_nuisance', 'independent', 'interaction', 'hybrid')
THETA = {m: int(m in ('field', 'hybrid')) for m in WORLDS}
# Allocate class mass first. The two aliases split one fifth, with unequal odds.
PRIOR = {'field': Q(3, 20), 'sensor': Q(1, 20),
         **{k: Q(1, 5) for k in WORLDS[2:]}}
MODES = ('all_scores', 'high_only')
SLOTS = ('absent', 'high', 'low')
DETAILS = (None,) + tuple(product(SLOTS, repeat=3))
STATES = tuple(product((0, 1), DETAILS))
FALSE_ALARM_CAP = Q(1, 20)
CLASS_THRESHOLD = Q(4, 5)


def require(condition, message):
    if not condition:
        raise Refusal(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixture():
    folder = Path(__file__).resolve().parent
    for name, target in PINS.items():
        require(sha(folder / name) == target, f'changed parent {name}')
    contract = json.loads((folder / 'r90_native_contract.json').read_bytes())
    require(sha(FIXTURE) == contract['fixture_sha256'], 'R83 fixture digest')
    return native.model_from_fixture(json.loads(FIXTURE.read_bytes()))


def observation(detail, mode):
    require(mode in MODES, 'unknown base measure')
    if detail is None:
        return None
    h = detail.count('high')
    return (h, detail.count('low')) if mode == 'all_scores' else h


def alphabet(mode):
    # Unavailable is a random outcome here, distinct from available zero.
    return tuple(dict.fromkeys(observation(d, mode) for d in DETAILS))


def check_law(row, support):
    require(set(row) == set(support), 'incomplete outcome space')
    require(all(type(p) is Q and 0 <= p <= 1 for p in row.values()), 'nonrational or invalid mass')
    require(sum(row.values()) == 1, 'unnormalized law')


def slot_prob(mark, detect, high):
    require(0 <= detect <= 1 and 0 <= high <= 1, 'slot outside support')
    return {'absent': 1 - detect, 'high': detect * high, 'low': detect * (1 - high)}[mark]


def conditional_marks(model, world, z):
    """Joint ordered slot law given availability and current driver."""
    require(world in WORLDS, 'unregistered countermodel')
    no_driver = world in ('independent', 'interaction')
    d = [model['detection'][t] for t in model['types']] + [model['clutter_detection']]
    h = [model['score_high'][t] for t in model['types']] + [model['clutter_high']]
    out = {}
    for marks in DETAILS[1:]:
        mass = Q(1)
        for i, mark in enumerate(marks):
            # In the independent worlds each slot draws its own fair regime.
            # Average the *joint* slot probability, never the separated rates.
            regimes = (0, 1) if no_driver else (z,)
            slot = Q(0)
            for s in regimes:
                detect, high = Q(d[i][s]), Q(h[i][s])
                if i == 1 and world in ('interaction', 'hybrid'):
                    detect += Q(1 if marks[0] != 'absent' else -1, 16)
                if world == 'sensor':
                    # Independent fair physical bits, one per slot per epoch.
                    # Shared hidden state now belongs to the instrument.
                    slot += sum(slot_prob(mark, detect + Q(b, 16), high)
                                for b in (-1, 1)) / 2
                else:
                    slot += slot_prob(mark, detect, high)
            mass *= slot / len(regimes)
        out[marks] = mass
    check_law(out, DETAILS[1:])
    return out


def detailed_chain(model, world):
    """Post-emission Markov chain on (driver, ordered three-slot mark or unavailable)."""
    marks = [conditional_marks(model, world, z) for z in (0, 1)]

    def row(previous):
        masses = {}
        for z, detail in STATES:
            p = Q(model['initial_z'][z]) if previous is None else Q(model['k_z'][previous[0]][z])
            av = Q(model['initial_available'][z] if previous is None
                   else model['available_given_prev'][int(previous[1] is not None)][z])
            if world in ('independent', 'interaction'):
                p = av = Q(1, 2)
            elif world == 'common_nuisance' and previous is not None:
                p = Q(223 if previous[0] == z else 33, 256)
            masses[z, detail] = p * (1 - av if detail is None else av * marks[z][detail])
        check_law(masses, STATES)
        return masses

    # Only the preceding driver and availability affect the next row.
    rows = {(z, av): row((z, () if av else None)) for z, av in product((0, 1), repeat=2)}
    return row(None), {(z, d): rows[z, d is not None] for z, d in STATES}


def reduce_chain(initial, kernel, mode):
    """Check all fibers, then push forward the actual initial and transition laws."""
    symbols = alphabet(mode)
    mapping = {(z, d): (z, observation(d, mode)) for z, d in STATES}
    emissions = {s: {y: Q(int(mapping[s][1] == y)) for y in symbols} for s in STATES}
    checked = check_quotient(STATES, kernel, emissions, mapping)
    require(checked['joint_observation_transition_preservation'], 'intertwining failure')
    targets = tuple(dict.fromkeys(mapping.values()))

    def push(p):
        result = defaultdict(Q)
        for s, prob in p.items():
            result[mapping[s]] += prob
        check_law(result, targets)
        return dict(result)

    reduced = {}
    for s, t in mapping.items():
        row = push(kernel[s])
        require(reduced.setdefault(t, row) == row, 'transition failed on quotient')
    return push(initial), reduced


def history_distribution(initial, kernel, mode):
    """Keep (word, final driver) so both likelihood and final posterior can be checked."""
    symbols = alphabet(mode)
    states = tuple(product((0, 1), symbols))
    check_law(initial, states)
    require(set(kernel) == set(states), 'transition rows')
    for row in kernel.values():
        check_law(row, states)
    joint = {((y,), z): p for (z, y), p in initial.items()}
    for _ in range(2):
        new = defaultdict(Q)
        for (prefix, z), p in joint.items():
            for (nz, symbol), prob in kernel[z, prefix[-1]].items():
                new[prefix + (symbol,), nz] += p * prob
        joint = dict(new)
    words = tuple(product(symbols, repeat=3))
    law = {w: joint[w, 0] + joint[w, 1] for w in words}
    check_law(law, words)
    return law, joint


def native_check(model, law, joint, mode):
    for word, mass in law.items():
        paths = native.native_path_masses(model, word, mode)
        require(mass == sum(paths.values()) > 0, 'native likelihood disagrees')
        for z in (0, 1):
            require(joint[word, z] == sum(p for path, p in paths.items() if path[-1] == z),
                    'native terminal posterior disagrees')
    return len(law)


def rejection_controls(kernel, mode):
    """Separate evidence that dropping marks, ignoring z or changing the world breaks a premise."""
    em = {s: {y: Q(int(observation(s[1], mode) == y)) for y in alphabet(mode)} for s in STATES}
    maps = {'forget_marks': {(z, d): (z, d is not None) for z, d in STATES},
            'forget_driver': {s: observation(s[1], mode) for s in STATES}}
    bad = {}
    for name, mapping in maps.items():
        result = check_quotient(STATES, kernel, em, mapping)['baseline']
        bad[name] = sorted({w['type'] for w in result['witnesses']})
    # A new primitive lets the first slot's *origin* determine the next driver.
    # This cannot be represented by retaining only high/low totals.
    identity = {s: (s[0], observation(s[1], mode)) for s in STATES}
    changed = {s: kernel[1 - s[0], s[1]] if s[1] and s[1][0] == 'high'
               else kernel[s] for s in STATES}
    check = check_quotient(STATES, kernel, em, identity, interventions={'origin_flip': changed})
    require(check['baseline']['passes'], 'baseline changed')
    bad['origin_flip'] = sorted({w['type'] for w in check['interventions']['origin_flip']['witnesses']})
    require(bad == {'forget_marks': ['observation'], 'forget_driver': ['transition'],
                    'origin_flip': ['transition']}, 'adverse control did not fail as expected')
    return bad


def compare_laws(left, right, mode):
    """Exact total variation on the full observation support, including zero atoms."""
    space = tuple(product(alphabet(mode), repeat=3))
    check_law(left, space)
    check_law(right, space)
    tv = sum((abs(left[w] - right[w]) for w in space), Q()) / 2
    overlap = sum(min(left[w], right[w]) for w in space)
    require(tv + overlap == 1, 'overlap identity')
    # Fractional knapsack gives the sharp randomized size-constrained test.
    # Take atoms impossible under the right-hand null for free, then spend
    # null mass in decreasing likelihood-ratio order. This calculation is
    # over synthetic laws only and exports no sample-wise decision rule.
    ordered = sorted((w for w in space if right[w] > 0),
                     key=lambda w: left[w] / right[w], reverse=True)
    power = sum((left[w] for w in space if not right[w]), Q())
    remaining = FALSE_ALARM_CAP
    for w in ordered:
        spent = min(remaining, right[w])
        power += spent * left[w] / right[w]
        remaining -= spent
        if not remaining:
            break
    ceiling = min(Q(1), FALSE_ALARM_CAP + tv)
    require(remaining == 0 and FALSE_ALARM_CAP <= power <= ceiling, 'power outside TV bound')
    return {'tv': tv, 'overlap': overlap, 'equal_prior_binary_error': overlap / 2,
            'sensitivity_ceiling_at_5pct_fpr': ceiling, 'optimal_randomized_power': power}


def classes(bank, mode):
    require(set(bank) == set(WORLDS), 'missing or unknown rival')
    groups = {}
    words = tuple(product(alphabet(mode), repeat=3))
    for world in WORLDS:
        law = bank[world]
        check_law(law, words)
        groups.setdefault(tuple(law[w] for w in words), []).append(world)
    return tuple(tuple(members) for members in groups.values())


def _infer(bank, groups, word):
    masses = {world: bank[world][word] * PRIOR[world] for world in WORLDS}
    total = sum(masses.values())
    require(total > 0, 'zero-mixture event')
    posterior = {name: p / total for name, p in masses.items()}
    by_class = {'+'.join(g): sum(posterior[m] for m in g) for g in groups}
    require(sum(by_class.values()) == 1, 'posterior normalization')
    require(posterior['field'] == 3 * posterior['sensor'], 'alias odds were changed')
    winners = [name for name, p in by_class.items() if p >= CLASS_THRESHOLD]
    # Even highly uneven prior odds cannot turn an alias into a unique mechanism.
    ambiguous = any(len({THETA[m] for m in g}) > 1 and by_class['+'.join(g)] > 0 for g in groups)
    return {'model_mass': posterior, 'class_mass': by_class,
            'class_decision': winners[0] if winners else 'ABSTAIN_THRESHOLD',
            'field_probability_conditional_on_prior': posterior['field'] + posterior['hybrid'],
            'field_identification': 'ABSTAIN_ALIAS' if ambiguous else 'NO_PHYSICAL_CLAIM'}


def infer(bank, word, mode):
    """Return a model posterior and a separate, claim-specific structural decision."""
    require(type(word) is tuple and len(word) == 3, 'horizon')
    for y in word:
        if y is None:
            continue
        if mode == 'high_only':
            require(type(y) is int and 0 <= y <= 3, 'censored count')
        else:
            require(type(y) is tuple and len(y) == 2 and
                    all(type(i) is int and 0 <= i <= 3 for i in y) and sum(y) <= 3, 'marks')
    return _infer(bank, classes(bank, mode), word)


def score_interval(q):
    """Readable decimal-grid enclosure, by exact integer division."""
    scale = 10 ** 12
    a = q.numerator * scale
    return {'lower_ticks': a // q.denominator, 'upper_ticks': -(-a // q.denominator), 'scale': scale}


def brier(bank, mode):
    """Terminal positive-high event conditional on exactly two observations."""
    symbols = alphabet(mode)
    scores = {'mixture': Q(0), 'independent': Q(0)}
    regret = Q()
    for prefix in product(symbols, repeat=2):
        post = {}
        for m in WORLDS:
            weights = [bank[m][prefix + (y,)] for y in symbols]
            post[m] = sum(weights), sum(p for p, y in zip(weights, symbols)
                                         if y is not None and (y[0] if mode == 'all_scores' else y) > 0)
        norm, success = (sum(PRIOR[m] * post[m][i] for m in WORLDS) for i in (0, 1))
        require(norm > 0 and post['independent'][0] > 0, 'zero prefix')
        forecast = {'mixture': success / norm,
                    'independent': post['independent'][1] / post['independent'][0]}
        for k, p in forecast.items():
            scores[k] += success * (1 - p) ** 2 + (norm - success) * p ** 2
        regret += norm * (forecast['mixture'] - forecast['independent']) ** 2
    require(scores['independent'] - scores['mixture'] == regret > 0, 'proper-score identity')
    return {k: score_interval(v) for k, v in {**scores, 'gain': regret}.items()}


def forecast_controls(bank, mode):
    """Exact fixed predictors under the assigned mixture and a shift in the generating law.

    The first two symbols are the only predictors. Marginalizing the entire third
    symbol here prevents future availability itself from leaking into the forecast.
    """
    prior_law = {word: sum(PRIOR[k]*v[word] for k,v in bank.items()) for word in bank['field']}
    def positive(y):
        return y is not None and (y if mode == 'high_only' else y[0]) > 0
    def high(prefix):
        return tuple(v if mode == 'high_only' or v is None else v[0] for v in prefix)
    features = {
        'independent': lambda p: (),
        'matched_rate': lambda p: (),
        'availability': lambda p: tuple(v is not None for v in p),
        'high_only': high,
        'complete': lambda p: p,
    }
    laws = {**bank,'mixture':prior_law}
    losses = {k:{} for k in laws}
    sizes = {}
    for key,transform in features.items():
        law = bank['independent'] if key=='independent' else prior_law
        total,hit = defaultdict(Q),defaultdict(Q)
        for word,mass in law.items():
            group = transform(word[:2])
            total[group] += mass
            hit[group] += mass*positive(word[2])
        pred = {g:hit[g]/w for g,w in total.items()}
        sizes[key] = len(pred)
        for name,truth in laws.items():
            losses[name][key] = sum(mass*(positive(word[2])-pred[transform(word[:2])])**2
                                    for word,mass in truth.items())
    risk = losses['mixture']
    gain = risk['independent'] - risk['complete']
    baseline = brier(bank, mode)
    require(gain > 0 and baseline['gain'] == score_interval(gain)
            and baseline['mixture'] == score_interval(risk['complete']), 'forecast reference')
    require(all(b <= a for a,b in zip(list(risk.values()),list(risk.values())[1:])),
            'nested predictor risk')
    # Evaluate fixed forecasts as the mixture moves toward the independent law.
    shifted = {}
    for w in (Q(0), Q(1,4), Q(1,2), Q(3,4), Q(1)):
        shifted[str(w)] = {k:(1-w)*risk[k]+w*losses['independent'][k] for k in features}
    return dict(prefix_counts=sizes,expected_loss=losses,
                gain_share={k:(risk['independent']-v)/gain for k,v in risk.items()},
                additional_gain_from_marks=risk['availability']-risk['complete'],
                shift_to_independent=shifted, fitted_on_real_data=False)


def hypothetical_channel_control(bank, mode):
    """Synthetic identifiability control for a separate binary observation.

    Conditional independence and the two response rates are stipulated inputs.
    The main six-model posterior, decisions and priors remain unchanged.
    """
    require(bank['field']==bank['sensor'], 'the two unmodified laws must agree')
    result=[]
    for gap in (Q(0), Q(1,8), Q(1,4), Q(1,2)):
        left,right=(1+gap)/2,(1-gap)/2
        # The common history factors out of this binary likelihood ratio.
        # At size 1/20 the best randomized test uses only positive outcomes.
        require(FALSE_ALARM_CAP <= right, 'channel control size')
        result.append(dict(field_response=left,sensor_response=right,tv=gap,
                           power_at_fixed_size=FALSE_ALARM_CAP*left/right))
    return dict(assumed_conditional_independence=True, false_alarm_cap=FALSE_ALARM_CAP,
                scenarios=result, changes_field_decisions=False,
                calibrated_from_data=False, physical_identification=False)


def analyse(bank, mode):
    groups = classes(bank, mode)
    require(groups == (('field', 'sensor'),) + tuple((k,) for k in WORLDS[2:]), 'unexpected aliases')
    measures = {f'{a}/{b}': compare_laws(bank[a], bank[b], mode) for a, b in combinations(WORLDS, 2)}
    require(0 < measures['field/common_nuisance']['tv'] < Q(1, 100), 'near alias drift')
    counts = defaultdict(int)
    decisions = {m: defaultdict(Q) for m in WORLDS}
    for word in bank['field']:
        result = _infer(bank, groups, word)
        require(result['field_identification'] == 'ABSTAIN_ALIAS', 'mechanism overclaim')
        decision = result['class_decision']
        counts[decision] += 1
        for m in WORLDS:
            decisions[m][decision] += bank[m][word]
    for row in decisions.values():
        require(sum(row.values()) == 1, 'class decisions not exhaustive')
    return {'support_size': len(bank['field']), 'class_partition': groups, 'pairwise': measures,
            'field_identification': 'ABSTAIN_ALIAS_ON_EVERY_WORD',
            'class_decision_word_counts': dict(counts),
            'class_decision_probability_by_world': {m: dict(row) for m, row in decisions.items()},
            'terminal_predictive_brier': brier(bank, mode),
            'forecast_controls': forecast_controls(bank, mode),
            'hypothetical_channel': hypothetical_channel_control(bank, mode),
            'example_all_unavailable': _infer(bank, groups, (None, None, None))}


def run_finite():
    model = fixture()
    check_law(PRIOR, WORLDS)
    banks = {mode: {} for mode in MODES}
    result = {}
    for world in WORLDS:
        initial, kernel = detailed_chain(model, world)
        for mode in MODES:
            pi, k = reduce_chain(initial, kernel, mode)
            law, joint = history_distribution(pi, k, mode)
            banks[mode][world] = law
            if world == 'field':
                result[mode] = {'full_states': len(STATES), 'reduced_states': len(k),
                                'native_histories_checked': native_check(model, law, joint, mode),
                                'rejection_witnesses': rejection_controls(kernel, mode)}
        projected = defaultdict(Q)
        for word, p in banks['all_scores'][world].items():
            projected[tuple(None if t is None else t[0] for t in word)] += p
        require(projected == banks['high_only'][world], 'censoring pushforward failed')
    for mode in MODES:
        result[mode].update(analyse(banks[mode], mode))
    require(result['high_only']['forecast_controls']['expected_loss']['mixture']['complete']
            == result['all_scores']['forecast_controls']['expected_loss']['mixture']['high_only'],
            'high-mark coarsening changed its predictive law')
    for k, full in result['all_scores']['pairwise'].items():
        for metric in ('tv', 'optimal_randomized_power'):
            require(result['high_only']['pairwise'][k][metric] <= full[metric],
                    'discrimination increased under censoring')
    return result
