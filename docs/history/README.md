# Research history and original records

[Documentation](../README.md) · [Current architecture](../architecture.md) · [Research status](../../RESEARCH_STATUS.md) · [Verification guide](../../verification/dev62/README.md)

Use this page to recover the question a particular build answered. Each edition link opens its verification record at the merge commit. Following a relative source link from there keeps you in that revision. For a first run today, use the [installation guide](../INSTALL.md) and [two-epoch example](../QUICKSTART.md).

## Before publication

The [DEV61 merge](https://github.com/HMarcusWH/FFBBP/tree/b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433) is the baseline for the research runtime. Its [project overview](https://github.com/HMarcusWH/FFBBP/blob/b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433/README.md), [research status](https://github.com/HMarcusWH/FFBBP/blob/b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433/RESEARCH_STATUS.md) and [remaining work](https://github.com/HMarcusWH/FFBBP/blob/b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433/verification/REMAINING_BUILD.md) preserve the earlier entry points. Use those pages to interpret decisions made at that time. The [current specification](../specification/README.md) gives the assumptions for the published examples.

The [original architecture](https://github.com/HMarcusWH/FFBBP/blob/010bb7e5e43f23f637b4f5745ad1ce1e9166e1e4/docs/CURRENT_ARCHITECTURE.md) described DEV54. The file named [CURRENT_ARCHITECTURE.md](../CURRENT_ARCHITECTURE.md) includes later additions through DEV60. Earlier claim records cite that path. The [current build guide](../architecture.md#how-the-package-is-built) explains which of those sources are staged into the installed edition.

## Runtime editions

| Record | PR | What to look for |
|---|---|---|
| [DEV61](https://github.com/HMarcusWH/FFBBP/blob/b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433/verification/DEV61_ENGINEERING.md) | #65 | Root installation, positive count tails, corrected certificates, archived posterior replay and finite association bounds |
| [DEV60](https://github.com/HMarcusWH/FFBBP/blob/475a120e0609b611e92270bda625ea375f036099/verification/DEV60_INTEGRATION.md) | #64 | Joint histories, the optional H/G/C/O checkpoint and benchmark protocols |
| [DEV59](https://github.com/HMarcusWH/FFBBP/blob/8956cf23ae56b24b894878fe6eea4ec79a6058d7/verification/DEV59_VERIFICATION.md) | #63 | Current marginal bounds, polynomial enclosures and measured resource costs |
| [DEV58](https://github.com/HMarcusWH/FFBBP/blob/891fd00b48b9e2fcade398e4be4b1e5f7effff4b/verification/DEV58_VERIFICATION.md) | #62 | Optional partition bounds, quadrature and the Linux profile |
| [DEV57](https://github.com/HMarcusWH/FFBBP/blob/ee1c8e442f790490e0fdd99b221e69610271d632/verification/DEV57_VERIFICATION.md) | #61 | Arithmetic witnesses, intended rejection reasons and native compatibility |
| [DEV56](https://github.com/HMarcusWH/FFBBP/blob/db2f226f3ec370471cd95ed390130ebc03ac07d0/verification/DEV56_VERIFICATION.md) | #60 | Test identities across execution profiles and historical source comparisons |
| [DEV55](https://github.com/HMarcusWH/FFBBP/blob/423a5082cbc46f97f0eb7bcaffaf697c58e0617f/verification/DEV55_RECOVERY.md) | #59 | Recovered evidence and conditional partition bounds |
| [DEV54](https://github.com/HMarcusWH/FFBBP/blob/010bb7e5e43f23f637b4f5745ad1ce1e9166e1e4/verification/DEV54_VERIFICATION.md) | #58 | Finite error transport, native graph calculations and the original source sweep |
| [DEV53](https://github.com/HMarcusWH/FFBBP/blob/00dd28cdaa278ef1e995b5d5fbd971af6a27081a/verification/DEV53_REPAIRS.md) | #57 | Repairs following the public runtime import |
| [Public runtime](https://github.com/HMarcusWH/FFBBP/blob/cfbc8f1d97afbcebbee5d27aaf399d2922f793f0/verification/PR56_RUNTIME.md) | #56 | Original public checkout, source identities and local verification record |

**Example of tracing a claim.** To check what a total variation bound measures, start with the [DEV59 correspondence](../../verification/DEV59_CORRESPONDENCE.md) for a current marginal. Compare the [DEV60 joint history](../../verification/DEV60_JOINT.md) with the [DEV61 finite smoother](../../verification/dev61/BOUNDS.md). A bound on the distribution of the current state alone leaves open how well the approximation preserves correlations across time.

## Mathematics and review

The [bootstrap](../BOOTSTRAP.md) describes the early abstract project. The [first edition inventory](https://github.com/HMarcusWH/FFBBP/blob/16b5646d74427ba0e67ec4a317f533e80525f0c6/editions/ABSTRACT_MATH_0.1.0_RC1.md), [bootstrap receipt](https://github.com/HMarcusWH/FFBBP/blob/928b4aef6431e7cebb80104a19014b1c40b8082b/verification/G07_BOOTSTRAP_RECEIPT.md), [proof register](https://github.com/HMarcusWH/FFBBP/blob/04309b5161652bebd7b3cf23869936ab28c2a2e2/verification/G08_R1_PROOF_REGISTER.md) and [claim reconciliation](https://github.com/HMarcusWH/FFBBP/blob/560d5fce2e55638f82577ea6028e6356d07e7a94/verification/G11_CLAIM_RECONCILIATION.md) record its original scope. Later reviews distinguish three questions.

| Question | Historical record |
|---|---|
| Which statement was checked under which hypotheses? | [12.46 reconciliation](https://github.com/HMarcusWH/FFBBP/blob/5bc31d47b95be6350804ead655ca6bb9ccb3dc5f/verification/BATCH12_46_CONSOLIDATED_RECONCILIATION.md) and [individual statement records](../../verification/register/BATCH12_46_STATEMENT_RECONCILIATION.json) |
| How can a reviewer reconstruct the strict and analytical trees? | [12.47 reproduction procedure](https://github.com/HMarcusWH/FFBBP/blob/50e147745d674a4ba5f95a2a1259ed15ccfc836d/verification/BATCH12_47_REPRODUCTION.md), including the later replay results for 12.46 |
| What changed in a proposed statement? | [12.50 review guide](https://github.com/HMarcusWH/FFBBP/blob/320f70bd8c16c68f68945c6bc6fe9dbf8ac32fa5/verification/BATCH12_50_REVIEW.md) for assumptions, differences and candidate changes |

For the [inventory check](../../verification/diagnostics/verify_mathematics.sh), use a full Git clone with both pinned histories available. A source ZIP omits the Git objects needed for the comparison. The [reproduction instructions](../../verification/BATCH12_47_REPRODUCTION.md) explain how to fetch the analytical review history if necessary. From the repository root, run

```bash
bash verification/diagnostics/verify_mathematics.sh
```

Record the checkout revision separately from the two input revisions. A successful inventory check preserves the distinction between strict Lean results, analytical work under review and proposed changes. To apply a theorem to an implementation, check the correspondence and hypotheses for that model.

## Interpreting a test receipt

A test name can appear in several editions. Keep the **source tree, environment, test identity and outcome** together. Use the [reproduction guide](../REPRODUCE.md) to compare the original sweep with later runs.

- The [historical comparisons](../../verification/dev61/archives/README.md) include four tests of exact source bytes. Their passing results belong to the older trees. A public inventory check can verify the recorded dispositions without executing the private inputs.
- The [certificate checks](../../verification/dev61/certificates/README.md) explain how to review the inputs and results of a regeneration. Retain the earlier record when citing a correction.
- The [native profile](../../verification/dev61/native/README.md) specifies its own dependencies and checks. A result obtained there belongs to that environment.

Earlier checkout instructions can select an older runtime. When comparing two builds, install each into its own environment, record the imported package location and keep the resulting run directories separate.
