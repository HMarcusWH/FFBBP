"""Generate or replay all eleven frozen U07-A moment enclosures on this host."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from fractions import Fraction

from ffbbp.common import Refusal, canonical, digest, write_json
from ffbbp.advance_bounds import certify
from ffbbp.advance_bounds_pair import certify_pair
from ffbbp.u07_joint_reference import solve
from scripts.u07_campaign import cases

ROOT = Path(__file__).resolve().parents[2]
ARTIFACT = ROOT/'records/dev53/bounds.json'


def run():
    data = {}
    paths = ['scripts/u07_campaign.py','scripts/advance_bounds.py','ffbbp/common.py',
             'ffbbp/u07_joint_reference.py','ffbbp/u07_operator_laws.py','ffbbp/u07_count_laws.py',
             'ffbbp/advance_bounds.py','ffbbp/advance_bounds_pair.py']
    pins = {k:hashlib.sha256((ROOT/'source'/k).read_bytes()).hexdigest() for k in paths}
    for name, model, policy in cases():
        result = solve(model, policy, diagnostics=True)
        bounds = (certify if len(model.axes)==1 else certify_pair)(model, result)
        data[name] = {'estimate': result['numerical_summary'], 'enclosure': bounds}
    metrics = ('mean_error_upper','variance_error_upper','log_evidence_error_upper')
    maxima = {k:max((entry['enclosure'][k] for entry in data.values()),key=Fraction) for k in metrics}
    if len(data) != 11 or any(Fraction(v) > Fraction(1,50000) for v in maxima.values()):
        raise Refusal('incomplete U07 comparison')
    return {'schema':'FFBBP_FROZEN_U07_BOUNDS_V2','sources':pins,'cases':data,'maxima':maxima,
            'variance_error_upper_includes_cross_covariances':True,
            'absolute_gate':'0.00002','full_release_authorized':False,
            'independent_external_review':False,'posterior_measure_tv_bound':False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',type=Path,help='write a new record instead of exact replay')
    args = parser.parse_args()
    if args.write and args.write.exists():
        raise Refusal('choose an unused output path')
    record = run()
    if args.write:
        write_json(args.write,record)
    elif canonical(record) != canonical(json.loads(ARTIFACT.read_text())):
        raise Refusal('unmatched host computation, retain original and compare a new record')
    print(json.dumps({'cases':len(record['cases']),'maxima':record['maxima'],
                      'digest':digest(record),'mode':'write' if args.write else 'replay'}))


if __name__ == '__main__':
    main()
