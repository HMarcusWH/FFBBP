"""S7 immutable E7-S5 source law identity and source-specific alias claim.

The S5 mechanism is a finite binary64 model with irrational sigmoid terms.
The original S5 exact *finite-state summation* does not mean arithmetic is
rational/exact. Here the alias identity follows symbolically from the same
code branches, conditioned on the specific pinned source bytes/parameters.
It is NOT a general equivalence decision for arbitrary nonalias S5 models.
"""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from .common import Refusal
from .e7_mechanism_reference import default_bank, hidden_states, initial_distribution, transition_matrix
from .e7_s2_probe import emission
from .e7_s5_reference_integrity import S5_MEASURE, GRID, gain_integrity_transition

PARENT_S6_V2_SHA256='63f8457055a119e896399b3df80b2d1a4c1b86ad001dbc52bf0fdf56485d2abf'
PARENT_S5_SHA256='0d103e169851ce17fb3953455b865579bf65afe8e23769fa3e46011642569cee'
FROZEN_SOURCES = {
    'e7_mechanism_reference.py':'94419abc02680612d1e550b3b351c1da8f46a49f3c9a01ff246d6faddcdc27e2',
    'e7_s2_probe.py':'74ac2061e83764e31b956fcc8c5ca86242beb013b482d63f6745296feffc4fb7',
    'e7_s4_drifting_calibration.py':'afb89bb777e66bbefdcabcf6a61e9ba4d817ef3af77a57e6e7afcde02c9a693c',
    'e7_s5_reference_integrity.py':'d8f832418cff614f0eaac851934e5a3e8db060666f53f525086a144f7d5107f4',
    'e7_s6_selective_risk.py':'553a72850afa2025c9c12c1332fc271da5967230da89230ac337957855cb8548',
}
SOURCE_BRANCH_IDENTITY = 'S5_ALIAS_EQUALS_CODE_BRANCH_NOT_PHYSICAL_CAUSAL_EQUIVALENCE'

@dataclass(frozen=True)
class ObservationLawContract:
    parent_zip_sha256: str
    parent_s5_sha256: str
    observation_measure: str
    nominal_marks_per_epoch: int
    reference_witness_coupling: str
    mechanism_alias_labels: tuple[str,...]
    tested_horizons: tuple[int,...]
    all_horizon_alias_scope: str
    general_nonalias_exact_arithmetic: bool
    privacy_or_real_sensor_qualified: bool
    claim: str


def frozen_contract():
    return ObservationLawContract(
        parent_zip_sha256=PARENT_S6_V2_SHA256,
        parent_s5_sha256=PARENT_S5_SHA256,
        observation_measure=S5_MEASURE,
        nominal_marks_per_epoch=13,
        reference_witness_coupling='ONE_ACTUAL_STIMULUS_SUM_PER_PAIR',
        mechanism_alias_labels=('equiv_field','equiv_sensor'),
        tested_horizons=(1,2,4,8,16),
        all_horizon_alias_scope=SOURCE_BRANCH_IDENTITY,
        general_nonalias_exact_arithmetic=False,
        privacy_or_real_sensor_qualified=False,
        claim='SOFT_ONLY')


def check_source_identity(source_dir=None):
    source_dir=Path(source_dir) if source_dir else Path(__file__).resolve().parent
    mismatches=[]
    for name,expected in FROZEN_SOURCES.items():
        path=source_dir/name
        if not path.is_file() or sha256(path.read_bytes()).hexdigest()!=expected:
            mismatches.append(name)
    if mismatches:
        raise Refusal('S7 frozen S5/S6 source identity changed: '+','.join(mismatches))
    return {'status':'PINNED_SOURCE_IDENTITY_PASS','n_files':len(FROZEN_SOURCES),
            'parent_S6_SHA256':PARENT_S6_V2_SHA256,'parent_S5_SHA256':PARENT_S5_SHA256,
            'authenticity_externally_certified':False}


def check_source_specific_alias_identity():
    """Check code-level equal branches; mathematical argument in S7 docs.

    Only source-pinned default-bank aliases with equal nuisance/gain parameters.
    On S5, gain/integrity process and reference/witness term have no mechanism
    argument; reference and witness share one marginalized actual stimulus.
    """
    source=check_source_identity()
    bank=default_bank();a,b=bank[5],bank[6]
    param_a={k:v for k,v in a.to_dict().items() if k not in ('mechanism','model_id')}
    param_b={k:v for k,v in b.to_dict().items() if k not in ('mechanism','model_id')}
    if a.mechanism!='equiv_field' or b.mechanism!='equiv_sensor' or param_a!=param_b:
        raise Refusal('S5 frozen alias parameters differ')
    states_a=hidden_states(a);states_b=hidden_states(b)
    if states_a!=states_b or any(s[:2]!=(None,None) for s in states_a):
        raise Refusal('alias hidden-state construction changed')
    if initial_distribution(a)!=initial_distribution(b) or transition_matrix(a)!=transition_matrix(b):
        raise Refusal('alias transition law changed')
    # Numeric diagnostics only; symbolic equality comes from code-branch roles.
    for state in states_a:
        for row in [((0,0),(1,0),1),((None,1),(None,0),None),((1,1),(1,1),0)]:
            for pg,eg,_ in (GRID[0], GRID[-1]):
                if emission(a,state,row,pg,eg)!=emission(b,state,row,pg,eg):
                    raise Refusal('source alias emission diagnostic diverged')
    if gain_integrity_transition().shape!=(18,18):
        raise Refusal('S5 gain-integrity state unexpected')
    return {'status':'SOURCE_CONDITIONAL_ALL_HORIZON_ALIAS_IDENTITY',
            'condition':'PINNED_SOURCE_BRANCHES_AND_DEFAULT_PARAMETERS_ONLY',
            'proof':'SAME_PI_T_AND_EMISSION_FOR_EVERY_VALID_S5_MARK; BY_MATRIX_PRODUCT_INDUCTION',
            'original_observation_measure':S5_MEASURE,
            'source_file_identity':source,
            'actual_physical_causal_identification':False,
            'general_S5_nonalias_exact_equivalence':False,
            'source_branch_identity_is_not_rational_automaton_proof':True,
            'claim':'SOFT_ONLY'}
