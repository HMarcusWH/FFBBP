# Reissue and verify the seven numerical certificates

From a clean checkout, use the Linux x86-64 replay environment with CPython 3.12.16, glibc 2.41, MPFR 4.2.2 and the dependencies in `runtime/requirements-replay.txt`. Generation also supports the 3.13.5 witness format. Keep each interpreter's observations separate. A fresh run needs no network or private input files.

```bash
work=$(mktemp -d)
runner=verification/dev61/certificates/replay.py
python -I -B verification/dev61/certificates/test_replay.py -v
python -I -B "$runner" --edition --out "$work/observations"
python -I -B "$runner" --edition --check "$work/observations" --stage "$work/source"
```

The first replay command executes seven producers and seven independent arithmetic checkers, followed by the original 175 tests. The second reconstructs the receipt from saved bytes. Omit `--stage` for verification alone. For a separate diagnostic against the canonical 1,693-file baseline, omit `--edition` from **both** commands and select a fresh output directory.

## What the receipt establishes

1. The archived verifier receives the 1,690 inputs from its own source manifest. All three later additions are then restored and verified. With `--edition`, the runner builds the locked DEV61 source and checks the numerical inputs and test modules before applying any derived files.
2. Numerical code changes are limited to SHA-256 literal substitutions derived from the preceding files. Each fresh certificate and review must match an independent projection of the frozen DEV57 witness. For Python 3.12.16 that projection updates four interpreter labels, five dependent digests in the certificates and the corresponding review bindings. All other fields must match exactly.
3. All 175 test identities must pass, including the 35 historical counterparts. The 52 specific rejection checks include the N17 parent and source digest mutations. An earlier source or ABI refusal fails the campaign even when pytest reports a pass. The entire recorded refusal trace is compared with the historical observation.
4. The output retains 24 derived files under `overlay/`, the process logs, reviews, JUnit data, refusal trace and `receipt.json`. The optional staged tree has the digest in `staged_sha256`. Use this tree for the separate numerical counterpart run and retain the original ledger unchanged.

The inputs remain tied to the finite Q2 calculations. N23 still uses the archived N21 and N22 premises. The resulting evidence gives zero additional historical passes and grants no independent scientific acceptance.
