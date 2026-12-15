"""Exploratory sensitivity to complementary clock probabilities.

The nominal approximation is fixed at prior early-clock probability 1/3.
Each interval is evaluated by exact endpoint enumeration and the generic solver.
Use the same checkout and package arguments as paper_clock_check.py.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from pathlib import Path
import os
import runpy
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def run(repo):
    from ffbbp import dev61_bounds as api
    os.environ["FFBBP_DEV61_SOURCE"] = str(Path(api.__file__).resolve().parents[1])
    fixture = runpy.run_path(str(repo / "verification/dev61/tests/test_bounds.py"))
    nominal = fixture["case"]()
    early, late = nominal["clocks"]
    oracle = fixture["oracle"](nominal)
    intervals = [("1/3","1/3"), ("97/300","103/300"), ("1/4","5/12"),
                 ("0","2/3"), ("0","3/4"), ("0","1")]
    print("prior_lo","prior_hi","beam","status","true_floor","generic_floor",
          "max_tv","generic_ceiling","tv_at_lower","tv_at_upper","q_early",sep="\t")
    for width in (5,16,64,1024):
        base = api.association_smoothing(nominal,association_width=16,beam_width=width)
        def approx(report):
            return {fixture["path_key"](row):F(row["approximate_probability"])
                    for row in report["paths"]}
        q = approx(base)
        # Compute endpoint overlap from the nominal smoother alone.
        retained = {fixture["path_key"](row):F(row["target_probability_interval"][0])
                    for row in base["paths"]}
        clock_posterior = {row["name"]:F(row["target_probability_interval"][0])
                           for row in base["clocks"]}
        def endpoint(r):
            ratios = {"early":3*r, "late":F(3,2)*(1-r)}
            factor = sum(value*ratios[k] for k,value in clock_posterior.items())
            overlap = sum(min(q[k],v*ratios[k[0]]/factor) for k,v in retained.items())
            return F(base["nominal_evidence"])*factor, 1-overlap
        q_early = sum((v for k,v in q.items() if k[0]=="early"),F(0))
        for lo,hi in intervals:
            a,b = F(lo), F(hi)
            evidence, tv = [], []
            for r in (a,b,(a+b)/2):
                req = fixture["case"]()
                req["clocks"][0]["probability"] = str(r)
                req["clocks"][1]["probability"] = str(1-r)
                mass = fixture["oracle"](req)
                require(mass=={k: v*(r*3 if k[0]=="early" else (1-r)*F(3,2))
                               for k,v in oracle.items() if (r if k[0]=="early" else 1-r)}, "clock affine masses")
                z = sum(mass.values())
                require(z>0, "positive evidence across the closed segment")
                evidence.append(z)
                tv.append(sum(abs(mass.get(k,0)/z - q.get(k,0)) for k in q.keys() | mass.keys()) / 2)
                require(endpoint(r) == (z,tv[-1]), "retained overlap and full reference")
            require(tv[2] <= max(tv[:2]), "endpoint envelope")
            if a == 0:
                require(tv[0] >= q_early, "late endpoint")
            if b == 1:
                require(tv[1] >= 1-q_early, "early endpoint")
            if width == 1024:
                for r, dist, z in zip((a,b,(a+b)/2),tv,evidence):
                    early_mass = sum(v for k,v in oracle.items() if k[0]=="early") * r*3
                    require(dist == abs(q_early - early_mass/z), "unpruned clock identity")
            req = fixture["case"]()
            req["clocks"][0]["probability"] = fixture["uncertain"](lo,early["probability"],hi)
            req["clocks"][1]["probability"] = fixture["uncertain"](str(1-b),late["probability"],str(1-a))
            try:
                report = api.association_smoothing(req,association_width=16,beam_width=width)
            except api.CertificationRefusal as exc:
                require("no positive evidence floor" in str(exc) and (a,b)==(0,1),
                        "unexpected refusal")
                status, floor, ceiling = "refused_zero_box_floor", "-", "-"
            else:
                floor, ceiling = F(report["evidence_interval"][0]), F(report["joint_tv_upper"])
                require(0 < floor <= min(evidence) and max(tv) <= ceiling <= 1, "cover")
                require(approx(report)==q, "nominal posterior changed")
                status = "saturated" if ceiling == 1 else "bounded"
            print(lo,hi,width,status,min(evidence),floor,max(tv),ceiling,*tv[:2],q_early,sep="\t")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path)
    parser.add_argument("--repo",type=Path,default=Path.cwd())
    args = parser.parse_args()
    if args.source:
        sys.path.insert(0,str(args.source.resolve()))
    run(args.repo.resolve())
