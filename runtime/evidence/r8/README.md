# R8 runtime evidence

**Partial snapshot.** The [identity table](identities.csv) accounts for all 8,028 frozen tests. The [summary](summary.json) separates results for the R6 candidate from results obtained with preserved R93 source files. The full release guard denied authorization.

| Source selection | Passed | Failed | Pending |
| --- | ---: | ---: | ---: |
| R6 candidate alone | 8,008 | 2 | 18 |
| R6 plus two historical checks on R93 | 8,010 | 0 | 18 |

Two checks compare source bytes with historical records. R6 differed at 5 of 2,724 entries in U01 and 15 of 2,911 in R92. Both checks passed on R93. The table retains each R6 failure alongside its historical result.

Of the earlier 92 cases, 63 passed natively and 11 passed in a guest environment. The remaining 18 have no selected result in this snapshot. They comprise one D18 check, one S8E check and 16 R83 checks. The total of 8,028 includes 8 asset controls and 5 stack controls outside the 92. Two preliminary host skips were excluded from the count.

## Reading and checking the snapshot

Each row has a display name and the SHA-256 digest of its original frozen identity encoded as UTF-8 without a line ending. Parameter values are replaced by one-based case numbers in sorted identity order within each function. One resource-grant test name is shortened. The receipt digest identifies the selected evidence file and can repeat across a batch. Only the two historical comparisons have a separate R6 comparison digest. Pending rows have no selected source or receipt.

Run `python3 -I -B check.py` from this directory. The standard-library checker verifies both file digests, unique identities, case numbering, source selection and counts. It performs no solver runs. Verification of the underlying receipts requires the original records, which are outside this snapshot.

## Separate checks

The summary records 227 focused passes, eight recomputed outputs and six verified journal generations. B16 used 5,832 cells each for MPFR at 256 bits and decimal arithmetic at 48 digits. The compiled binary and reported numerical fields matched their archived counterparts. These checks add no identities to the table. Independent acceptance remains at 0 of 74 review tasks.
