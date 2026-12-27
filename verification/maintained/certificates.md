# Corrected numerical checks

[cert.py](cert.py) prepares 17 modules covering 577 cases. Each run starts from the [locked maintenance tree](../maintenance/source.json) in a new directory. No generated binding changes the checkout, the wheel or a historical verdict.

| Family | Cases | What the maintained tests check |
| --- | ---: | --- |
| B017 N15–N20 and N23 | 175 | Source and certificate identity, numerical bounds, independent arithmetic reviews and refusals |
| B017 N21, N22 and N24 | 75 | Original D4 data, exact indexed reductions and count composition |
| B017 Build 3H and N25 | 67 | Indexed law, normalization transport and independent rejection of altered inputs |
| Reporting R1, calibration R4 and dispatch R5 | 188 | Model, profile and case identity, full coordinate comparisons and routing |
| D18 and R83 | 72 | Independent quadrature, rational enclosures, component provenance and tilted moments |

## Seven corrected certificates

Run the following command at the repository root in the public CPython 3.12.16 environment with glibc 2.41, MPFR 4.2.2 and the Haswell/AVX2 selectors.

```bash
python -I -B verification/maintained/cert.py --verify
```

The [DEV61 projection](../dev61/certificates/replay.py) supplies expected data from the pinned DEV57 witness and the selected interpreter. The maintained projection then updates only SHA-256 references to `common.py`, `finite_extent_reference.py`, `gaussian_multisensor_reference.py`, `interacting_group.py`, `variable_group.py`, `continuous_influence.py`, `multisensor_group.py` and their dependent files. The [binding checker](../diagnostics/dev57_certificates.py) accepts only quoted digest literals in the numerical programs and checks their normalized syntax trees.

The module runner also checks the [twelve exact producer hashes](certificates/producers.json) for the applicable B017 family.

The verification command deletes each prior certificate and any saved review in the temporary tree. It runs each producer and its separate arithmetic checker in fresh interpreters. Both outputs must match the independent projection byte for byte, including every numerical field. It inventories the entire tree and runs all 175 tests with warnings as errors, using the freshly generated evidence. The check requires the 35 source-dependent comparisons and the exact exception traces for 52 refusal controls. The module sweep independently uses the projection. These executions count once per identity.

## Group source checks

Build 3H binds the current continuous influence source. N25 binds the current interacting, variable and continuous group sources. Each check updates the corresponding digest literals in the producer and independent reviewer, plus the same source identities in the expected certificate. N25 also binds the new certificate digest in the expected review. The historical mathematical inputs, including the N19 and N24 inputs to N25, stay unchanged. Both tests require the producer to regenerate the expected bytes and the independent reviewer to check the arithmetic.

## Original indexed inputs

The N21, N22 and N24 questions concern specified archived mathematical inputs. Each module gets its own copy of those inputs, independently of the corrected seven-certificate calculation.

* N21 and N22 read two binary factor tapes and both manifests from the public source tree. The original D4 result comes from the [DEV58 bundle](../evidence/DEV58_CERTIFICATES.zip) and must match its original digest. The producer and checker each process 1,153,156 second-step arcs per case.
* N24 uses eight individually pinned inputs from N19, N21, N23, D24BQ and phase 14. Its independent reviewer checks 2,048 corners across the two cases. The corrupt N19 test copies valid earlier archives as regular files, so it reaches the specific wrong-archive refusal.

All 12 mathematical members matched the corresponding files in the original R6 containers. Public CI repackages just these members in deterministic ZIP files. Only container digests and their dependent references change in the temporary programs and expected outputs. No private ZIP or fresh execution of the original D4 engine is required. This checks the arithmetic conditional on the original data. It grants no new qualification of the underlying runtime.

## Reporting and floating-point profiles

R1 and R5 derive six pins from [archived contract templates](../dev61/successors.py), case inputs and the corrected source inventory. R1 and R4 first require the new normalization check to reject the original malformed joint. They then transfer mass between coordinates to test the intended support and discrepancy checks separately.

The D18 fourth-order Gauss–Jacobi diagnostic differs by one binary64 step on Haswell. Both the diagnostic and the merged result must match their exact [DEV60 Haswell hashes](../dev60/baseline/d18-haswell.json). The rational floor, enclosure and mandatory abstention stay unchanged.

For R83 the unmodified R80 oracle reproduces all eight original component hashes on SkylakeX. On Haswell it reproduces all eight [companion hashes and projections](certificates/r83-haswell.json). Public CI verifies the companion values in a separate process before testing the corrected oracle. Only the provenance comparison reads these companion projections. The original scalar inputs, high-precision integrations and moment bounds stay unchanged.

To repeat the two-profile comparison on an AVX512_SKX machine, run

```bash
python -I -B verification/maintained/cert_profiles.py --check-skylakex
```

The comparison observed a maximum absolute component difference of `3.552713678800501e-15` across the eight pairs. Each profile still requires exact hashes and exact scalar projections.
