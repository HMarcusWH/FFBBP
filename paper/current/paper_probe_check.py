"""One-epoch separation and two-point absolute-error risk under fixed masks."""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def direct(world, mask):
    """Emit the complete four-bit vector, then marginalize unavailable outputs."""
    from collections import defaultdict
    from math import prod
    law = defaultdict(F)
    for u in (0,1):
        for x1,x2 in product((0,1), repeat=2):
            prior = F(1,8) if world=="B" else F(int(x1==x2==u),2)
            if not prior:
                continue
            base = F(1+2*u,4)
            load = F(1,8) if world=="B" else F(0)
            rates = (base + load*(2*x1-1), base + load*(2*x2-1),
                     F(1+2*x1,4), F(1+2*x2,4))
            for word in product((0,1), repeat=4):
                obs = tuple(bit if seen else None for bit,seen in zip(word,mask))
                law[obs] += prior * prod(p if bit else 1-p for p,bit in zip(rates,word))
    return dict(law)


def run():
    from ffbbp.e7_s7_automaton import (
        binary_symbols, equivalence_exact, exact_one_epoch_tv, probability_forward)
    from ffbbp.e7_s7_causal_counterexample import construct_worlds
    restricted = construct_worlds(False)
    same = equivalence_exact(*restricted)
    require(same["status"] == "EXACT_EQUALITY" and same["reachable_span_rank"] == 2
            and same["tested_products"] == 18, "restricted span")
    limited = equivalence_exact(*restricted, max_symbol_products=17)
    require(limited["status"] == "RESOURCE_EXHAUSTED", "cap is inconclusive")
    a,b = construct_worlds(True)
    print("Y1Y2Z1Z2\tTV\toptimal_equal_prior_error\tphysical_agreement_Bayes_absolute_risk")
    for mask in product((False, True), repeat=4):
        code = "".join(str(int(bit)) for bit in mask)
        support = tuple(binary_symbols(4,(mask,)))
        pairs = [(probability_forward(a,(y,)),probability_forward(b,(y,))) for y in support]
        for i,world in enumerate(("A","B")):
            require(dict(zip(support,(pair[i] for pair in pairs))) == direct(world,mask),
                    "direct enumeration " + code + " " + world)
        require(sum(x for x,_ in pairs) == sum(y for _,y in pairs) == 1, code)
        tv = exact_one_epoch_tv(a,b,mask)
        error = sum(min(x,y) for x,y in pairs)/2
        risk = sum(min(F(1,2)*x,F(1,2)*y) for x,y in pairs)/2
        require(error == (1-tv)/2 and risk == (1-tv)/4, code)
        print(code,tv,error,risk,sep="\t")
    event = ((None,None,0,0),)
    require(probability_forward(a,event) == F(5,16)
            and probability_forward(b,event) == F(1,4), "probe event")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    if args.source:
        sys.path.insert(0,str(args.source.resolve()))
    run()
