#!/usr/bin/env bash
# Run only on a fresh reviewer host with ample space, Git, Python 3.10+ and Lean 4.35.0.
set -euo pipefail
if [[ $# != 1 || -e "$1" || -L "$1" ]]; then
    echo "Expected one new output directory" >&2
    exit 2
fi
kit=$(cd "$(dirname "$0")" && pwd)
python3 -I -B "$kit/check_batch12_47.py" --prepare-native "$1" --python
work=$(cd "$1" && pwd)
export LAKE_NO_CACHE=true LAKE_ARTIFACT_CACHE=false LAKE_RESTORE_ARTIFACTS=false LAKE_CACHE_DIR=''
export MATHLIB_NO_CACHE_ON_UPDATE=1
compiler() {
    lean --version | tee compiler.txt
    grep -F 'eb6cafb7290e8bd5f2937522d8d804f58f02bafc' compiler.txt
    lake --version | tee lake.txt
}
(
    cd "$work/strict"
    compiler
    # This diagnostic needs an import outside the strict library's own import graph.
    lake --no-cache build Mathlib.Data.Nat.Basic 2>&1 | tee diagnostic-build.log
    lake env lean verification/diagnostics/BATCH12_25_INT_PRIMITIVE_AUDIT.lean > int-primitive-audit.log 2>&1
    lake --no-cache build FFBBP 2>&1 | tee build.log
    lake env lean verification/diagnostics/BATCH12_27_FIXED_EVENT_AXIOM_AUDIT.lean > fixed-event-primitive-audit.log 2>&1
    cmp verification/evidence/BATCH12_45A_EXPECTED_AXIOMS.txt verification/evidence/BATCH12_45A_OBSERVED_AXIOMS.txt
    lake env lean -DwarningAsError=true verification/diagnostics/FiniteEvidenceExamples.lean
    lake env lean -DwarningAsError=true FFBBP.lean > lean-smoke.log 2>&1
    lake env lean verification/diagnostics/BATCH12_36_ENVIRONMENT_AUDIT.lean > environment-audit.log 2>&1
    cat verification/evidence/FINITE_EVIDENCE_STRICT.txt \
        verification/evidence/BATCH12_45A_OBSERVED_AXIOMS.txt > integrated-extension-report.txt
)
(
    cd "$work/analytical"
    compiler
    sources=(verification/analytical/*.lean verification/analytical-residual/Batch12_45{B,C,D,E}.lean)
    mapfile -t modules < <(awk '$1 == "import" && $2 ~ /^Mathlib\./ {print $2}' "${sources[@]}" | sort -u)
    [[ "${#modules[@]}" -gt 0 ]]
    lake --no-cache build "${modules[@]}" 2>&1 | tee build.log
    mkdir analytical-logs
    for source in verification/analytical/*.lean; do
        lake env lean -DwarningAsError=true "$source" > "analytical-logs/$(basename "$source" .lean).log" 2>&1
    done
    for role in B C D E; do
        lake env lean -DwarningAsError=true "verification/analytical-residual/Batch12_45$role.lean" \
            > "batch12-45${role,,}-lean.log" 2>&1
    done
)
python3 -I -B "$kit/check_batch12_47.py" --compare-native "$work" | tee "$work/comparison.json"
