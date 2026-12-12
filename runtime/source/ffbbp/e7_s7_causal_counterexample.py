"""Two *physically distinct* normalized worlds with identical Y observations.

A: common Markov field sets both physical states; honest noisy Y reads states.
B: independent physical states each epoch; Y senses each actual state weakly,
   but a Markov common *sensor-side nuisance* supplies their shared variation.
Both produce exactly the same complete Y process after physical-state
marginalization, though the physical histories differ. Independent physical
truth probes Z break the equivalence. Entirely synthetic illustrative laws.
"""
from __future__ import annotations
from fractions import Fraction as F
from itertools import product
from .e7_s7_automaton import binary_symbols, from_conditional_emission

HALF = F(1,2)
LOW = F(1,4)
HIGH = F(3,4)
DELTA = F(1,8)
P_STAY = F(4,5)
STATES=('latent_0','latent_1')
PRIOR=(HALF,HALF)
TRANSITION=((P_STAY, 1-P_STAY),(1-P_STAY,P_STAY))
MEASURE_Y='E7_S7_TOY_TWO_BINARY_Y_FIXED_MASK_CONDITIONAL_COUNTING_V1'
MEASURE_YZ='E7_S7_TOY_TWO_BINARY_Y_PLUS_TWO_INDEPENDENT_Z_FIXED_MASK_CONDITIONAL_COUNTING_V1'


def _bern(mark, probability_of_one):
    if mark is None:
        return F(1)
    if type(mark) is not int or mark not in (0,1):
        raise ValueError('binary mark or explicit unavailable null required')
    return probability_of_one if mark else 1-probability_of_one


def _field_world_emission(hidden: str, observed, *, include_probe: bool):
    """A's common field physically forces X1=X2=u; sensors read Xi."""
    u=int(hidden[-1]); y1,y2=observed[:2]
    physical=(u,u)
    p=_bern(y1, LOW if physical[0]==0 else HIGH)*_bern(y2,LOW if physical[1]==0 else HIGH)
    if include_probe:
        z1,z2=observed[2:]
        p*=_bern(z1,LOW if physical[0]==0 else HIGH)*_bern(z2,LOW if physical[1]==0 else HIGH)
    return p


def _sensor_nuisance_world_emission(hidden: str, observed, *, include_probe: bool):
    """B has independent X_i~Bernoulli(1/2) even conditional on nuisance u.

    Y_i measures X_i nontrivially (delta>0), yet after marginalizing the
    independent X_i, P(Y_i=1|u)=base(u). The shared output process is
    therefore exactly the same as A. Z_i is *independently generated* from
    the actual X_i, not a function of Y or the corrupted measurement path.
    """
    u=int(hidden[-1]); base=LOW if u==0 else HIGH
    mass=F(0)
    for x1,x2 in product((0,1),repeat=2):
        x=(x1,x2); p=F(1,4)
        for j,y in enumerate(observed[:2]):
            p*=_bern(y,base + (DELTA if x[j] else -DELTA))
        if include_probe:
            for j,z in enumerate(observed[2:]):
                p*=_bern(z,HIGH if x[j] else LOW)
        mass+=p
    return mass


def construct_worlds(include_independent_probes=False):
    width=4 if include_independent_probes else 2
    symbols=binary_symbols(width)
    measure=MEASURE_YZ if include_independent_probes else MEASURE_Y
    a=from_conditional_emission('A_COMMON_FIELD_PHYSICAL_X1_EQ_X2',measure,STATES,
        PRIOR,TRANSITION,symbols,lambda s,y:_field_world_emission(s,y,include_probe=include_independent_probes))
    b=from_conditional_emission('B_IID_PHYSICAL_X_COMMON_SENSOR_NUISANCE',measure,STATES,
        PRIOR,TRANSITION,symbols,lambda s,y:_sensor_nuisance_world_emission(s,y,include_probe=include_independent_probes))
    return a,b


def physical_history_facts():
    return {
        'world_A_physical_X1_equals_X2': '1',
        'world_B_physical_X1_equals_X2': '1/2',
        'world_A_temporal_X1_persistence': '4/5',
        'world_B_temporal_X1_persistence': '1/2',
        'world_B_sensor_Y_depends_on_actual_X':'YES_DELTA_1_OVER_8',
        'same_marginal_observable_Y_process_for_all_horizons':True,
        'additional_probe_Z_independent_from_original_sensor_noise_given_actual_X':True,
        'these_are_synthetic_laws_not_measured_sensors':True,
    }
