# E3 continuous Gaussian multi-sensor examples

The fixtures use synthetic point targets and assume conditional sensor independence.
The source digests identify the fixtures. They do not authenticate sensors or
third parties. The original E3 Gaussian multisensor milestone described four
runs. The commands below reproduce those calculations from this public checkout.

Start in the repository root with the [runtime dependencies](../../../README.md)
installed in your active Python environment. Run the block in Bash. Each run
writes to a fresh temporary directory outside the checkout.

```bash
cd runtime/source
work="$(mktemp -d)"
data=examples/e3_gaussian

python3 -B -m ffbbp gaussian-epoch-reference \
  --model "$data/model.json" --epochs-json "$data/epochs.json" \
  --field-path "$data/field_path.json" --verify-three-way \
  --out "$work/conditional.json"

python3 -B -m ffbbp gaussian-epoch-reference \
  --model "$data/model.json" --epochs-json "$data/epochs.json" \
  --integrate-finite-field --verify-three-way \
  --out "$work/marginal.json"

python3 -B -m ffbbp gaussian-epoch-replay \
  --model "$data/model.json" --field-path "$data/field_path.json" \
  --windows-json "$data/windows.json" --arrivals-json "$data/out_of_sequence_arrivals.json" \
  --checkpoint "$work/checkpoint.json" --out "$work/replay.json"

python3 -B -m ffbbp gaussian-epoch-clock-mixture \
  --model "$data/model.json" --field-path "$data/field_path.json" \
  --hypotheses-json "$data/clock_joint_hypotheses.json" --out "$work/clock.json"
```

In the first two outputs, inspect `independent_references` for log evidence
from A, B and PMBM. The first calculation fixes a field path. The second
averages over finite field paths. Compare algorithms within each file.

The replay handles late arrivals by reanalyzing the full horizon. Its checkpoint
must be fresh unless you explicitly request `--resume`. The clock mixture
integrates two joint epoch assignments for an event whose clock interval spans
two epochs. The fixture supplies prior probabilities 0.3 and 0.7 independently
of the observed marks.
