#!/usr/bin/env python3
"""Operate and replay the private bounded synthetic C/O journal."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from ffbbp.advance_runtime import BoundedJournal, MAX_BYTES, read_json, verify_export
from ffbbp.common import Refusal


def demo():
    """Follow a source through correction, withdrawal, restoration and missing access."""
    actions = [('C-A', 1, 'OBSERVED', 5), ('C-A', 2, 'WITHDRAWN', None),
               ('C-A', 3, 'OBSERVED', 2), ('O-A', 1, 'OBSERVED', -.4),
               ('O-A', 2, 'UNAVAILABLE', None)]
    with tempfile.TemporaryDirectory() as root:
        token = BoundedJournal.initialize_receipt(root)
        for source, revision, status, value in actions:
            change = dict(source=source, revision=revision, status=status, value=value)
            token = BoundedJournal.revise(root, f'{source}.{revision}', token, change)
        document = BoundedJournal.snapshot(root)
        report = verify_export(document, token, crosscheck=True)
    records = []
    for row in document['entries']:
        bound = row['certificate']
        records.append({
            'generation': row['receipt']['generation'], 'change': row['request']['change'],
            'head': row['receipt']['head'], 'source_digest': bound['source_digest'],
            'mean': row['result']['numerical_summary']['posterior_mean_estimate'][0],
            'mean_interval': bound['mean_interval'], 'mean_error_upper': bound['mean_error_upper'],
            'variance': row['result']['numerical_summary']['posterior_covariance_estimate'][0][0],
            'variance_interval': bound['variance_interval'],
            'variance_error_upper': bound['variance_error_upper'],
            'log_evidence': row['result']['numerical_summary']['log_evidence_estimate'],
            'log_evidence_error_upper': bound['log_evidence_error_upper'],
            'evidence_interval': bound['evidence_interval'],
            'positive_axis': bound['positive_axes'][0],
        })
    return {'contract': document['contract'], 'journey': records, 'replay': report}


def _load(path):
    with path.open('rb') as f:
        return read_json(f.read(MAX_BYTES + 1))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='op', required=True)
    commands.add_parser('demo', help='Run the frozen example in temporary private storage')
    for op in ('init', 'token', 'current', 'export', 'revise'):
        sub = commands.add_parser(op)
        sub.add_argument('root', type=Path)
        if op == 'revise':
            sub.add_argument('request_key')
            sub.add_argument('expected_receipt_file', type=Path)
            sub.add_argument('change_json', help='Single-source JSON command')
    offline = commands.add_parser('verify')
    offline.add_argument('export_file', type=Path)
    offline.add_argument('expected_receipt_file', type=Path)
    offline.add_argument('--crosscheck', action='store_true', help='Also integrate adaptively')
    args = parser.parse_args(argv)
    try:
        if args.op == 'demo':
            result = demo()
        elif args.op == 'verify':
            result = verify_export(_load(args.export_file), _load(args.expected_receipt_file),
                                   crosscheck=args.crosscheck)
        elif args.op == 'init':
            result = BoundedJournal.initialize_receipt(args.root)
        elif args.op == 'revise':
            result = BoundedJournal.revise(args.root, args.request_key,
                                           _load(args.expected_receipt_file),
                                           read_json(args.change_json))
        else:
            snapshot = BoundedJournal.snapshot(args.root)
            if args.op == 'token':
                result = snapshot['anchor']
            elif args.op == 'current':
                result = snapshot['entries'][-1]
            else:
                result = snapshot
    except (Refusal, OSError) as exc:
        parser.exit(2, f'Refused: {exc}\n')
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
