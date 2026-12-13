#!/usr/bin/env bash
# Offline verification of the frozen mathematical histories from a full clone.
set -euo pipefail
if [[ $# != 0 ]]; then
    echo "Usage: bash verification/diagnostics/verify_mathematics.sh" >&2
    exit 2
fi
kit=$(cd "$(dirname "$0")" && pwd)
cd "$kit/../.."
if [[ $(git rev-parse --is-shallow-repository) != false ]]; then
    echo "A full Git history is required. Fetch main and review/analytical-evidence with --unshallow." >&2
    exit 1
fi
if ! git cat-file -e '266e63fba4c32ea33d66b65f38299153a802cd54^{tree}' 2>/dev/null; then
    echo "Missing analytical history. Run git fetch origin review/analytical-evidence." >&2
    exit 1
fi
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
bash -n "$kit/replay_batch12_47.sh"
# The historical commit predates the checkout rules in .gitattributes.
git -c core.autocrlf=false --no-replace-objects archive --format=zip -o "$work/strict.zip" 5bc31d47b95be6350804ead655ca6bb9ccb3dc5f
args=(--python --source-zip "$work/strict.zip" --review-sheet "$work/review.json")
if [[ -n ${FFBBP_ARCHIVES:-} ]]; then
    args+=(--archives "$FFBBP_ARCHIVES")
fi
python3 -I -B "$kit/check_batch12_47.py" "${args[@]}"
python3 -I -B "$kit/test_batch12_47.py" -v
