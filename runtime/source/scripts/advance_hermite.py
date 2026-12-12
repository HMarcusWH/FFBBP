"""Bind the G127 integer checks to the actual eleven U07 campaign policies."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from ffbbp.advance_hermite import ORDERS, verify_witness, witness
from scripts.u07_campaign import cases


def run():
    campaign = Path(__file__).with_name('u07_campaign.py')
    rows = [dict(case=name, dimension=len(model.mean), orders=[policy.low_order, policy.high_order])
            for name, model, policy in cases()]
    orders = sorted({q for row in rows for q in row['orders']})
    if (len(rows) != 11 or len({r['case'] for r in rows}) != 11 or tuple(orders) != ORDERS
            or any(type(q) is not int for r in rows for q in r['orders'])):
        raise ValueError('campaign scope changed')
    records = [witness(q) for q in orders]
    for record in records:
        verify_witness(record)
    return dict(schema='G127_STANDARD_NORMAL_HERMITE_INTEGER_V1',
                campaign_sha256=hashlib.sha256(campaign.read_bytes()).hexdigest(),
                cases=rows, witnesses=records,
                checked_moments_including_first_deficits=sum(2*q+1 for q in orders),
                normalization='standard normal probability, monic probabilists Hermite',
                mathematical_nodes_only=True, floating_nodes_verified=False,
                nonlinear_error_bound=False, independently_reviewed=False,
                programme_release='DENY_FULL_RELEASE')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(), sort_keys=True, indent=2, allow_nan=False)+'\n')
