"""Reduce a local DEV61 results ledger to anonymous cross-tabulations."""
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESULT = ROOT / 'verification/dev62/results/DEV61_CENSUS.json'
LEDGER = '1db565a506fa11fe5c314a1bba603f79f51ec74ba34792f47a60397036f51bfd'
IDENTITIES = ROOT / 'verification/evidence/DEV54_SWEEP_IDENTITIES.csv'


def reduce_ledger(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != LEDGER:
        raise ValueError('Expected the final reviewed result ledger')
    with IDENTITIES.open(encoding='utf-8', newline='') as stream:
        remaining = {row['frozen_identity_sha256'] for row in csv.DictReader(stream)}
    if len(remaining) != 8028:
        raise ValueError('Invalid historical population')
    bins = collections.Counter()
    with source.open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream):
            remaining.remove(row['frozen_identity_sha256'])
            labels = tuple(field for field in ('prior_422', 'discrepancy_39', 'control_53',
                                                'raw_loss_58', 'interrupted_then_retried') if row[field])
            bins[row['evidence_class'], row['selected_profile'], row['staged_public'], labels] += 1
    if remaining:
        raise ValueError('Missing historical identities')
    data = {
        'scope': 'Aggregate DEV61 verification contexts. Categories of evidence overlap with raw failures.',
        'source': 'ad2cdb4e0b2b64e390143407f2ff1d54d968ea75',
        'ledger_sha256': LEDGER,
        'population_sha256': hashlib.sha256(IDENTITIES.read_bytes()).hexdigest(),
        'independent_acceptance': False,
        'release_authorized': False,
        'groups': [dict(evidence=e, profile=p, raw=r, subsets=s, count=n)
                   for (e, p, r, s), n in sorted(bins.items())]
    }
    return json.dumps(data, indent=2, sort_keys=True) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ledger', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    output = reduce_ledger(args.ledger)
    if args.write:
        RESULT.write_text(output, encoding='utf-8')
    elif output != RESULT.read_text(encoding='utf-8'):
        raise SystemExit('Census differs from the reviewed table')
    print('Matched all 8,028 unique frozen test identities')
