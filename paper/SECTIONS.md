# From the preprint to the implementation

[Open the paper](FFBBP_2_0_MASTER_PAPER.pdf) · [Reading paths](README.md) · [Claim register](../verification/dev62/CLAIMS.md) · [Proof map](../docs/specification/proof-map.md)

Use the PDF bookmarks to open a numbered section. The third column points to the relevant definitions and code. Search the [claim register](../verification/dev62/CLAIMS.md) for a C number to see what the evidence supports and where the claim stops. The [machine-readable register](../verification/dev62/claims.json) includes file hashes and requirement identifiers.

For example, §26 uses **B4** for ordered mark assignments and **C45** for the clock mixture. [Run the example](README.md#check-a-result) to see how keeping fewer assignments changes the answer. A section can draw on multiple claims and a claim can recur under different assumptions.

| § | Section | Specification or guide | Claim IDs |
|---:|---|---|---|
| 1 | Introduction and contributions | [M1](../docs/specification/model.md#m1) [B3](../docs/specification/bounds.md#b3) | C01 C39 |
| 2 | Related foundations and the scope of novelty | [I4](../docs/specification/inference.md#i4) | C02 |
| 3 | State, histories, measures and inference targets | [M1](../docs/specification/model.md#m1) [M2](../docs/specification/model.md#m2) [B3](../docs/specification/bounds.md#b3) | C01 C39 |
| 4 | Observation provenance, selection and temporal semantics | [M1](../docs/specification/model.md#m1) [M2](../docs/specification/model.md#m2) [M4](../docs/specification/model.md#m4) [I6](../docs/specification/inference.md#i6) | C03 C45 |
| 5 | The joint generative law | [M1](../docs/specification/model.md#m1) | C01 |
| 6 | Physical histories and observation origins | [M4](../docs/specification/model.md#m4) [I4](../docs/specification/inference.md#i4) [B4](../docs/specification/bounds.md#b4) | C02 C45 |
| 7 | Group structure and variable cardinality | [M3](../docs/specification/model.md#m3) [I1](../docs/specification/inference.md#i1) | C04 C50 |
| 8 | Aggregate counts and domain observation operators | [M4](../docs/specification/model.md#m4) [M5](../docs/specification/model.md#m5) [B6](../docs/specification/bounds.md#b6) | C04 C05 C42 |
| 9 | Shared fields, nuisance variables and conditional Gaussian calculations | [M4](../docs/specification/model.md#m4) [I5](../docs/specification/inference.md#i5) | C06 |
| 10 | Exact finite and Gaussian reference engines | [I1](../docs/specification/inference.md#i1) [I4](../docs/specification/inference.md#i4) [I5](../docs/specification/inference.md#i5) [B6](../docs/specification/bounds.md#b6) | C07 C43 |
| 11 | Sequential Monte Carlo, proposals and smoothing | [I2](../docs/specification/inference.md#i2) [I3](../docs/specification/inference.md#i3) | C07 |
| 12 | Coupled inference and the variational alternative | [M1](../docs/specification/model.md#m1) [I2](../docs/specification/inference.md#i2) [I5](../docs/specification/inference.md#i5) | C08 |
| 13 | Response geometry, privacy and deceptive alternatives | [Disclosure](../docs/specification/interpretation.md#disclosure-depends-on-the-output) | C09 |
| 14 | Identifiability, model equivalence and falsification | [M3](../docs/specification/model.md#m3) [I1](../docs/specification/inference.md#i1) | C10 |
| 15 | Posterior ownership, corrections and durable recovery | [M1](../docs/specification/model.md#m1) [M2](../docs/specification/model.md#m2) [M5](../docs/specification/model.md#m5) [I1](../docs/specification/inference.md#i1) [I6](../docs/specification/inference.md#i6) [B4](../docs/specification/bounds.md#b4) | C03 C04 C11 C44 |
| 16 | Assurance types, runtime escalation and claim authority | [M1](../docs/specification/model.md#m1) [B6](../docs/specification/bounds.md#b6) | C12 |
| 17 | Finite laws and the error invariant | [M3](../docs/specification/model.md#m3) [B1](../docs/specification/bounds.md#b1) | C13 C14 C50 |
| 18 | Sharp transition contraction and kernel perturbation | [B1](../docs/specification/bounds.md#b1) [B2](../docs/specification/bounds.md#b2) | C13 |
| 19 | Perturbed likelihoods and unequal positive normalizers | [B1](../docs/specification/bounds.md#b1) [B2](../docs/specification/bounds.md#b2) | C14 |
| 20 | Initialization, pruning and finite operation composition | [M2](../docs/specification/model.md#m2) [M5](../docs/specification/model.md#m5) [I3](../docs/specification/inference.md#i3) [B1](../docs/specification/bounds.md#b1) [B2](../docs/specification/bounds.md#b2) [B3](../docs/specification/bounds.md#b3) [B4](../docs/specification/bounds.md#b4) | C15 C16 C38 C39 C40 C44 C45 |
| 21 | Polynomial ranges and conditional expectation enclosures | [B5](../docs/specification/bounds.md#b5) | C17 C41 |
| 22 | Adaptive refinement, directed precision and accounting | [B5](../docs/specification/bounds.md#b5) [B6](../docs/specification/bounds.md#b6) | C17 C18 |
| 23 | Exact reuse and allocation among finite queries | [B5](../docs/specification/bounds.md#b5) | C19 C20 |
| 24 | Formal inventory and semantic correspondence | [B2](../docs/specification/bounds.md#b2) [B3](../docs/specification/bounds.md#b3) | C21 C22 C23 C40 C50 |
| 25 | Polynomial certification results | [B5](../docs/specification/bounds.md#b5) | C17 C24 C41 |
| 26 | Finite histories and a derived continuous cell model | [I3](../docs/specification/inference.md#i3) [B2](../docs/specification/bounds.md#b2) [B3](../docs/specification/bounds.md#b3) [B4](../docs/specification/bounds.md#b4) [B5](../docs/specification/bounds.md#b5) [B6](../docs/specification/bounds.md#b6) | C25 C26 C27 C39 C45 |
| 27 | Solver performance under resource limits | [I2](../docs/specification/inference.md#i2) [B6](../docs/specification/bounds.md#b6) | C28 C29 C30 C31 C32 C41 C49 |
| 28 | Portability and historical regression results | [I6](../docs/specification/inference.md#i6) | C33 C34 C35 C46 C48 |
| 29 | Reproducing the results | [Exhibits](exhibits/README.md) | C36 C37 C41 C42 C43 C44 C46 C47 C48 |
| 30 | Engineering evidence and open scientific requirements | [Requirements](../verification/dev62/REQUIREMENTS.md) | C37 C46 C47 C49 |
| 31 | Discussion and conclusions | [B3](../docs/specification/bounds.md#b3) | C37 C39 C41 C45 C47 |

**M** covers the model and observation measures, **I** the inference algorithms and **B** the error bounds and their assumptions. For formal statements follow the [proof map](../docs/specification/proof-map.md). [Tables and figures](exhibits/README.md#find-an-exhibit) have a separate index by exhibit identifier.
