# Independent reviewer handoff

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

The separately compiled analytical revision is `03fba6f1fb800bc716fee54659ab1c0c491eecdc`, tree `8b3cd5f3aefea7a8645ba4538487b720f5e6e5a8`. Review the standard-foundations theorem reports and compare the stated domains with the public exposition. The review includes real risks and identified intervals, product-measure uniqueness, conditional kernels and variance, extended confidence diameter, Dirac limits, a misspecified log-likelihood limit, and fixed-sample minimax results. These candidates have their own source and evidence. [Analytical source and reproduction notes](https://github.com/HMarcusWH/FFBBP/tree/03fba6f1fb800bc716fee54659ab1c0c491eecdc/verification/analytical) · [Hosted analytical review](https://github.com/HMarcusWH/FFBBP/actions/runs/48140345811)
