# FFBBP mathematical specification

**DEV62 research edition · runtime `2.0.0.post2.dev61+build20261215.1`**

The question that fixes a posterior is *which experiment produced this observation?* An empty scan, a scheduled report that never arrived and a sensor that was never scheduled can all serialize to a list of length zero. Their likelihoods differ. So do a count vector, a uniformly shuffled list and a set of continuous returns. Start with the experiment and its measure, then choose the computation and the guarantee.

This directory is the mathematical reference for the research edition. Its [runtime manifest](../../verification/maintenance/source.json) binds the installed source. It applies the [maintenance patches](../../verification/maintenance/README.md) to the [DEV61 merge](https://github.com/HMarcusWH/FFBBP/tree/b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433), including the [transformations](../../verification/maintenance/ffbbp_maintenance.py) applied during installation. A change to a likelihood, measure, prior, acquisition law, truncation convention or target quantity requires an explicit change of scope. Archived manuscripts and earlier solver editions retain their original scope.

## Reading paths

| Question | Specification |
|---|---|
| What exactly is conditioned on? | [M1 joint law](model.md#m1) · [M2 opportunities, clocks and revisions](model.md#m2) |
| What can exist, move or be observed? | [M3 population and groups](model.md#m3) · [M4 emissions and selection](model.md#m4) · [M5 joint synthetic law](model.md#m5) |
| How do we compute it? | [I1 finite filter](inference.md#i1) · [I2 particles](inference.md#i2) · [I3 smoothing](inference.md#i3) · [I4 conditional PMBM](inference.md#i4) · [I5 fields and objectives](inference.md#i5) · [I6 replay](inference.md#i6) |
| What error does a number bound? | [B1 TV and boxes](bounds.md#b1) · [B2 current marginals](bounds.md#b2) · [B3 paths](bounds.md#b3) · [B4 clocks and origins](bounds.md#b4) · [B5 continuous cells](bounds.md#b5) · [B6 arithmetic](bounds.md#b6) |
| Which conclusions follow? | [Identification, interventions and decisions](interpretation.md) · [proof map and checks](proof-map.md) · [original mathematical obligations](MATHEMATICAL_OBLIGATION_CROSSWALK.json) |

Cite the edition and section, for example `DEV62 M4`. These are local equation and algorithm identifiers. The original programme uses three-character identifiers such as `M04` and four-character identifiers such as `B017`. The [historical statement inventory](../../verification/ABSTRACT_STATEMENT_INVENTORY.md) uses a separate convention such as `M04.01`.

## Profiles and outputs

H denotes object histories, G the group and interaction structure, C aggregate counts or marked events, and O measurements through an observation operator. These labels describe roles. Combining them requires a joint law such as M5. See the [model guide](../MODEL_FAMILIES.md) for a selection example.

| Profile | Fixed target | Computation and interpretation |
|---|---|---|
| `finite-HG-multisensor-demo-v1` | Current finite field, slots and exclusive partition, with categorical counts | `ffbbp epoch-demo` and `epoch-infer`. Binary64 enumeration. The default example starts here. |
| Conditional H | Independent object histories at fixed field and nuisance, Gaussian cluster sensor in I4 | Poisson multi-Bernoulli mixture (PMBM). Hypothesis loss is local to the represented update. |
| B016 and B017 | Interacting populations with birth ordinals. B016 has finite modes, B017 has continuous response amplitudes | Tiny references or sampling. The emitted finite q2 law is another target. |
| U07 | C counts and O operator readings sharing a static Gaussian prior | Bounded numerical integration, subject to diagnostics. |
| N29 with N30 | Synthetic H/G/C/O law with two physical epochs and one transition | `commit_posterior`, `replay_archived` and `verify_posterior`. Binary64 path reconstruction and conditional Gaussian moments. |
| DEV59 through DEV61 finite bounds | A supplied finite law, component enclosures and approximation, possibly including clocks and assignment labels | Rational bounds with explicit premises. No automatic transfer to the binary64 profiles above. |

**Worked example.** For the two-slot demo, fix the field. There is one empty world, four worlds with a single live slot (two choices of slot times two sites), and eight worlds with two live slots (four site assignments times two partitions). The two field settings give $2(1+4+8)=26$ possible worlds. The demo gives positive mass to all 26. This count refers to the current state after the observations. It does not count histories, distinct causes or identified objects. See the [quickstart](../QUICKSTART.md) and [executable comparison](check.py).

## Symbols and conventions

| Symbol | Meaning |
|---|---|
| $t,T$ | Physical epoch and final epoch. Time indices are local to a profile. N29 labels epochs 0 and 1. |
| $X_t,F_t,U_t$ | Joint state, shared field and nuisance variables. The state includes any memory needed to make the specified transition valid. |
| $S_t,G_t,W_t$ | Live set, exclusive partition and possibly overlapping response amplitudes. Both sites and amplitudes may be latent. |
| $Y_j,A_j,\tau_j$ | Observation, origin assignment and physical acquisition epoch of opportunity $j$. Arrival time may differ. |
| $\pi,K,L,Z$ | Prior, transition kernel, likelihood and normalizing evidence. Densities use the declared observation measure. |
| $P,Q,d$ | Normalized target, normalized approximation and allowance on their total variation distance on the **same** measurable space. |
| $\ell,h,w$ | Lower, upper and actual unnormalized weights. A subscript on a sum identifies its event. |
| $[E],x_+$ | Indicator of a proposition, and $\max(0,x)$. Empty products equal one. Impossible branches have weight zero. |

Subscripts on functions distinguish sensors or states. A stated sum becomes an integral only under the indicated probabilistic kernel. Finite support, exact rational arithmetic, an error enclosure and independent scientific acceptance are four separate claims. A digest identifies bytes. It cannot certify premises about the source or environment.
