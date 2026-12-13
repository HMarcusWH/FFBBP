"""FFBBP private local research runtime. No operational authorization."""
from importlib import import_module

__version__ = "2.0.0.post2.dev54+build20261213"

# Preserve the package API while allowing help and argument validation to run
# without loading NumPy, SciPy, the inference stack or optional workers.
_EXPORTS = {
    "model": ("Model", "example_model"),
    "common": ("Budget", "Refusal", "BudgetExceeded", "NumericInconclusive"),
    "multisensor_group": ("PhysicalEpoch", "ObservationOpportunity",
                          "FiniteGroupFieldModel", "ExactGroupFieldFilter"),
    "interacting_group": ("InteractingGroupModel", "ExactInteractingGroupFilter"),
    "interacting_group_smc": ("ScalableInteractingGroupModel", "JointGParticleFilter",
                              "JointGTransitionSampler"),
    "variable_group": ("VariableCardinalityGroupModel",),
    "variable_group_smc": ("VariableGParticleFilter",),
}
_MODULE = {name: module for module, names in _EXPORTS.items() for name in names}
__all__ = tuple(_MODULE)


def __getattr__(name):
    if name not in _MODULE:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module("." + _MODULE[name], __name__), name)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()).union(__all__))
