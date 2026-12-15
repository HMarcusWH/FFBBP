# Historical source comparisons

Four frozen tests ask whether the combined tree still contains the exact bytes of older source trees. Three belong to U01 and one belongs to R92. Each assertion is expected to pass on its own historical tree and fail on the restored public tree. The replay keeps the two verdicts separate.

## Offline check

From the repository root, run the following with Python 3.12.

```sh
python -I -B verification/dev61/archives/replay.py
python -I -B verification/dev61/archives/test_replay.py -v
```

This checks the frozen source inventory, the published owner comparison and all 135 test identities against their recorded dispositions. Parameterized identities are matched by SHA-256 because public display labels can be abbreviated. The report sets `private_replay_executed` to false.

## Private replay

Use the original five ZIPs, an external temporary directory and a Linux environment with the runtime test dependencies and pytest. The inherited tests use subprocesses and local loopback sockets. Set each variable to the corresponding absolute archive path. Run the following in a private environment.

```sh
python -I -B verification/dev61/archives/replay.py \
  --u01 "$U01" --r91r2 "$R91_R2" --r92 "$R92" --r93 "$R93" --r6 "$R6"
```

The runner verifies all five archive digests and the U01 and R91–R93 lineage via [the original comparison](../../diagnostics/dev60_owners.py). It runs the 26 U01 tests on the 2,792-file candidate, then the 109 inherited tests on the R93 reconstruction of 2,918 files. It repeats both sets on the public runtime with the verified R6 supplements. Staged source inventories are checked before and after each suite or pair. All temporary source copies, journals and raw test output stay outside the checkout and are discarded. Keep the private archives outside Git.

| Source context | Passed | Failed | Permitted skip |
| --- | ---: | ---: | ---: |
| Historical owners | 134 or 135 | 0 | 1 or 0 |
| Restored public source | 130 or 131 | 4 | 1 or 0 |

Only the kernel test reporting no cgroup v2 mount can skip. The two rows reuse the same 135 identities. A successful command confirms this comparison and transfers zero passes to the current source ledger. It provides no host qualification or release authorization.

The published owner comparison lists matching, changed and absent path counts in that order. The R84 map has 14 changes and one missing path. Three product additions changed after accounting for the permitted import adaptation. The guard checks overlap the R84 map. The R91 parent check covers 36 changes and one absent path. The full R93 map includes one additional change beyond R91. A differing hash identifies a source change. Behavioral validation of each change remains separate.

## R92 independent reader on DEV61

The restored legacy run also exercises a separate R92 reader. Its archived policy references the previous capability matrix. This stops four assertions at the policy check and can mask the two tests that expect a later refusal. Keep the legacy result, then run the public successor separately.

```bash
python -I -B verification/dev61/archives/r92.py
```

The runner reconstructs the DEV61 policy from the original bytes with exactly one matrix digest replacement. It checks the complete result before updating the single policy digest in a disposable copy of the reader. All seven original tests run unchanged. The two negative cases must reach the committed journal head and model fixture checks, respectively.
