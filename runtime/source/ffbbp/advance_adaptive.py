"""Optional adaptive B16 integration, scoped to the pinned three-scan example.

All evaluated boxes count against the budget, including discarded parents.
The fixed-grid historical receipts are read-only and retain their own status.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, localcontext
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path
import re
import tempfile

from . import advance_precision as fixed
from .advance_precision import require

BASE = 18 ** 3
CAP = 12_000
BATCH = 256

# Keep the original translation unit intact. A fresh executable consumes exact
# binary64 box edges in hex. Each line contains a contribution, conditional
# variances and proposed cuts. Cuts and priorities have no role in rounding.
_KERNEL = r"""
#define main fixed_main
#include "mpfr_b16.cpp"
#undef main
#include <fstream>
#include <map>
int main(int argc, char **argv) {
  if(argc != 2 || std::string(mpfr_get_version()) != "4.2.2") return 2;
  Prm p;
  if(std::string(argv[1])=="--fingerprint"){ model_fingerprint(p); return 0; }
  std::ifstream in(argv[1]);
  int count;
  if(!(in >> count) || count<=0 || count>12000) return 3;
  std::map<std::pair<double,double>, Cell> cache;
  for(int n=0; n<count; ++n){
    std::array<Cell,3> a{};
    for(auto &axis : a){
      std::string x,y;
      if(!(in >> x >> y)) return 4;
      char *end;
      double lo=std::strtod(x.c_str(),&end);
      if(*end || !std::isfinite(lo)) return 5;
      double hi=std::strtod(y.c_str(),&end);
      if(*end || !(lo>=-8 && lo<hi && hi<=8)) return 6;
      auto k=std::make_pair(lo,hi);
      if(!cache.count(k)) cache.emplace(k,cell(lo,hi));
      axis=cache.at(k);
    }
    auto v=contribution(p,a);
    std::cout << "[" << jsoninterval(v.ev);
    for(const auto &moment:v.moments) std::cout << "," << jsoninterval(moment);
    for(auto &axis:a) std::cout << ",[" << std::setprecision(17)
         << axis.varup.dbl() << "," << axis.mean.mid().dbl() << "]";
    std::cout << "]\n";
  }
  std::string extra;
  return (in >> extra) ? 7 : 0;
}
"""

# The tail is independent of the interior partition. Repeat the directed
# Gaussian union and Cauchy-Schwarz bounds with the verified Decimal helpers.
_TAIL = """
from ffbbp_v198b.model import example
from ffbbp_v198b.continuous_numerical import GaussianAR1
from b16.directed_certificate import (conditional_jet, prior_coeff, IV, mul_hi,
    normal_cdf_bounds, sum_hi)
m=example(T=3, observations=((-0.2,), (0.4,), (-0.1,)))
p=GaussianAR1(.1,.8,.35,.05,.7)
mass=mul_hi(IV.rational(*normal_cdf_bounds(-8)).hi,6)
upper=conditional_jet(m,[IV.exact(0)]*3,global_z=True,global_pdf=True).v.hi
means,coeff=prior_coeff(p)
bounds=[mul_hi(mass,upper)]
for mean,row in zip(means,coeff):
    second=sum_hi(mean.square().hi, *[x.square().hi for x in row])
    bounds.append(mul_hi(IV.exact(mul_hi(mass,second)).sqrt().hi,upper))
print(json.dumps(dict(bounds=list(map(str,bounds)), mass=str(mass), upper=str(upper))))
"""


def _budget(limit):
    require(type(limit) is int and BASE <= limit <= CAP, 'box evaluation budget')
    return (limit - BASE) // 2


def _grid(files):
    edges = [float.fromhex(s) for s in re.findall(r'"(-?0x[^"]+)"',
                                                  files['src/frozen_axes.h'].decode())]
    require(len(edges) == 19 and edges[0] == -8 and edges[-1] == 8
            and all(a < b for a, b in zip(edges, edges[1:])), 'invalid support')
    return list(product(zip(edges, edges[1:]), repeat=3))


def _pair(values):
    require(type(values) is list and len(values) == 2 and
            all(type(x) is str and len(x) < 128 and
                re.fullmatch(r'-?[0-9]+(?:[.][0-9]+)?(?:[eE][+-]?[0-9]{1,3})?', x)
                for x in values), 'interval syntax')
    a, b = map(Q, values)
    require(a <= b, 'inverted bounds')
    return a, b


def _split(box, axis, cut):
    require(type(axis) is int and 0 <= axis < 3 and type(cut) is float
            and box[axis][0] < cut < box[axis][1], 'noninterior cut')
    lo, hi = box[axis]
    return [box[:axis] + (side,) + box[axis+1:] for side in ((lo, cut), (cut, hi))]


def _evaluate(base, boxes, worker):
    data = base / f'boxes-{worker}.txt'
    with data.open('w') as stream:
        print(len(boxes), file=stream)
        for box in boxes:
            print(*(v.hex() for axis in box for v in axis), file=stream)
    lines = fixed._run(base, str(base/'kernel'), str(data)).splitlines()
    require(len(lines) == len(boxes), 'missing contributions')
    cells = {}
    for box, line in zip(boxes, lines):
        row = json.loads(line)
        require(len(row) == 7, 'cell fields')
        bounds = tuple(map(_pair, row[:4]))
        require(bounds[0][0] >= 0, 'negative evidence contribution')
        # Rank the intervals of the three signed moments, with double weight
        # on the widest baseline posterior mean, and the common denominator.
        score = sum(w*(hi-lo) for w, (lo, hi) in zip((1, 1, 2, 1), bounds))
        # Conditional innovation variance times accumulated AR(1) load.
        axis = max(range(3), key=lambda k: row[4+k][0] * (0.91, 0.79, 0.70)[k])
        cells[box] = (score, bounds, axis, float(row[4+axis][1]))
    return cells


def _batch(base, boxes, workers):
    require(len(boxes) == len(set(boxes)), 'duplicate boxes')
    count = min(workers, len(boxes))
    with ThreadPoolExecutor(count) as pool:
        jobs = [pool.submit(_evaluate, base, boxes[i::count], i) for i in range(count)]
        return {key: value for job in jobs for key, value in job.result().items()}


def _show(x, rounding):
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 60, rounding
        return str(Decimal(x.numerator) / Decimal(x.denominator))


def _posterior(cells, tail):
    totals = []
    for i, t in enumerate(tail):
        lo = sum(v[1][i][0] for v in cells.values()) - (t if i else 0)
        hi = sum(v[1][i][1] for v in cells.values()) + t
        totals.append((lo, hi))
    require(totals[0][0] > 0, 'evidence must be strictly positive')
    rows = [totals[0]]
    for m in totals[1:]:
        ratios = [a / b for a in m for b in totals[0]]
        rows.append((min(ratios), max(ratios)))
    return [[_show(a, ROUND_FLOOR), _show(b, ROUND_CEILING)] for a, b in rows]


def _compare_base(intervals, files):
    for name in ('mpfr_256_n18_final', 'decimal_corrected_n18'):
        saved = json.loads(files['results/'+name+'.json'])
        pairs = [saved['evidence_interval'], *saved['field_mean_intervals']]
        require(len(intervals) == len(pairs) == 4, 'baseline shape')
        for index, (pair, archive) in enumerate(zip(intervals, pairs)):
            a, b = _pair(pair)
            l, h = _pair(archive)
            # MPFR box enclosures and the Decimal implementation differ slightly.
            # Keep the original cross-backend thresholds from advance_precision.
            digits = 39 if name.startswith('mpfr') else (17 if index == 0 else 15)
            require(a <= h and b >= l and max(abs(a-l), abs(b-h)) < Q(1, 10**digits),
                    f'baseline mismatch {name} row {index}')


def _geometry(cells):
    geom = [[v.hex() for side in box for v in side] for box in sorted(cells)]
    return fixed.sha(json.dumps(geom, separators=(',', ':')).encode())


def run(records, *, limit=CAP, workers=2):
    splits = _budget(limit)
    require(type(workers) is int and 1 <= workers <= 4, 'worker count')
    files = fixed.sources()
    contract = fixed._pinned(Path(records)/'precision_contract.json', fixed.CONTRACT)
    require(contract['precommitted_budget_leaves'] == CAP, 'contract limit')
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        fixed._stage(base, files)
        (base/'src/adaptive.cpp').write_text(_KERNEL)
        fixed._run(base, 'g++', '-std=c++17', '-O2', 'src/adaptive.cpp',
                   '-o', 'kernel', '-Wl,-l:libmpfr.so.6')
        fingerprint = json.loads(fixed._run(base, str(base/'kernel'), '--fingerprint'))
        require(fixed.check_inputs(contract, fingerprint, files) == 65, 'frozen parameters')
        tails = fixed._baseline(base, _TAIL)
        tail = tuple(map(Q, tails['bounds']))
        require(len(tail) == 4 and min(tail) > 0, 'invalid tail')
        leaves = _batch(base, _grid(files), workers)
        initial = _posterior(leaves, tail)
        _compare_base(initial, files)
        counts = [0]*3
        used = len(leaves)
        for start in range(0, splits, BATCH):
            n = min(BATCH, splits-start)
            chosen = sorted(leaves, key=lambda k: (-leaves[k][0], k))[:n]
            children = []
            for box in chosen:
                _, _, axis, cut = leaves.pop(box)
                counts[axis] += 1
                children.extend(_split(box, axis, cut))
            require(used+len(children) <= limit and not leaves.keys() & set(children),
                    'invalid refinement')
            leaves.update(_batch(base, children, workers))
            used += len(children)
        final = _posterior(leaves, tail)
        result = dict(schema='B16_ADAPTIVE_RESEARCH_V1', model=fixed.MODEL,
                      contract_sha256=fixed.CONTRACT, archive_sha256=fixed.ARCHIVE_HASH,
                      source_sha256=fixed.sha(Path(__file__).read_bytes()),
                      backend='MPFR_4.2.2_256_DIRECTED_CELLS_DECIMAL_48_TAIL',
                      grid_sha256=_geometry(leaves), initial_boxes=BASE, final_boxes=len(leaves),
                      evaluation_limit=limit, evaluations=used, splits_by_axis=counts,
                      initial=initial, refined=final, tail=tails, independent_review=False,
                      formal_proof=False, scientific_validation=False,
                      frozen_receipts_replaced=False, programme_release='DENY_FULL_RELEASE')
        return result


def summarize(result):
    """Report differences in widths from the serialized endpoints, using rationals."""
    widths = []
    signs = []
    for initial, refined in zip(result['initial'], result['refined'], strict=True):
        a, b = _pair(initial)
        c, d = _pair(refined)
        require(a < b and c < d and max(a, c) <= min(b, d), 'inconsistent enclosures')
        widths.append(dict(initial=_show(b-a, ROUND_CEILING), refined=_show(d-c, ROUND_CEILING)))
        signs.append('POSITIVE' if c > 0 else 'NEGATIVE' if d < 0 else 'UNRESOLVED')
    require(len(widths) == 4 and signs[0] == 'POSITIVE', 'four rows and positive evidence')
    return dict(widths=widths, mean_signs=signs[1:])


def validate(result):
    """Check receipt identities, accounting and shape. A fresh run verifies the numbers."""
    fixed_fields = dict(schema='B16_ADAPTIVE_RESEARCH_V1', model=fixed.MODEL,
                        contract_sha256=fixed.CONTRACT, archive_sha256=fixed.ARCHIVE_HASH,
                        source_sha256=fixed.sha(Path(__file__).read_bytes()),
                        backend='MPFR_4.2.2_256_DIRECTED_CELLS_DECIMAL_48_TAIL',
                        initial_boxes=BASE, independent_review=False, formal_proof=False,
                        scientific_validation=False, frozen_receipts_replaced=False,
                        programme_release='DENY_FULL_RELEASE')
    require(type(result) is dict and set(result) == set(fixed_fields) | {
        'evaluation_limit', 'splits_by_axis', 'grid_sha256', 'evaluations',
        'final_boxes', 'initial', 'refined', 'tail'}, 'receipt fields')
    for key, value in fixed_fields.items():
        require(type(result[key]) is type(value) and result[key] == value, 'identity '+key)
    n = _budget(result['evaluation_limit'])
    parts = result['splits_by_axis']
    require(type(parts) is list and len(parts) == 3 and
            all(type(a) is int and a >= 0 for a in parts) and sum(parts) == n and
            type(result['evaluations']) is int and result['evaluations'] == BASE+2*n and
            type(result['final_boxes']) is int and result['final_boxes'] == BASE+n,
            'refinement accounting')
    grid = result['grid_sha256']
    require(type(grid) is str and re.fullmatch('[a-f0-9]{64}', grid), 'geometry digest')
    files = fixed.sources()
    _compare_base(result['initial'], files)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        fixed._stage(base, files)
        require(result['tail'] == fixed._baseline(base, _TAIL), 'tail mismatch')
    return summarize(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--records', type=Path, default=Path('records'))
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--limit', type=int, default=CAP)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--verify', type=Path, help='freshly recompute and compare a saved receipt')
    action.add_argument('--write', type=Path, help='create a new receipt without replacing a file')
    args = parser.parse_args()
    saved = None
    if args.verify is not None:
        saved = json.loads(args.verify.read_bytes())
        validate(saved)
        require(saved['evaluation_limit'] == args.limit, 'requested budget differs')
    result = run(args.records, limit=args.limit, workers=args.workers)
    summary = validate(result)
    if saved is not None:
        require(saved == result, 'fresh adaptive replay differs')
    if args.write is not None:
        with args.write.open('x') as out:
            json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
            out.write('\n')
    print(json.dumps(dict(receipt=result, summary=summary, fresh_match=saved is not None),
                     allow_nan=False))


if __name__ == '__main__':
    main()
