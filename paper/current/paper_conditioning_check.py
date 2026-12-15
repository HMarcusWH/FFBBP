"""Reproduce the two conditioning witnesses and distinguish four evidence conditions."""
from argparse import ArgumentParser
from fractions import Fraction as F
import os
from pathlib import Path
import runpy

from ffbbp import dev61_bounds as solver
from ffbbp.dev54_finite_bounds import normalize, total_variation, UnresolvedEvidence


def require(x):
    if not x:
        raise AssertionError("conditioning comparison")


def witness(name, p, q, likelihood):
    p, q = normalize(p), normalize(q)
    before = total_variation(p,q)
    z = []
    for scale in [F(1), F(1,10**40), F(10**40)]:
        weights = [[w*scale*r for w,r in zip(v,likelihood,strict=True)] for v in (p,q)]
        a, b = [normalize(row) for row in weights]
        after = total_variation(a,b)
        require((before,after)==(F(1,1000),F(1,2)))
        z.append((a,b))
        print(name,scale,sum(weights[0]),sum(weights[1]),before,after,after/before,sep="\t")
    require(z[0]==z[1]==z[2])


def checks(repo):
    os.environ["FFBBP_DEV61_SOURCE"]=str(Path(solver.__file__).resolve().parents[1])
    bounds=runpy.run_path(str(repo/'verification/dev61/tests/test_bounds.py'))
    impossible=bounds['case']()
    impossible['scans'][0]['marks']=[0]*5
    require(not any(bounds['oracle'](impossible).values()))
    try:
        solver.association_smoothing(impossible)
    except solver.CertificationRefusal as exc:
        require("positive evidence" in str(exc))
    else:
        raise AssertionError("accepted impossible scan")
    try:
        normalize([0,0])
    except UnresolvedEvidence:
        pass
    else:
        raise AssertionError("normalized zero mass")
    for test in ('test_nominal_zero_branch_still_in_upper_mass','test_long_history_and_digest'):
        cls,=[obj for obj in bounds.values() if isinstance(obj,type) and hasattr(obj,test)]
        getattr(cls(test),test)()
    rare=runpy.run_path(str(repo/'verification/maintenance/tests/test_tracking_rare_events.py'))
    for gaussian in [True,False]:
        rare['test_certain_survival_and_empty_second_scan_force_clutter'](gaussian)
        rare['test_structural_zero_is_still_impossible'](gaussian)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--repo',type=Path,default=Path.cwd())
    checks(parser.parse_args().repo.resolve())
    print('case','scale','evidence_p','evidence_q','prior_tv','posterior_tv','amplification',sep='\t')
    witness('paper_three_states',[1,1,998],[0,1,999],[1,1,0])
    witness('positive_likelihoods',[1,999],[0,1000],[999,1])
