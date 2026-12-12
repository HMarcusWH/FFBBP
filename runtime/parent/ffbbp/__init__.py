"""FFBBP 2.0 integrated local research runtime. No operational authorization."""
__version__='2.0.0.post2.dev50+build20261024'
from .model import Model, example_model
from .common import Budget, Refusal, BudgetExceeded, NumericInconclusive

# Explicit, separately scoped E1/E3/E4 research reference.
from .multisensor_group import PhysicalEpoch, ObservationOpportunity, FiniteGroupFieldModel, ExactGroupFieldFilter

# E4 non-factorizing group/population reference (separate from H conditional PMBM).
from .interacting_group import InteractingGroupModel, ExactInteractingGroupFilter

# B019 Monte Carlo G-family extension; original E4 exact reference remains frozen in ancestry.
from .interacting_group_smc import ScalableInteractingGroupModel,JointGParticleFilter,JointGTransitionSampler

# B016 structurally variable (bounded) population -- separate law from fixed slots.
from .variable_group import VariableCardinalityGroupModel
from .variable_group_smc import VariableGParticleFilter
