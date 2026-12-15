"""Reproduce the exact 135-cell fixed-scan design. Requires the source checkout.

Use the installed wheel by default or --source for the materialized package root.
The protocol JSON belongs beside this script.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
import json
import os
from pathlib import Path
import runpy
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def point(pair):
    low, high = map(F, pair)
    require(low == high, "interval should be exact")
    return low


def endpoints(distribution):
    early = sum((v for k, v in distribution.items() if k[0] == "early"), F(0))
    pair = sum((v for k, v in distribution.items() if k[1][-1] == "pair"), F(0))
    return early, pair


def run(repo):
    from ffbbp import dev61_bounds as api
    os.environ["FFBBP_DEV61_SOURCE"] = str(Path(api.__file__).resolve().parents[1])
    plan = json.loads(Path(__file__).with_name("paper_clock_protocol.json").read_text())
    fixture = runpy.run_path(str(repo / plan["fixture"]))
    origins, widths = plan["association_width"], plan["beam_width"]
    regressions = {
        (1, 1024): (16, F(4540805, 13860297)), (2, 1024): (51, F(579955, 4620099)),
        (16, 5): (5, F(503233, 1540033)), (16, 1024): (107, F(0)),
    }
    print(*plan["tsv"], "signed_early", "signed_pair", sep="\t")
    count = failures = 0
    for detection, clutter in product(plan["detection"], plan["clutter_count"]):
        request = fixture["case"]()
        for scan in request["scans"]:
            for table in scan["models"].values():
                for row in table.values():
                    row["clutter_count"] = list(plan["clutter_count"][clutter])
                    for obj in row["objects"]:
                        if detection != "original":
                            obj["detection"] = detection
        masses = fixture["oracle"](request)
        z = sum(masses.values())
        p = {key: v / z for key, v in masses.items() if v}
        early, pair = endpoints(p)
        original = detection == clutter == "original"
        require(len(p) == 107, "support changed")
        if original:
            require(z == F(1540033,388800000) and early == F(355646,1540033), "anchor")
        losses = {}
        for k, b in product(origins, widths):
            index = (detection, clutter, k, b)
            count += 1
            try:
                rep = api.association_smoothing(request, association_width=k, beam_width=b)
            except api.CertificationRefusal as exc:
                print(*index, "refused " + str(exc), len(p), "", z, early, pair,
                      *([""] * 8), sep="\t")
                failures += 1
                continue
            require(z == point(rep["evidence_interval"]) == F(rep["nominal_evidence"]), index)
            q = {fixture["path_key"](row): F(row["approximate_probability"]) for row in rep["paths"]}
            require(len(q) == len(rep["paths"]) and q.keys() <= p.keys() and sum(q.values()) == 1, index)
            retained = sum(p[x] for x in q)
            require(all(q[x]*retained == p[x] for x in q), index)
            require(all(point(row["target_probability_interval"]) == p[fixture["path_key"](row)]
                        for row in rep["paths"]), index)
            tv = sum(abs(v - q.get(x, 0)) for x, v in p.items()) / 2
            omission = point(rep["omitted_association_probability_interval"])
            require(tv == 1-retained == point(rep["omitted_target_probability_interval"])
                    == F(rep["joint_tv_upper"]) and 0 <= omission <= tv, index)
            qearly, qpair = endpoints(q)
            schedule = next(c for c in rep["clocks"] if c["name"] == "early")
            require(point(schedule["target_probability_interval"]) == early
                    and F(schedule["approximate_probability"]) == qearly, index)
            terminal = rep["smoothing"][-1]
            t = next(i for i,s in enumerate(terminal["states"]) if s["label"] == "pair")
            require(point(terminal["target_intervals"][t]) == pair
                    and F(terminal["approximate_law"][t]) == qpair, index)
            e1, e2 = abs(early-qearly), abs(pair-qpair)
            require(max(e1,e2) <= tv, index)
            if b == max(widths):
                require(omission == tv and (k < max(origins) or tv == 0), index)
            if original and (k,b) in regressions:
                require(regressions[k,b] == (len(q),tv), index)
            require(all(tv <= v for (i,j), v in losses.items() if i <= k and j <= b), index)
            losses[k,b] = tv
            print(*index, "ok", len(p), len(q), z, early, pair, omission, tv, e1, e2,
                  rep["work"], rep["input_sha256"], qearly-early, qpair-pair, sep="\t")
    require(count == plan["comparisons"] and not failures, (count, failures))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    if args.source:
        sys.path.insert(0,str(args.source.resolve()))
    run(args.repo.resolve())
