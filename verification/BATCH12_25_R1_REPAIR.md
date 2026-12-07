# Batch 12.25 R1 — retained failure and primitive isolation

Pinned failed candidate: `c5a01a3c29369e862d25c78cb6625e6f72f21961`. Tested merge preview `8b9def9465ccf47ebbd621081c28e05c7bdf1fea`. [Initial failed run](https://github.com/HMarcusWH/FFBBP/actions/runs/47830479531), Lean job 146667727242 and Python job 146667727725. Build 205/205, Python 124/124 (2.257 s), named strict reports 903/949. All 898 prior accepted names pass; five new names pass and 46 new names report exactly [propext]. There are 65 nonblocking lint warnings. No other named axiom dependencies were reported.

[Original evidence archive](https://github.com/HMarcusWH/FFBBP/actions/runs/47830479531/artifacts/16069587766) 16069587766: 20,171 bytes; SHA-256 `8cddf0122dc935a302daed6781e212541ccf8f4c90cf9e0e71668fade70c9953`; ZIP CRC verified. Archive members: lake-manifest.json (3,123 bytes; SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`), lean-smoke.log (72,640 bytes; SHA-256 `aaa1d7bc0d717c449274ab1b415963cc22dcbf145b4db56acded01d784c463be`), lean-build.log (112,742 bytes; SHA-256 `5c74fbd84fe39e2138b41f3adbadcdd8e8fef59ff47bc64949da8fca40fb4324`). The prior accepted main archive has an identical manifest and its 898-line report is the exact byte prefix. The [permanent original failed report](../verification/evidence/BATCH12_25_INITIAL_FAILED_AXIOM_REPORT.txt) matches the archived report by Git blob identity `a488e31521e6877955ca7772c20814e31ee18851`. It includes all failures and is not an acceptance record.

A standalone diagnostic lists 68 pinned core arithmetic/order declarations, including all direct Int references of the failed candidate and additional relevant primitives. The diagnostic runs before native build and retains its log; its reports are not used to waive the original strict gate. Native diagnostic output is pending. The intended constructive repair preserves actual Int operations, predicates, all 51 candidate statements, prior 898 reports, and regression methods. No accepted theorem or proof policy changes.


## Constructive R1 candidate

The new StrictIntArithmetic module proves additive identities and order transport for ordinary Int operations using the two actual constructors. Nonnegative balance witnesses establish equality and closure of signed addition; direct natural-number equalities establish cancellation, associativity and negation. Order proofs use the actual Int.NonNeg predicate and explicit natural increments. The strict-less-than correspondence uses actual Int.lt, not a substituted relation. The only new helper definitions are the positive/negative coordinate parts and the balance predicate. The 68-name upstream diagnostic remains separate from the strict proof inventory.

40 distinct direct standard Int lemma references of the original interval source have local replacements. The source change is mechanically reversible after removing the new import and changing the helper qualifier back to Int. All 51 original statements and the five previously passing proof blocks are preserved. The 66 new named support declarations are appended after all 949 original names; the new target is 1015 exact empty-axiom reports, with 124 regression methods unchanged. All new helpers are audited, including material support lemmas, rather than hiding them behind endpoint checks.

This is a submitted proof-body repair candidate, not an accepted mathematical result. Native primitive audit, helper compilation and dependency reports, downstream proof verification, full regression, archive verification, merge and main replay are required. No local Lean executable is available; no local elaboration or empty-axiom claim is made. The ordinary Int domain, existing mathematical statements, original failed report, historical source, strict policy, dependency lock, frozen RC1 and publication boundaries are unchanged.

### Appended named helper inventory

- `FFBBP.StrictIntArithmetic.natRightComm`
- `FFBBP.StrictIntArithmetic.natCancelSuffix`
- `FFBBP.StrictIntArithmetic.eqOfCross`
- `FFBBP.StrictIntArithmetic.balanceSelf`
- `FFBBP.StrictIntArithmetic.balanceUnique`
- `FFBBP.StrictIntArithmetic.balanceChange`
- `FFBBP.StrictIntArithmetic.balanceSubOrdered`
- `FFBBP.StrictIntArithmetic.balanceSubNatNat`
- `FFBBP.StrictIntArithmetic.balanceAddCore`
- `FFBBP.StrictIntArithmetic.balanceAdd`
- `FFBBP.StrictIntArithmetic.posNeg`
- `FFBBP.StrictIntArithmetic.negNegPart`
- `FFBBP.StrictIntArithmetic.balanceNeg`
- `FFBBP.StrictIntArithmetic.add_comm`
- `FFBBP.StrictIntArithmetic.add_assoc`
- `FFBBP.StrictIntArithmetic.add_right_comm`
- `FFBBP.StrictIntArithmetic.add_left_comm`
- `FFBBP.StrictIntArithmetic.add_zero`
- `FFBBP.StrictIntArithmetic.zero_add`
- `FFBBP.StrictIntArithmetic.neg_neg`
- `FFBBP.StrictIntArithmetic.subNatNatSelf`
- `FFBBP.StrictIntArithmetic.add_right_neg`
- `FFBBP.StrictIntArithmetic.add_left_neg`
- `FFBBP.StrictIntArithmetic.add_neg_cancel_right`
- `FFBBP.StrictIntArithmetic.neg_add_cancel_right`
- `FFBBP.StrictIntArithmetic.neg_add_cancel_left`
- `FFBBP.StrictIntArithmetic.add_left_cancel`
- `FFBBP.StrictIntArithmetic.neg_add`
- `FFBBP.StrictIntArithmetic.sub_add_cancel`
- `FFBBP.StrictIntArithmetic.sub_zero`
- `FFBBP.StrictIntArithmetic.sub_eq_iff_eq_add`
- `FFBBP.StrictIntArithmetic.sub_eq_iff_eq_add_rev`
- `FFBBP.StrictIntArithmetic.sub_eq_zero_of_eq`
- `FFBBP.StrictIntArithmetic.sub_eq_zero`
- `FFBBP.StrictIntArithmetic.sub_sub`
- `FFBBP.StrictIntArithmetic.sub_sub_self`
- `FFBBP.StrictIntArithmetic.sub_neg`
- `FFBBP.StrictIntArithmetic.neg_sub`
- `FFBBP.StrictIntArithmetic.add_sub_assoc`
- `FFBBP.StrictIntArithmetic.add_sub_add_left`
- `FFBBP.StrictIntArithmetic.two_mul`
- `FFBBP.StrictIntArithmetic.nonnegWitness`
- `FFBBP.StrictIntArithmetic.leIntro`
- `FFBBP.StrictIntArithmetic.leDest`
- `FFBBP.StrictIntArithmetic.le_refl`
- `FFBBP.StrictIntArithmetic.le_of_eq`
- `FFBBP.StrictIntArithmetic.le_trans`
- `FFBBP.StrictIntArithmetic.le_total`
- `FFBBP.StrictIntArithmetic.le_antisymm`
- `FFBBP.StrictIntArithmetic.add_le_add_left`
- `FFBBP.StrictIntArithmetic.add_le_add_right`
- `FFBBP.StrictIntArithmetic.add_le_add`
- `FFBBP.StrictIntArithmetic.neg_le_neg`
- `FFBBP.StrictIntArithmetic.neg_le_of_neg_le`
- `FFBBP.StrictIntArithmetic.neg_le_zero_iff`
- `FFBBP.StrictIntArithmetic.sub_le_sub_left`
- `FFBBP.StrictIntArithmetic.sub_le_sub_right`
- `FFBBP.StrictIntArithmetic.sub_le_sub`
- `FFBBP.StrictIntArithmetic.sub_le_of_sub_le`
- `FFBBP.StrictIntArithmetic.add_nonneg`
- `FFBBP.StrictIntArithmetic.sub_nonneg`
- `FFBBP.StrictIntArithmetic.sub_nonneg_of_le`
- `FFBBP.StrictIntArithmetic.lt_iff_le_and_ne`
- `FFBBP.StrictIntArithmetic.le_of_lt`
- `FFBBP.StrictIntArithmetic.lt_of_not_ge`
- `FFBBP.StrictIntArithmetic.not_le_of_gt`
