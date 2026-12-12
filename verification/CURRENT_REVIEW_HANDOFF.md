# Independent reviewer handoff

## Public mathematics · 12 December 2026

[PR #55](https://github.com/HMarcusWH/FFBBP/pull/55) added a [review form tied to the compiled evidence](BATCH12_50_REVIEW.md#complete-the-51-statement-review). The [hosted replay](https://github.com/HMarcusWH/FFBBP/actions/runs/49026457745) passed on main. Independent compilation and assessment of all 51 statements remain open.

### Rebuild and prepare the review

Use a fresh, independently administered Linux host with Bash 4+, Git, Python 3.10+, Lean 4.35.0 and the matching Lake. Read the [compiler pin and build requirements](BATCH12_47_REPRODUCTION.md#independent-replay). Start at the root of a full clone containing both main and `review/analytical-evidence`. Keep the output directory outside the clone.

```bash
set -euo pipefail
out="$(mktemp -d)"
git rev-parse HEAD | tee "$out/kit-commit.txt"
bash verification/diagnostics/verify_mathematics.sh
bash verification/diagnostics/replay_batch12_47.sh "$out/build" 2>&1 | tee "$out/session.log"
review=verification/diagnostics/check_review50.py
python3 -I -B "$review" --native "$out/build" --prepare "$out/reviewer.json"
```

Retain the complete build directory, the transcript and the kit revision. The form binds 34 file digests. Check the actual Lean types, hypotheses, quantifiers, conclusions and exclusions against each statement. Record counterexamples and give a reason for each disposition. Complete the [reviewer and environment fields](BATCH12_50_REVIEW.md#complete-the-51-statement-review) and preserve the original evidence.

### Check the completed form

In the same shell, after the review, run the following.

```bash
python3 -I -B "$review" --native "$out/build" --review "$out/reviewer.json"
```

Inspect the disposition counts even when the command succeeds. A complete submission can contain mismatches and unresolved rows. The reviewer must supply an independent assessment and sign-off. The strict sources account for 18 matches and the analytical sources for 33 within their hypotheses. Standalone experiments are outside this review.

The commands below the historical heading apply only to their named revisions.

## Historical baselines — before final 12.45 integration

The dated evidence and counts below are retained historical records, not the current merge queue or inventory.

[Batches 12.45A–C merge reconciliation](BATCH12_45ABC_MERGE_RECONCILIATION.md): PRs #45, #46 and #47 merged. At the pinned merged baseline, 1,087 accepted strict root reports and 15 verified standalone empty-axiom declarations; 126 analytical review-only candidates. The strict-root integration is a draft proposal requiring native delta capture and exact replay before admission. Five mathematical correspondence IDs remain in 12.45D/E. No release or analytical promotion. The earlier baseline below remains historical.

[Integrated closeout](BATCH12_42_INTEGRATED_CLOSEOUT.md): PRs #41, #43 and #42 are merged. The tested finite merge passed 210 native build jobs, 1,087 ordered strict empty-axiom reports, all 2,407 visible native constant records and 131 Python regression methods; the integrated documentary revision changes no tested mathematical inputs. All three final archives were rehashed and all 107 analytical reports matched the pinned references. The 96 analytical candidates remain review-only. The existing public mathematical scope, historical records, frozen RC1 and strict policy are unchanged. Independent external reproduction, statement review, remaining provenance and rights decisions are outstanding. No release is authorized. All dated counts below are historical snapshots.

The original candidate-pinned replay instructions below remain historical and applicable to that exact source revision. The successful finite merge and subsequent documentation-only integration are reconciled in the current record. Independent reviewer identity, observations and sign-off fields remain pending; the prior integration table is historical, not a current merge queue.

The original 12.37 run and the signed-off status of any future review are separate records. A reviewer can reproduce the historical inventory with the [12.34 replay kit](BATCH12_34_INDEPENDENT_NATIVE_REPLAY_HANDOFF.md) and inspect the [12.38 reconciliation](BATCH12_38_REPLAY_AND_PROVENANCE.md). The instructions below address the expanded finite candidate at its own exact revision.

## Finite proof candidate

Use a fresh checkout at `f3fd8a0a49726831e9dc75b5f61d8fa0179bf073`, tree `399b3a801f43f6518c7bc2ec66ac6859672156ac`. The pinned compiler is Lean 4.35.0, commit `eb6cafb7290e8bd5f2937522d8d804f58f02bafc`. An independent reproduction should identify who controlled the host and which source or binary caches it used. For a source rebuild, start with no prior `.lake` project directory and run the following after installing the toolchain.

```bash
set -euo pipefail
git switch --detach f3fd8a0a49726831e9dc75b5f61d8fa0179bf073
test "$(git rev-parse 'HEAD^{tree}')" = 399b3a801f43f6518c7bc2ec66ac6859672156ac
export LAKE_NO_CACHE=true LAKE_ARTIFACT_CACHE=false LAKE_RESTORE_ARTIFACTS=false
lake --no-cache build FFBBP
git diff --exit-code -- lake-manifest.json
python3 - <<'PYTHON'
import json, pathlib, subprocess
for package in json.loads(pathlib.Path("lake-manifest.json").read_text())["packages"]:
    seen = subprocess.check_output(
        ["git", "-C", ".lake/packages/" + package["name"], "rev-parse", "HEAD"], text=True
    ).strip()
    if seen != package["rev"]:
        raise SystemExit(f"Unexpected revision for {package['name']}")
PYTHON
lake env lean -DwarningAsError=true FFBBP.lean > named.log
cat verification/evidence/{BATCH12_27_R3_AXIOM_REPORT,FINITE_EVIDENCE_STRICT}.txt | cmp - named.log
lake env lean verification/diagnostics/BATCH12_36_ENVIRONMENT_AUDIT.lean > native.log
python3 verification/diagnostics/check_environment_drift.py verification/evidence/BATCH12_36_ENVIRONMENT_AUDIT.log native.log --extension verification/evidence/FINITE_EVIDENCE_ENVIRONMENT.log
python3 verification/diagnostics/BATCH12_36_CHECK_ENVIRONMENT.py . native.log summary.json --extension-report verification/evidence/FINITE_EVIDENCE_STRICT.txt
lake env lean -DwarningAsError=true verification/diagnostics/FiniteEvidenceExamples.lean
python3 -I -B examples/abstract_counterexamples.py
python3 -I -B examples/finite_evidence_checks.py
```

The local result was 1,087 named theorems with empty axiom sets, 2,407 visible constants in 51 modules, 14 Lean examples and 126 inherited plus five added Python methods. The ordered strict output has SHA-256 `438a173de8963b3a659165c09e41c529a1bdbfa9cd269f2d55ee310232c94e5c`. All 42 additional native records have empty axiom sets. Both jobs passed in the [hosted finite-candidate run](https://github.com/HMarcusWH/FFBBP/actions/runs/48136883802). Its seven-member artifact matched the reported digest and passed ZIP CRC checks. Its full strict output and raw environment output were byte-identical to the local results. The archive SHA-256 is `5afb198090ad1b3ca5b510cd61507bc3a23ef396fed6e34fb8ff388de6f9968a`. The separate source rebuild of the pre-extension mathematics reproduced its full native inventory and both primitive diagnostics. The frozen RC1 edition was rechecked against all 19 original paths, sizes and Git blobs, totaling 65,580 bytes. [Finite changes](https://github.com/HMarcusWH/FFBBP/pull/43) · [CI changes](https://github.com/HMarcusWH/FFBBP/pull/41)

## Mathematical review questions

| Item | Question to assess |
| --- | --- |
| G70 | Does a positive observed event in two normalized agreeing laws induce a unit Bayes factor and the same normalized posterior law? Verify behavior with unequal positive likelihoods and with zero likelihoods. |
| G71 | On the attained image, distinguish a unique compatible target value from a constructed factor function. Verify precisely where selection is supplied or discharged by finite enumeration. |
| G75 | Verify the conditional likelihood ratio at a compatible repeated observation and the two directions of identified-set preservation for reversible encoding. Check the independent hypotheses for the finite Shannon-entropy identity in the written proof. |
| M15.02 | Verify that the finite theorem computes each returned set's diameter and establishes both its tail and mean from the two coverage guarantees on one law. Review actual measurability and extended expectation separately for any analytical extension. |

Record reviewer identity and independence, commit and statement names, environment and commands, evidence identity, corrections, and a disposition for each item examined. A pending item should identify the missing premise or evidence. The project owner controls license selection and any release or edition designation.

## Analytical candidates

The project owner chose on 8 December 2026 to keep Batches 13–15 as review candidates. The pinned analysis revision is `4bdf8649314605277ae4537bba89d7a2bfe88cb1`, tree `eef8fc372a564ac972cacb33ef9b0838c181bfa2`. Pinned Lean 4.35.0 produced 96 project theorem reports and 11 upstream checks across 16 modules in a separate build. The project reports comprise 91 using all three conventional Lean axioms, three empty, one with only `Quot.sound`, and one with `Quot.sound` and `Classical.choice`. Each source has a retained SHA-256 digest. The review workflow compares every name, axiom set and input digest and treats compiler warnings as errors. [Analytical source and reproduction notes](https://github.com/HMarcusWH/FFBBP/tree/4bdf8649314605277ae4537bba89d7a2bfe88cb1/verification/analytical) · [Per-declaration report](https://github.com/HMarcusWH/FFBBP/blob/4bdf8649314605277ae4537bba89d7a2bfe88cb1/verification/analytical/PINNED_ANALYTICAL_REPORTS.json) · [Hosted analytical review](https://github.com/HMarcusWH/FFBBP/actions/runs/48143678562)

Review the hypotheses and quantifiers in the exposition against the formal statements. In particular, check normalization and zero-probability cells in the finite information identities, assumptions on measurable scores and random sets, versions of conditional distributions, nonnegative integrals for unbounded risk, and the difference between fixed-horizon and growing-horizon limits. The Bernoulli misspecification result normalizes actual word likelihoods. The common-limit minimax theorem permits arbitrary measurable observation spaces and finite nonempty label sets. [Public exposition](../mathematics/FOUNDATIONS.md)

## Parallel review and integration plan

| Work | Can start with | Evidence needed to finish |
| --- | --- | --- |
| Independently reproduce the finite candidate | Pinned source, replay commands above and the published finite evidence | An independently controlled machine, identified compiler and dependency provenance, and the reviewer's own named, native and regression results. |
| Review the mathematical correspondence | Public obligation register, finite candidate, analytical source and exact theorem reports | Named reviewer dispositions comparing each claimed statement with the formal hypotheses, domain and conclusion. Record which claims have finite proofs and which have analytical review evidence. |
| Complete provenance and rights assessment | Existing archive index, nested package observations and the frozen prior edition | Identify an original G82 source if available, retain the secondary status of G64–G80 and the proposed status of G81. For any proposed distribution, the owner decides the license and redistribution rights of the actual contents. |
| Integrate reviewed public changes | CI [#41](https://github.com/HMarcusWH/FFBBP/pull/41), register [#42](https://github.com/HMarcusWH/FFBBP/pull/42), finite mathematics [#43](https://github.com/HMarcusWH/FFBBP/pull/43) | The finite branch starts at the CI branch tip. Integrate CI before the finite change, or rebase the finite change after a squash merge. The register can proceed independently. Replay the combined main revision before recording integrated counts. |
| Consider a new edition | Completed reproduction, review, rights and integrated replay | Owner selects the edition and authorizes any release. Retain the identity and evidence of the original RC1. |

The November 74-item systems checklist describes a different scope. The work above concerns standalone public mathematics and its verification. A group or theorem count supplies no acceptance evidence for a private systems task. [Publication scope](../governance/PUBLICATION_SCOPE.md)
