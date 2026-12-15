"""Scoped P2-R4 exact-rational finite multi-target H reference gateway.

The parent P2-R3 continuous-Gaussian Bernoulli H law is preserved unchanged.
P2-R4 is a SEPARATE, finite discrete-mark law: <=2 potential Bernoulli labels,
<=3 epochs, <=3 sensors, <=3 marks/opportunity. Its independent reference
routes share a *declared law*, not computational steps. No real-source, PMBM
closure, product admission, or hard identity assertions can be made here.

Do not merge P2-R3 numeric likelihoods into P2-R4 or treat an additional
reference calculation as a statistically independent observation factor.
"""
from __future__ import annotations
from fractions import Fraction
from typing import Any

from ffbbp.p2_r3_h_two_epoch_reference import (
    PROFILE as P2_R3_PROFILE,
    two_epoch_reference,
)
from ffbbp_r4.model import ModelError, World, validate_opportunities
from ffbbp_r4.reference_a import solve_a, origin_marginals_a
from ffbbp_r4.reference_b import solve_b, origin_marginals_b
from ffbbp_r4.origin_joint_a import epoch_joint_posterior_a, history_joint_posterior_a
from ffbbp_r4.origin_joint_b import epoch_joint_posterior_b, history_joint_posterior_b

PROFILE = "P2R4_H_FINITE_MULTITARGET_JOINT_ORIGIN_EXACT_V1"
SOURCE_ROLE = "IN_MEMORY_SYNTHETIC_TEST"
CLAIM_CEILING = "PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE"
R2_SEALED_PARENT_SHA256 = "ddf58572dc3c2a5ac100418f9083b8969a132a772a77123e567b0420ed303118"
R3_H_SOURCE_PARENT_SHA256 = "6fc76045eb7d91be2c3a0842d2e6961bc8852e31f7044c18d694915c4f315362"


class ScopeRefusal(ValueError):
    """Rejected model mixing, source role or uncertified output request."""


def registered_reference_profiles() -> dict[str, dict[str, Any]]:
    """Register two explicitly NON-COMMUTABLE mathematical reference laws."""
    return {
        P2_R3_PROFILE: {
            "kind": "CONTINUOUS_GAUSSIAN_SINGLE_BERNOULLI_TWO_EPOCH_H",
            "model_code": "ffbbp.p2_r3_h_two_epoch_reference",
            "admitted_source_role": "SYNTHETIC",
            "posterior_target": "JOINT_EXISTENCE_ORIGIN_CONTINUOUS_GAUSSIAN",
            "shared_bias_across_epochs": True,
            "may_mix_likelihoods_with_other_profile": False,
            "real_source_admitted": False,
        },
        PROFILE: {
            "kind": "FINITE_DISCRETE_MARK_MULTI_BERNOULLI_H",
            "model_code": "ffbbp_r4.reference_a+reference_b",
            "admitted_source_role": SOURCE_ROLE,
            "posterior_target": "EXACT_RATIONAL_JOINT_PHYSICAL_PATH_NUISANCE_ORIGINS",
            "shared_nuisance_within_epoch": True,
            "shared_nuisance_across_epochs": False,
            "target_count_cap": 2,
            "physical_epoch_cap": 3,
            "sensor_count_cap": 3,
            "observed_mark_cap_per_sensor": 3,
            "may_mix_likelihoods_with_other_profile": False,
            "real_source_admitted": False,
        },
    }


def solve_reference(
    *, profile_id: str, source_role: str, case: dict | None = None,
    world: World | None = None, epochs: tuple | None = None,
    include_full_joint_history: bool = False, max_full_atoms: int = 20_000,
) -> dict[str, Any]:
    """Dispatch one reference law; compare A/B on the finite-law branch.

    Returns Python exact Fraction-keyed research objects, not a public JSON API.
    Input `world` is in-memory synthetic data only. It is NOT an evidence-backed
    SourceDescriptor nor a trusted real-sensor adapter. The two reference methods
    must agree on the *entire* represented posterior, not only an attractive
    scalar score. Full-origin history exceeds budget => typed refusal, no partial
    renormalization. P2-R3 remains accessible without cross-law coercion.
    """
    if type(profile_id) is not str:
        raise ScopeRefusal("PROFILE_MUST_BE_EXACT_STRING")
    if type(source_role) is not str:
        raise ScopeRefusal("SOURCE_ROLE_MUST_BE_EXACT_STRING")
    if profile_id == P2_R3_PROFILE:
        if (source_role != "SYNTHETIC" or type(case) is not dict or
            world is not None or epochs is not None or include_full_joint_history):
            raise ScopeRefusal("P2_R3_GAUSSIAN_LAW_REQUIRES_EXCLUSIVE_SYNTHETIC_CASE")
        if type(max_full_atoms) is not int or max_full_atoms != 20_000:
            raise ScopeRefusal("FINITE_HISTORY_CONTROL_NOT_VALID_FOR_P2_R3")
        return {
            "profile_id": P2_R3_PROFILE,
            "source_role": "SYNTHETIC",
            "reference": two_epoch_reference(case),
            "cross_law_inference": False,
            "claim_ceiling": CLAIM_CEILING,
        }
    if profile_id != PROFILE:
        raise ScopeRefusal("UNREGISTERED_OR_MIXED_MODEL_PROFILE")
    if (source_role != SOURCE_ROLE or case is not None or type(world) is not World
        or type(epochs) is not tuple):
        raise ScopeRefusal("P2_R4_FINITE_MODEL_ONLY_IN_MEMORY_SYNTHETIC_WORLD")
    if (type(include_full_joint_history) is not bool or type(max_full_atoms) is not int
        or not 1 <= max_full_atoms <= 20_000):
        raise ScopeRefusal("INVALID_FULL_JOINT_HISTORY_REQUEST_OR_BUDGET")
    world.validate()
    validate_opportunities(world, epochs)
    A = solve_a(world, epochs)
    B = solve_b(world, epochs)
    for key in ("paths", "smoothed", "evidence_poly", "void_rate"):
        if A[key] != B[key]:
            raise ScopeRefusal("P2_R4_INDEPENDENT_REFERENCE_DISAGREEMENT_" + key.upper())
    marg_a = origin_marginals_a(world, epochs, A)
    marg_b = origin_marginals_b(world, epochs, B)
    if marg_a != marg_b:
        raise ScopeRefusal("P2_R4_ORIGIN_MARGINAL_DISAGREEMENT")
    joint_a = epoch_joint_posterior_a(world, epochs)
    joint_b = epoch_joint_posterior_b(world, epochs)
    if joint_a != joint_b:
        raise ScopeRefusal("P2_R4_JOINT_ORIGIN_DISAGREEMENT")
    for epoch in joint_a:
        if sum(epoch.values(), Fraction(0)) != 1:
            raise ScopeRefusal("P2_R4_JOINT_EPOCH_MASS_NOT_ONE")
    if sum(A["paths"].values(), Fraction(0)) != 1:
        raise ScopeRefusal("P2_R4_PHYSICAL_PATH_MASS_NOT_ONE")
    full = None
    if include_full_joint_history:
        # Both methods enforce their own support budget BEFORE materialization.
        full_a = history_joint_posterior_a(world, epochs, max_entries=max_full_atoms)
        full_b = history_joint_posterior_b(world, epochs, max_entries=max_full_atoms)
        if full_a != full_b or sum(full_a.values(), Fraction(0)) != 1:
            raise ScopeRefusal("P2_R4_FULL_JOINT_HISTORY_PARITY_OR_MASS_FAILURE")
        full = full_a
    return {
        "profile_id": PROFILE,
        "source_role": SOURCE_ROLE,
        "method_a": "FORWARD_BACKWARD_JANOSSY_RECORD_INDEX",
        "method_b": "COMPLETE_HISTORY_MULTISETS_COUNT_CONVOLUTION",
        "calculation_route_independent": True,
        "independent_physical_data_or_law": False,
        "physical_path_posterior": A["paths"],
        "smoothed_state_posteriors": A["smoothed"],
        "origin_record_marginals": tuple(marg_a),
        "joint_epoch_posteriors": joint_a,
        "joint_full_history": full,
        "evidence_polynomial": A["evidence_poly"],
        "clutter_void_rate": A["void_rate"],
        "no_double_counted_reference_likelihoods": True,
        "no_cross_law_inference": True,
        "source_bytes_or_real_world_rights_verified": False,
        "real_source_admitted": False,
        "hard_identity_authorized": False,
        "full_pmbm_closure_claimed": False,
        "claim_ceiling": CLAIM_CEILING,
    }
