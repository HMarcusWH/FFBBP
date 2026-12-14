"""Join DEV58-scoped evidence without turning earlier observations into reruns."""
from __future__ import annotations

import argparse
import importlib.util
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev58_source as source
import dev58_native as native
from dev55_recovery import require


def reconcile(guests=None, host_reports=None):
    context = source.check_current()
    native_report = json.loads(native.SAVED.read_bytes())
    native_scope = native.validate(native_report)
    old_raw = (HERE.parent / "evidence/DEV57_REGRESSION.json").read_bytes()
    # This file is historical local evidence (7,960 distinct passes), not a new
    # DEV58 campaign. Hosted DEV57 raised its own observed count to 7,978.
    old = json.loads(old_raw)
    require(old["source_sha256"] == source.BASE_MAP_SHA, "wrong parent regression source")
    result = {
        "schema": "FFBBP_DEV58_SCOPED_EVIDENCE_V1", **context,
        "native_current_research_profile": native_scope,
        "historical_regression": {
            "commit": source.BASE_COMMIT, "source_sha256": source.BASE_MAP_SHA,
            "receipt_sha256": source.sweep.sha(old_raw),
            "reexecuted_by_this_reconciliation": False,
            "frozen_original_identities": 8028,
            "full_original_suite_passed": False,
        },
        "new_derived_tests_counted_as_original_passes": 0,
        "guest_current_source_status": "NOT_SUPPLIED",
        "host_current_source_status": "NOT_SUPPLIED",
        "full_original_suite_rerun_in_dev58": False,
        "independent_acceptances": 0, "release_authorized": False,
    }
    if guests is not None:
        spec = importlib.util.spec_from_file_location("dev58_guest_verifier", source.ROOT / "ci18/verify.py")
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        guest = checker.aggregate(guests, source.SOURCE)
        require(guest["passed"] and guest["identities"] == 18, "strict guest evidence incomplete")
        result.update(guest_current_source_status="18_ORIGINAL_IDENTITIES_PASSED", current_guests=guest)
    if host_reports:
        import dev58_host
        # Reconstruct each observation using its actual raw process and JUnit
        # files. The host runner owns its independent pass/nonpass accounting.
        with redirect_stdout(io.StringIO()) as buffer:
            status = dev58_host.combine(host_reports, False)
        require(status == 0, "host evidence reconstruction failed")
        host = json.loads(buffer.getvalue())
        result.update(host_current_source_status="OBSERVED", current_host=host)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guests", type=Path)
    parser.add_argument("--hosts", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps(reconcile(args.guests, args.hosts), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
