"""One-fault controls for the corrected D24 witnesses. Run via history.regenerate."""
from contextlib import contextmanager
import json
from pathlib import Path
import sys

import history


@contextmanager
def changed(path, replacement):
    """Temporarily mutate a regular file in this worker's disposable copy."""
    original = path.read_bytes()
    if original == replacement or path.resolve() != path or path.stat().st_nlink != 1:
        raise ValueError(f"Invalid control input {path}")
    try:
        path.write_bytes(replacement)
        yield
    finally:
        path.write_bytes(original)


def run():
    stage = Path.cwd()
    history._check(stage)
    sys.path.insert(0, str(stage))
    from ffbbp import d24bi_positive_path_audit as bi
    from ffbbp import d24bj_survivor_origin_audit as bj
    from ffbbp import d24bm_executable_rounding_audit as bm
    from tools import verify_d24bi_independent as vi
    from tools import verify_d24bj_independent as vj
    from tools import verify_d24bm_independent as vm
    from tools import verify_d24bn_issued_context as vn

    reasons = {}

    def expect(name, exc, reason, check, *args):
        try:
            check(*args)
        except exc as error:
            if str(error) != reason:
                raise ValueError(f"Wrong refusal for {name}: {error}") from error
            reasons[name] = str(error)
        else:
            raise ValueError(f"Accepted invalid {name}")

    for case in history.CASES:
        # Positive controls run in the same process, before any mutation.
        bi.certified_positive_path(stage, case, 0, 0, 0, 0)
        bj.source_inputs(stage, case)
        bm.source_evidence(stage, case)
        key = case[:3] + "/"
        extent = stage / history.EXTENT
        with changed(extent, extent.read_bytes() + b"\n"):
            expect(key + "BI-owner", bi.Refusal, "original source function mutated",
                   bi.certified_positive_path, stage, case, 0, 0, 0, 0)
            expect(key + "BJ-owner", bj.Refusal, "source function mutated",
                   bj.source_inputs, stage, case)
        parent = stage / history._cert("j", case)
        with changed(parent, parent.read_bytes() + b" "):
            expect(key + "BM-ancestor", bm.Refusal, "unfrozen ancestor source/certificate",
                   bm.source_evidence, stage, case)
            expect(key + "BM-independent-ancestor", vm.Refusal, "independent inherited certificate identity changed",
                   vm.review, stage, case, stage / history.DIRECTORIES["m"])

        # Keep the C06 primer available when reviewing a mutated C08. A
        # missing primer or a cold cache must never satisfy these controls.
        reviewers = {
            "i": (vi.review, vi.Reject, "source file commitment mismatch"),
            "j": (vj.inspect, vj.Reject, "mutated source file ffbbp/d24bi_positive_path_audit.py"),
            "m": (vm.review, vm.Refusal, "mismatched parent proof"),
            "n": (vn.check_one, vn.Reject, "source instruction owner bytes replaced or claim forged"),
        }
        for step, (review, error, cause) in reviewers.items():
            path = stage / history._cert(step, case)
            args = (stage, case, path.parent) if step == "m" else (stage, path.parent, case)
            review(*args)
            name = key + "B" + step.upper()
            stale = (history.ARCHIVE / history._cert(step, case)).read_bytes()
            with changed(path, stale):
                expect(name + "-stale", error, cause, review, *args)

            def mutate(label, field, value, reason):
                candidate = json.loads(path.read_bytes())
                obj = candidate
                for item in field[:-1]:
                    obj = obj[item]
                if obj[field[-1]] == value:
                    raise ValueError(f"Vacuous control {label}")
                obj[field[-1]] = value
                with changed(path, json.dumps(candidate, sort_keys=True, indent=2).encode() + b"\n"):
                    expect(name + "-" + label, error, reason, review, *args)

            if step == "i":
                mutate("density", ("paths", 0, "total_path_pointwise_density"), ["0", "0"],
                       "independent pointwise result outside producer enclosure")
            elif step == "j":
                mutate("density", ("survivor_point_paths", 0, "positive_survivor_density"), ["0", "0"],
                       "independent survivor density escapes source enclosure")
            elif step == "m":
                mutate("error", ("local_original_survivor_paths", 0,
                                 "original_source_binary64_minus_exact_target_abs_max"), "0",
                       "altered rational arithmetic or native output")
            elif step == "n":
                mutate("probes", ("math_log_log1p_lgamma_native_argument_probes",), [],
                       "missing source math probes")
                mutate("scope", ("separate_synthetic_two_mark_conditional", 0, "likelihood_type"),
                       "original", "history authority forged")
                mutate("claim", ("new_count_TV_certificate",), True, "unauthorized upgraded claim")
    return reasons


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
