# Changelog

## DEV62-rc.3 examples and offline verification · 27 December 2026

- Set explicit holdout starts of 2 and 4 for the [short S3 and S4 examples](USER_MANUAL.md#calibration-holdouts). The command defaults, validation rules and runtime distributions are unchanged.
- Added a [two-build end-to-end suite](verification/dev62/end_to_end/README.md) with command, numerical, service, recovery and replay receipts. The reader can now check installed examples offline with `--installed`.

## DEV62-rc.3 numerical corrections · 27 December 2026

- Fixed an exact HMM equality decision that could lose a difference smaller than binary64 precision. Interval reciprocals retain rational endpoints. Cached likelihoods and equality shortcuts validate the requested event first.
- Preserved small Kalman conditional means and smoothed variances, tightened rank checks and stabilized signature and spatial calculations at extreme scales.
- Corrected lost mass and truncation status in ranked and cluster association, cardinality summaries and field mixtures. Protected small cluster weights from intermediate underflow.
- Preserved rare group observations, excluded zero-weight draws from smoothing support and isolated checkpoint histories. Posterior boxes now use exact sums of the supplied binary64 values and outward rounding.
- Added [replayable Encabulator checks](verification/encabulator/README.md) and preserved [the earlier package manifest](verification/maintenance/dev62-rc2.json) for the archived paper studies. The root build now installs the local version ending in `.2`. Replay original inputs into fresh outputs when changing versions.

## DEV62 revised research candidate · 15 December 2026

- Added the [revised preprint](paper/current/FFBBP.pdf), editable source, six reproducible calculations and four figures. The 47-page edition remains available.
- Added a [user manual](USER_MANUAL.md) with an installed-package walkthrough, replay, calibration and the main command reference.
- Bound the [corrected candidate](release/current/README.md) to the audited wheel and source hashes. The earlier candidate retains its original metadata.

## Mathematical audit · unreleased

- Corrected support loss in tracking, finite probability bounds, clock evidence, the synthetic Gaussian generator and independent reference checks. See the [audit and limitations](docs/audit/README.md).
- Separated the corrected default runtime from the [reproducible preprint build](verification/maintenance/README.md). Replay existing observations in a new journal when upgrading.
- Added a [worked origin and amplitude example](docs/audit/bridge.py) and a [paper revision plan](docs/audit/PAPER_PLAN.md).

## DEV62 paper and reader guides · 15 December 2026

- Added the [preprint](paper/FFBBP_2_0_MASTER_PAPER.pdf), a [section guide](paper/README.md) and [offline tools](paper/exhibits/README.md) for all 14 tables and five plots. The software version is unchanged.
- Added a [tutorial on changing an observation](docs/OWN_DATA.md) and executable checks of the printed examples, including a fresh install with the package index disabled.
- Clarified when observation absence is informative, how a likelihood rescaling affects evidence and which history bounds require an exact retained conditional distribution.

## DEV62-rc.1 · Research candidate · Unreleased

- Added a tested installation path, two-sensor example, API exercises, model-selection guide and replay instructions.
- Mapped the mathematical specification to implementations, proof declarations, finite counterexamples and limitations. The [paper companion](paper/README.md) traces the supporting data and figures.
- Separated engineering evidence from independent acceptance for all [74 original decisions](verification/dev62/REQUIREMENTS.md). Retained adverse outcomes and historical-only comparisons in the [research status](RESEARCH_STATUS.md).
- Added [candidate assembly and verification](release/README.md), dependency inventories, citation metadata and publication checks. The code, observations and numerical defaults in the verified DEV61 wheel are unchanged. This edition adds no license grant.

## [DEV61](https://github.com/HMarcusWH/FFBBP/pull/65) · 15 December 2026

Fixed small censored Poisson tails and the display logarithm of positive rational evidence below binary64 range. Rechecked repeated journal commits inside the transaction and closed the database on failed setup. Integrated finite-history association bounds, archived posterior replay, corrected negative controls, certificate checkers and distribution checks.

The [engineering record](verification/DEV61_ENGINEERING.md) explains the installed runtime, original comparisons, distinct host profiles and limits of each claim.

## [DEV60](verification/DEV60_INTEGRATION.md) · Recovery and integration

Added joint trajectory bounds, simultaneous model projections and an optional performance path. The historical campaign retained five width shortfalls and two timeouts. The successor comparison recorded changed arithmetic work per cell and repeated both solver routes on the original requests.

## Earlier research

See the [history index](docs/history/README.md) for the analytical work, prior solver families, mathematical libraries, original experiments and dated engineering reviews. Earlier version labels identify research snapshots and do not imply a published software release.
