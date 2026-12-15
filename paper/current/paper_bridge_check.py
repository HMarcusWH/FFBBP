"""Cross-check the shared-amplitude example through both FFBBP solvers.

Run with the corrected package installed. All comparisons use rational arithmetic.
The optional --source argument selects an explicitly staged FFBBP source tree.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from math import comb
from pathlib import Path
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def evidence(n):
    return F(3 ** (n+1) - 1, 2 * (n+1) * 4**n)


def trunk_tv(n,b):
    # Keep every ordering with at most b clutter labels.
    return F(3**(n-b) - 1, 3**(n+1) - 1)


def path_tv(n,width):
    # Each entry represents a class of equally likely ordered paths.
    groups = sorted(((F(3**k, comb(n,k)), comb(n,k)) for k in range(n+1)),
                    reverse=True)
    total = sum(v * size for v, size in groups)
    kept = F(0)
    for v, size in groups:
        take = min(width, size)
        kept += v * take
        width -= take
    return 1 - kept / total


def moments(n):
    # Expand P(+ | theta)^n in ascending powers.
    from ffbbp.dev59_certified_inference import ADAPTIVE_SCHEMA
    from ffbbp.dev60_performance import polynomial_moments
    report = polynomial_moments({
        "schema": ADAPTIVE_SCHEMA, "domain": [0,1],
        "target": {"model":"shared-amplitude", "observation":"all-positive"},
        "density": [1],
        "likelihood": [str(F(comb(n,k) * 2**k, 4**n)) for k in range(n+1)],
        "observables": [{"name": "amplitude", "coefficients": [0, 1]}],
        "strategy": "uniform",
        "budget": {"max_cells": 1, "max_evaluations": 1, "max_depth": 0,
                   "initial_precision_bits": 16, "max_precision_bits": 16,
                   "bisection_steps": 8, "tolerance": "1/10000"},
    })
    require(report["certificate_valid"] and report["tolerance_met"], "enclosure status")
    require(F(report["evidence"]) == evidence(n), "Bernstein evidence")
    row, = report["results"]
    mean = sum((k+1) * 3**k for k in range(n+1)) * F(2,(n+2)*(3**(n+1)-1))
    require(F(row["exact"]) == mean, "Bernstein mean")
    lo, hi = map(F, row["posterior"])
    require(lo <= mean <= hi, "Bernstein enclosure")
    return mean


def finite_request(marks):
    from ffbbp import dev61_bounds as api
    # The physical emitter stays present. Its current opportunity is assigned
    # to the object or to clutter according to the collapsed Beta prior.
    initial = {"label":"start","cardinality":1}
    request = {"schema":api.SCHEMA, "scans":[],
               "clocks":[{"name":"fixed","probability":1,"acquisitions":{}}],
               "history":{"schema":api.ref.HISTORY_SCHEMA,
                          "states":[initial], "epochs":[], "precision_bits":80,
                          "target":{"model":"shared-amplitude","history":"ordered-origins"},
                          "initial":{"target_lower":[1],"target_upper":[1],
                                     "approximate_weights":[1]}}}
    previous = [(0,"start")]
    for i,mark in enumerate(marks,1):
        name = f"t{i}"
        labels = [(j,"C") for j in range(i)] + [(j+1,"O") for j in range(i)]
        states = [{"label":f"{k}{label}", "cardinality":1} for k,label in labels]
        kernel = []
        for k,_ in previous:
            p = F(k+1, i+1)
            kernel.append([str(p if pair == (k+1,"O") else
                               1-p if pair == (k,"C") else 0) for pair in labels])
        request["history"]["epochs"].append({
            "name":name,
            "transition":{"states":states, "target_kernel":kernel,
                          "approximate_kernel":kernel},
            "observation":{"kind":"missing"},"prune":None,"events":[]})
        models = {}
        for state in states:
            obj = int(state["label"].endswith("O"))
            models[state["label"]] = {
                "clutter_count":[obj,1-obj], "clutter_mark":["3/4","1/4"],
                "objects":[{"id":"u","detection":obj,"mark":["1/4","3/4"]}]}
        request["scans"].append({"id":name,"sensor":"A","marks":[mark],
                                 "alphabet":2,"arrival":i,"models":{name:models}})
        request["clocks"][0]["acquisitions"][name] = name
        previous = labels
    return request


def run():
    from ffbbp import dev61_bounds as api
    print("n\tevidence\tmean\twidth\tpaths_kept\tTV_paths\tTV_groups\twork")
    for n in (1,2,4,8,12,16,24,32):
        m = moments(n) if n <= 16 else "-"
        b = min(3,n)
        tv = trunk_tv(n,b)
        require(tv < F(1,3**(b+1)), "uniform tail bound")
        request = finite_request([1]*n)
        for width in (1,4,16):
            rep = api.association_smoothing(request,association_width=1,beam_width=width)
            require(F(rep["nominal_evidence"]) == evidence(n), "finite evidence")
            q = F(rep["joint_tv_upper"])
            require(q == path_tv(n,width), "finite path loss")
            require(q == F(rep["omitted_target_probability_interval"][0]), "omission")
            require(rep["omitted_association_probability_interval"]==["0","0"],
                    "forced assignment given the state")
            target = rep["smoothing"][-1]
            counts = [F(0)] * (n+1)
            for x, interval in zip(target["states"],target["target_intervals"]):
                lo,hi = map(F,interval)
                require(lo == hi,"count endpoint")
                counts[int(x["label"][:-1])] += lo
            require(counts == [F(2 * 3**k,3**(n+1)-1) for k in range(n+1)], "count law")
            require(sum(counts[:n-b]) == tv, "count loss")
            print(n,evidence(n),m,width,len(rep["paths"]),q,tv,rep["work"],sep="\t")
    require(trunk_tv(2,1)==F(1,13), "two-channel truncation")
    # Mixed signs break uniformity within count classes.
    mixed = api.association_smoothing(finite_request([1,0]),association_width=1,beam_width=4)
    prob = {"".join(y[-1] for y in row["labels"][1:]):F(row["approximate_probability"])
            for row in mixed["paths"]}
    expected = {"OO":F(3,11),"CC":F(3,11),"OC":F(9,22),"CO":F(1,22)}
    require(F(mixed["nominal_evidence"])==F(11,48) and prob==expected,"mixed marks")
    require(abs(prob["OC"]-prob["CO"])/2==F(2,11), "false exchangeability loss")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    if args.source:
        sys.path.insert(0,str(args.source.resolve()))
    run()
