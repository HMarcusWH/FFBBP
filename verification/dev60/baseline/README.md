# DEV59 source and owner freeze

[PR 63](https://github.com/HMarcusWH/FFBBP/pull/63) head `a4d7487` and merge `8956cf2` share tree `105f83e`. All 31 GitHub ZIPs from six runs matched their recorded SHA-256 digests and passed ZIP CRC readback. The original host and guest checkers reproduced the summaries from the raw reports. The hosted V2 checker reproduced its host-only record before the addition of the three guest groups and the native U06 reports. The [capture index](captures.json) binds the combined record. The [successor receipt](receipt.json) reconstructs the distinct union independently from frozen identity hashes. No tests were rerun by that readback.

**7,989 of 8,028** original identities have at least one passing observation on the 1,693-file DEV59 source. The saved 7,958 gained 11 host, 18 guest and two GP identities. Twenty-one of 23 GP cases had already passed. This does not qualify a later edition, a deployment host or the complete original suite.

The hosted sweep still records 7,419 passes, 231 failures, 191 errors, 12 skips, 26 U01 identities unobserved and 149 separate overlay obligations. The table traces each of the 422 failures and errors to its first passing context or retained discrepancy.

| Context | Failed | Error |
| --- | ---: | ---: |
| Restored original inputs | 153 | 141 |
| Native dependencies | 46 | 23 |
| Strict guests | 18 | 0 |
| Dedicated host | 4 | 0 |
| U06 GP | 2 | 0 |
| Still unresolved | 8 | 27 |

## Paired owner investigation

The [replay record](owner-replay.json) covers fresh local checks with Python 3.12.16 and source checkouts of pytest, pluggy and iniconfig. The two restored runs used SkylakeX and Haswell arithmetic. These development runs share the original identity outcomes on both profiles. They do not establish qualified wheel installation.

* **35 numerical cases.** Seven unchanged modules on DEV59 returned 140 passes, eight failures and 27 setup errors. Thirty-four refusals name the changed common module. One N17 case stops earlier at the runtime check. The call monitor observed 46 passing tests reaching a common-source refusal in this profile, limiting what those negative controls establish. The [older trace](../../DEV56_OWNER.md) recorded 50 on the historical profile. A paired run on original `cfbc8f1` under local Python 3.12.16 returned 171 passes, one N17 runtime error and three byte mismatches. Parsing both sides identified only the recorded Python version fields in N17, N18 and N19. The [pinned 3.13.5 result](../../DEV54_HISTORICAL_REPLAY.md) remains separate. Eleven paired numerical transcripts matched over 33,333 rows on each tree. New owner certificates still require independent review.
* **Three U01 comparisons.** The 2,792-member original returned 26 passes. DEV59 with 1,264 restored inputs returned 23 passes and three failures. Among 2,724 mathematical paths, 14 differ and one is absent. Three of the 62 product additions differ after the authorized import adaptation. The winner of the one file conflict is unchanged. The third comparison detects removal of seven private path fields and four URLs. Every other backlog field agrees. Rebinding the backlog hash explains the complete acceptance register and guard differences.
* **One legacy comparison.** The R91 R2 map of 2,911 paths equals the R92 parent and R6 fixture. The 2,915-member R92 map equals the R93 parent. The 2,918-member R93 map equals the R6 parent. Its original replay returned 108 passes and one kernel skip. The restored candidate returned 107 passes, one failed parent comparison and the same skip. R91 has 36 changed and one absent path. R93 adds one more changed path.

Both complete 31-module restored runs returned 957 passes, three failures and ten host skips. Both legacy suites retained the failure. Their individual outcomes agree with the archived campaigns.

## Recovered D18 driver

The [map comparison](owner-maps.json) corrects the missing-file description in the [DEV57 narrative](../../DEV57_REVIEW.md). The public B16 ZIP is present with all 47 shared members identical and the original executable excluded. The missing path was the D18 shell driver. Its exact bytes are retained as an inert template. The runner works on a disposable copy and discards all generated outputs.

[SkylakeX](d18-skylakex.json) reproduced all eight outputs byte for byte. [Haswell](d18-haswell.json) differed by one binary64 step in the order-four Gauss-Jacobi diagnostic, also recorded in the merged document. Both runs preserved the independent exact fraction floor and mandatory abstention. Neither changes an original verdict.

## Reproduction

From a full clone, the first two commands use only public records. The third requires the Linux numerical dependencies and regenerates disposable results. Retain the reported byte differences.

```bash
python -I -B verification/diagnostics/dev60_baseline.py --check
python -I -B verification/diagnostics/test_dev60_baseline.py -v
python -I -B verification/diagnostics/dev60_d18.py
```

With authorized external inputs, supply the directory of numeric GitHub artifact ZIPs and the five original ZIP paths. The original checkers run from a temporary detached checkout. Private archives remain outside Git.

```bash
python -I -B verification/diagnostics/dev60_baseline.py --check --captures "$GITHUB_ZIPS"
python -I -B verification/diagnostics/dev60_owners.py \
  --u01 "$U01" --r91r2 "$R91_R2" --r92 "$R92" --r93 "$R93" --r6 "$R6"
```
