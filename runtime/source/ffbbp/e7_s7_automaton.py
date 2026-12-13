"""E7-S7: exact rational finite-observation HMM checks.

Scope is *explicit rational* finite models, not the S5 sigmoid/gain HMM.
All availability masks are external conditional measurement interfaces: None is
not a third random outcome. A fixed mask's binary strings sum to probability 1.
A joint alphabet over masks can test equality under arbitrary fixed mask
schedules, but it is not one normalized stochastic output alphabet.
"""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
from typing import Callable

class ScopeRefusal(ValueError):
    """An exact claim was requested beyond the implemented mathematical scope."""


def _r(x):
    if type(x) is int:
        return F(x)
    if isinstance(x, F):
        if max(x.numerator.bit_length(), x.denominator.bit_length()) > 2048:
            raise ScopeRefusal('oversized rational coefficient')
        return x
    raise ScopeRefusal('exact rational models reject floats and booleans')


def rational_string(x):
    x = _r(x)
    return str(x.numerator) if x.denominator == 1 else f'{x.numerator}/{x.denominator}'


def binary_symbols(width, masks=None):
    """Generate ALL binary events per supplied externally fixed availability mask."""
    if type(width) is not int or not 1 <= width <= 4:
        raise ScopeRefusal('rational reference supports 1..4 opportunities only')
    if masks is None:
        masks = tuple(product((False, True), repeat=width))
    out = []
    for mask in masks:
        if len(mask) != width or any(type(x) is not bool for x in mask):
            raise ScopeRefusal('invalid availability mask')
        for v in product(*[((0, 1) if active else (None,)) for active in mask]):
            if v not in out:
                out.append(v)
    return tuple(out)


@dataclass(frozen=True)
class RationalObservationHMM:
    name: str
    measure: str
    state_names: tuple[str, ...]
    initial: tuple[F, ...]
    transition: tuple[tuple[F, ...], ...]
    symbols: tuple[tuple[int | None, ...], ...]
    emissions: tuple[tuple[F, ...], ...]  # per-state row indexed by symbols

    def __post_init__(self):
        n = len(self.state_names)
        if not 1 <= n <= 12 or len(set(self.state_names)) != n or not self.measure:
            raise ScopeRefusal('missing or oversized HMM state/measure identity')
        if len(self.initial) != n or len(self.transition) != n or len(self.emissions) != n:
            raise ScopeRefusal('HMM shape mismatch')
        if not self.symbols or len(self.symbols) > 81 or len(set(self.symbols)) != len(self.symbols):
            raise ScopeRefusal('alphabet invalid/oversized')
        width = len(self.symbols[0])
        if not 1 <= width <= 4 or any(len(s) != width or any(v is not None and (type(v) is not int or v not in (0,1)) for v in s) for s in self.symbols):
            raise ScopeRefusal('only explicit binary or unavailable observations')
        masks = {}
        for j, symbol in enumerate(self.symbols):
            mask = tuple(v is not None for v in symbol)
            masks.setdefault(mask, []).append(j)
        for mask, indices in masks.items():
            expected = set(binary_symbols(width, (mask,)))
            if {self.symbols[j] for j in indices} != expected:
                raise ScopeRefusal('incomplete binary counting-measure alphabet for availability')
        prior = tuple(_r(x) for x in self.initial)
        if min(prior) < 0 or sum(prior) != 1:
            raise ScopeRefusal('prior must be nonnegative and normalized')
        for row in self.transition:
            if len(row) != n or any(_r(x) < 0 for x in row) or sum(map(_r,row)) != 1:
                raise ScopeRefusal('transition row not normalized')
        for row in self.emissions:
            if len(row) != len(self.symbols) or any(not 0 <= _r(x) <= 1 for x in row):
                raise ScopeRefusal('emission shape/nonprobability')
            for indices in masks.values():
                if sum(_r(row[j]) for j in indices) != 1:
                    raise ScopeRefusal('emissions must normalize SEPARATELY for each availability mask')


def from_conditional_emission(name: str, measure: str, states: tuple[str, ...],
                              initial, transition, symbols, emitter: Callable):
    """Construct independent rational emission table; all floats fail validation."""
    em = tuple(tuple(_r(emitter(s, sym)) for sym in symbols) for s in states)
    return RationalObservationHMM(name, measure, tuple(states), tuple(map(_r, initial)),
        tuple(tuple(map(_r, row)) for row in transition), tuple(symbols), em)


def probability_forward(model: RationalObservationHMM, observations):
    """Exact non-normalized matrix product; consumes one physical epoch per symbol."""
    state = list(model.initial)
    lookup = {y: j for j, y in enumerate(model.symbols)}
    for t, obs in enumerate(observations):
        obs = tuple(obs)
        if obs not in lookup:
            raise ScopeRefusal('observation mask/value outside declared alphabet')
        if t:
            state = [sum(state[i]*model.transition[i][j] for i in range(len(state))) for j in range(len(state))]
        j = lookup[obs]
        state = [state[i]*model.emissions[i][j] for i in range(len(state))]
    if not observations:
        raise ScopeRefusal('empty history outside current observation contract')
    return sum(state)


def _add_pivot(v, pivots):
    """Exact incremental row-echelon reduction; return True only if independent."""
    u = list(v)
    for k in sorted(pivots):
        if u[k]:
            factor = u[k]
            pivot = pivots[k]
            u = [x - factor*y for x,y in zip(u, pivot)]
    nz = next((i for i, x in enumerate(u) if x), None)
    if nz is None:
        return False
    lead = u[nz]
    pivots[nz] = tuple(x/lead for x in u)
    return True


def equivalence_exact(a: RationalObservationHMM, b: RationalObservationHMM,
                      *, max_symbol_products=20000):
    """Finite reachable-row-span equality for ALL words over the given symbols.

    Initial row [pi_A,-pi_B]; each symbol acts by block-diagonal D_y T.
    Since T * 1 = 1, row * 1 equals P_A(word)-P_B(word). Closure of the
    finite-dimensional reachable row space proves equality for arbitrary
    finite words *over this explicit alphabet*. All operations are Fraction.
    """
    if a.measure != b.measure or a.symbols != b.symbols:
        raise ScopeRefusal('base-measure/alphabet mismatch: no common equality claim')
    if type(max_symbol_products) is not int or max_symbol_products < 1:
        raise ScopeRefusal('finite positive exact-work cap required')
    na, nb = len(a.state_names), len(b.state_names)
    n = na+nb
    if n > 24:
        raise ScopeRefusal('state-combination exact-work cap exceeded')
    start = tuple(a.initial) + tuple(-p for p in b.initial)
    q = deque([(start, ())]); pivots = {}; work = 0
    while q:
        v, word = q.popleft()
        if not _add_pivot(v,pivots):
            continue
        diff = sum(v)
        if diff:
            pa=probability_forward(a,word) if word else F(1)
            pb=probability_forward(b,word) if word else F(1)
            return {'status':'PROVED_DISTINCT_BY_OBSERVABLE_WITNESS','precision':'EXACT_FRACTION',
                    'word':[list(x) for x in word], 'length':len(word),
                    'probability_a':rational_string(pa),'probability_b':rational_string(pb),
                    'signed_gap':rational_string(diff), 'rank_before_witness':len(pivots),
                    'checked_word_probability':rational_string(pa-pb)}
        if len(pivots) > n:
            raise AssertionError('reachability dimension exceeded finite state space')
        for j, symbol in enumerate(a.symbols):
            work+=1
            if work > max_symbol_products:
                return {'status':'RESOURCE_EXHAUSTED','precision':'EXACT_FRACTION',
                        'tested_products':work-1,'rank_so_far':len(pivots),
                        'all_horizon_equality_not_established':True}
            child_left=tuple(sum(v[i]*a.emissions[i][j]*a.transition[i][k] for i in range(na)) for k in range(na))
            child_right=tuple(sum(v[na+i]*b.emissions[i][j]*b.transition[i][k] for i in range(nb)) for k in range(nb))
            q.append((child_left+child_right, word+(symbol,)))
    return {'status':'EXACT_EQUALITY','precision':'EXACT_FRACTION',
            'all_finite_horizons':True, 'explicit_observation_alphabet_size':len(a.symbols),
            'reachable_span_rank':len(pivots),'tested_products':work,
            'claim_scope':'ONLY_THIS_EXPLICIT_RATIONAL_LAW_AND_DECLARED_AVAILABILITY_SYMBOLS'}


def exact_one_epoch_tv(a,b, mask):
    """EXACT total variation for a *single fixed mask* only."""
    if a.measure != b.measure or a.symbols != b.symbols:
        raise ScopeRefusal('TV requires matching counting measure')
    ys=binary_symbols(len(mask), (tuple(mask),))
    if not set(ys).issubset(a.symbols):
        raise ScopeRefusal('missing support for requested fixed mask')
    return sum(abs(probability_forward(a, (y,))-probability_forward(b,(y,))) for y in ys)/2


def shared_latent_coupling_tv_upper(a,b,masks):
    """Rigorous but potentially loose upper bound via common hidden path.

    Requires exactly shared initial+transition and aligned hidden-state labels;
    independent per-epoch emissions conditionally on that path. For each
    fixed time mask obtain delta=max_state TV(conditional emissions), then
    use 1-prod(1-delta). No claim if the required common path is absent.
    """
    if (a.measure != b.measure or a.symbols != b.symbols or a.state_names != b.state_names
        or a.initial != b.initial or a.transition != b.transition):
        return {'status':'BOUND_UNAVAILABLE','reason':'NO_DECLARED_SHARED_LATENT_PATH_COUPLING'}
    if not isinstance(masks,(list,tuple)) or not masks or len(masks)>32:
        raise ScopeRefusal('finite horizon/mask schedule required')
    upper_survival = F(1)
    per_epoch=[]
    for mask in masks:
        ys = binary_symbols(len(a.symbols[0]), (tuple(mask),))
        idx = [a.symbols.index(y) for y in ys]
        delta = max(sum(abs(a.emissions[i][j]-b.emissions[i][j]) for j in idx)/2
                    for i in range(len(a.state_names)))
        per_epoch.append(rational_string(delta))
        upper_survival *= 1-delta
    return {'status':'RIGOROUS_BOUND','precision':'EXACT_FRACTION','direction':'UPPER',
            'total_variation_upper':rational_string(1-upper_survival),
            'per_epoch_max_conditional_tv':per_epoch,
            'scope':'SAME_FROZEN_LATENT_PATH_COUPLING; CONDITIONAL_EPOCH_EMISSION_INDEPENDENCE'}
