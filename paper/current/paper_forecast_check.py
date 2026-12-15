"""Recompute both six-model studies from the wheel, then cross-check key statistics.

The pinned digest covers the finite subtree of runtime/records/science_receipt.json.
Only the optional --repo argument reads this checkout. Decimal columns are rounded.
"""
from argparse import ArgumentParser
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from ffbbp import advance_science as api


PIN = "cd21ee48f08b8b1ec6bea39053951ec13412495f5aee3ae8a735ea88b10b9472"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def canonical(result):
    return json.dumps(result, sort_keys=True, separators=(",", ":"), default=str).encode()


def emit(mode, label, value, shift="-"):
    x = F(value)
    dec = Decimal(x.numerator)/Decimal(x.denominator)
    print(mode, label, shift, f"{dec:.12f}", sha256(str(x).encode()).hexdigest(), sep="\t")


def words(model, world):
    # Reuse the physical input laws. Sum over the eight driver histories directly,
    # independently of the quotient and forward recursion in run_finite().
    initial, kernel = api.detailed_chain(model, world)
    def mark(detail):
        return None if detail is None else (detail.count("high"),detail.count("low"))
    def collapse(row):
        out = defaultdict(F)
        for (z,d),p in row.items():
            out[z,mark(d)] += p
        return out
    start, steps = collapse(initial), {}
    for (z,d),row in kernel.items():
        key = z,d is not None
        new = collapse(row)
        require(steps.setdefault(key,new) == new, "availability reduction")
    full, high = {}, defaultdict(F)
    symbols = [None] + [(i,j) for i in range(4) for j in range(4-i)]
    for x,y,t in product(symbols,repeat=3):
        mass = sum(start[a,x]*steps[a,x is not None][b,y]*steps[b,y is not None][c,t]
                   for a,b,c in product((0,1),repeat=3))
        full[x,y,t] = mass
        high[tuple(w[0] if w is not None else None for w in (x,y,t))] += mass
    require(sum(full.values()) == sum(high.values()) == 1, "word mass")
    return {"all_scores":full, "high_only":high}


def risks(law, high, feature, training_law):
    # Evaluate a fixed predictor by collapsing words to binary outcome counts.
    total, pos = defaultdict(F), defaultdict(F)
    hits, misses = defaultdict(F), defaultdict(F)
    for (x,y,t),p in law.items():
        k = feature((x,y))
        w = training_law[x,y,t]
        total[k] += w
        if t is not None and high(t) > 0:
            pos[k] += w
            hits[k] += p
        else:
            misses[k] += p
    return sum((hits[k]*(total[k]-pos[k])**2 + misses[k]*pos[k]**2)/total[k]**2
               for k in total)


def check(mode, report, laws):
    alt, null = laws["field"], laws["common_nuisance"]
    require(alt == laws["sensor"] and min(null.values()) > 0, "alias or support")
    require(report["class_decision_word_counts"] == {"ABSTAIN_THRESHOLD":len(alt)}, "decision")
    emit(mode, "word_count",len(alt))
    emit(mode, "abstentions",len(alt))
    # A likelihood-ratio cutoff gives the dual upper bound for a test at size 1/20.
    alpha = F(1,20)
    tail = F(0)
    for cutoff, p in sorted(((alt[w]/p,p) for w,p in null.items()),reverse=True):
        tail += p
        if tail >= alpha:
            break
    power = cutoff*alpha + sum(max(F(0), alt[w]-cutoff*p) for w,p in null.items())
    tv = sum(max(F(0),alt[w]-p) for w,p in null.items())
    for name,value in (("tv",tv),("optimal_randomized_power",power)):
        require(value == report["pairwise"]["field/common_nuisance"][name], name)
        emit(mode,name,value)
    emit(mode,"size",alpha)
    emit(mode,"likelihood_ratio_cutoff",cutoff)
    mix = {w:sum(api.PRIOR[m]*law[w] for m,law in laws.items()) for w in alt}
    ind = laws["independent"]
    hi = (lambda t:t[0]) if mode=="all_scores" else (lambda t:t)
    features = {"independent":lambda p:(), "matched_rate":lambda p:(),
                "availability":lambda p:tuple(t is not None for t in p),
                "high_only":lambda p:tuple(None if t is None else hi(t) for t in p),
                "complete":lambda p:p}
    forecast = report["forecast_controls"]
    by_shift = defaultdict(dict)
    for name,feature in features.items():
        train = ind if name=="independent" else mix
        x,y = (risks(law,hi,feature,train) for law in (mix,ind))
        for w in (F(0),F(1,4),F(1,2),F(3,4),F(1)):
            risk = (1-w)*x+w*y
            require(risk == forecast["shift_to_independent"][str(w)][name],(mode,name,w))
            by_shift[w][name] = risk
            emit(mode,"brier_"+name,risk,w)
    gain = {w:r["independent"]-r["complete"] for w,r in by_shift.items()}
    for w,g in gain.items():
        emit(mode,"independent_minus_complete",g,w)
    require(gain[0] > 0 > gain[1], "reversal")
    emit(mode,"risk_crossover_shift",gain[0]/(gain[0]-gain[1]))
    for name in ("matched_rate","availability","high_only"):
        share = (by_shift[0]["independent"]-by_shift[0][name])/gain[0]
        require(share == forecast["gain_share"][name],name)
        emit(mode,"gain_share_"+name,share,0)
    increment = by_shift[0]["availability"]-by_shift[0]["complete"]
    require(increment == forecast["additional_gain_from_marks"],"increment")
    emit(mode,"gain_beyond_availability",increment,0)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path)
    args = parser.parse_args()
    result = api.run_finite()
    require(sha256(canonical(result)).hexdigest()==PIN,"finite receipt mismatch")
    if args.repo:
        data = (args.repo/"runtime/records/science_receipt.json").read_bytes()
        require(canonical(json.loads(data)["finite"]) == canonical(result),"checkout mismatch")
    model = api.fixture()
    bank = {m:words(model,m) for m in api.WORLDS}
    print("interface","metric","shift_weight","rounded_value","fraction_sha256",sep="\t")
    for mode in ("all_scores","high_only"):
        check(mode,result[mode],{m:law[mode] for m,law in bank.items()})
