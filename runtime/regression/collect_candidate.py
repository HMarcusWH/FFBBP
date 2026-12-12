#!/usr/bin/env python3
"""Verify one FFBBP source sweep and missing-only retries against the frozen 8,028-ID census.

Run from outside the candidate, with a new output directory. Exit 0 means every
test passed, 1 means complete coverage with nonpasses and 2 means incomplete
coverage or invalid evidence. --partial permits diagnostic output during a sweep.
Invalid receipts never supply results. This script never imports candidate code.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

# Fixed data used by regression/verify.py. These pins retain the original name
# mapping, selected historical results and R93 parent even after source changes.
PINS = {
    'records/regression.csv': '9080f05564267333369aaf2e62ab17db726a016afc3621fef7075be703e9fd20',
    'records/regression.json': 'b306afeef8ae78a3c5aa243225e474c0b7b384092210be61d02214a0aa8800ce',
    'records/programme_r93.json': '003bfec5ce666f38cdf83fd4d9ef79ab015198248f677cbdf4112a628ed6a091',
    'regression/receipts.zip': '19cdc8dad91e16cf31fb902c0c3e35e316b8a692928f711afc77dac2d35aa046',
    'regression/legacy/inputs.sha256': 'ebe21efb86b7ed00f65819ebe7aa45386e5b314c5731fd87889081c5b3e0b306',
    'regression/legacy/identities109.txt': '705618a090aae43ac79b7beca04fc16073586d3261555e90169de8219156e0b9',
}
LABELS = ('passed', 'failed', 'error', 'skipped')
POLICY = 'PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE'
R93_TEST = 'regression/test_r93_custody.py'
R93_TEST_SHA = 'ddf3b467f375239523d66f3ad3ba79dd8a6991cf38d113c4d12018571dad434d'
R93_RAW_SHA = 'b65cbbf6d32cd0a57dd4f11085f26133c248ffca8bf60d86dd6e27f9098335f3'
R93_SOURCE = '627e2df68fbc1585a5db0a1a5cb1ae19918b914931f7308b7c5cce9e4ae4a563'
R93_MANIFEST = '5b4f09875c5f761f04c0f833aae59c48ee1c82106305dc024b65f137767e8bd4'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    require(path.is_file() and not path.is_symlink(), f'missing or linked input {path}')
    return path.read_bytes()


def parse(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key ' + key)
            result[key] = value
        return result

    def reject(s):
        raise ValueError('invalid JSON number ' + s)

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=reject)


def same(a, b):
    # JSON equality must distinguish booleans, integers and floats.
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def inventory(root):
    manifest = read(root / 'MANIFEST.json')
    meta = parse(manifest)
    require(meta['schema'] == 'PRIVATE_FFBBP_PACKAGE_1' and meta['release'] == POLICY,
            'unexpected candidate identity or policy')
    actual = {}
    for p in root.rglob('*'):
        require(not p.is_symlink(), f'linked candidate input {p}')
        rel = p.relative_to(root)
        if p.is_dir() or rel.as_posix() == 'MANIFEST.json':
            continue
        if '__pycache__' in rel.parts and rel.suffix == '.pyc':
            continue
        actual[rel.as_posix()] = sha(read(p))
    require(actual == meta['files'], 'current package membership or digest mismatch')
    for key, digest in PINS.items():
        require(actual.get(key) == digest, 'changed historical input ' + key)
    source = {k[7:]: value for k, value in actual.items()
              if k.startswith('source/') and k != 'source/MANIFEST.json'}
    require(source, 'empty source tree')
    source_sha = sha(json.dumps(source, sort_keys=True, separators=(',', ':')).encode())
    parent = parse(read(root / 'records/programme_r93.json'))
    changes = {k: {'expected_sha256': v, 'candidate_sha256': source.get(k)}
               for k, v in parent.items() if source.get(k) != v}
    return sha(manifest), source_sha, len(source), changes


def roster(root):
    raw = read(root / 'records/regression.csv')
    require(sha(raw) == PINS['records/regression.csv'], 'changed regression ledger')
    rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8'), newline='')))
    plan = defaultdict(set)
    for row in rows:
        plan[Path(row['receipt']).stem].add(row['local_identity'])
    require(len(rows) == len({r['local_identity'] for r in rows}) ==
            len({r['frozen_identity'] for r in rows}) == 8028, 'incorrect historic census')
    require(len(plan) == 72 and len(plan['legacy109']) == 109, 'wrong batch partition')
    return rows, dict(plan)


def observations(raw):
    """Check the pytest JUnit shape and its own totals, independently of results.json."""
    require(b'<!DOCTYPE' not in raw and b'<!ENTITY' not in raw, 'unsupported XML declaration')
    root = ET.fromstring(raw)
    suites = list(root) if root.tag == 'testsuites' else [root]
    require(len(suites) == 1 and suites[0].tag == 'testsuite', 'expected one pytest testsuite')
    suite = suites[0]
    found = {}
    for case in suite:
        require(case.tag in ('testcase', 'properties', 'system-out', 'system-err'),
                'unexpected XML element ' + case.tag)
        if case.tag != 'testcase':
            continue
        key = case.attrib['classname'] + '::' + case.attrib['name']
        require(key not in found, 'duplicate XML observation ' + key)
        flags = [node for node in case if node.tag not in ('properties', 'system-out', 'system-err')]
        require(len(flags) <= 1 and all(node.tag in ('failure', 'error', 'skipped') for node in flags),
                'ambiguous XML outcome ' + key)
        result, msg = 'passed', ''
        if flags:
            result = 'failed' if flags[0].tag == 'failure' else flags[0].tag
            msg = ' '.join(flags[0].get('message', '').split())[:220]
        found[key] = (result, msg)
    require(len(found) == len(list(root.iter('testcase'))), 'nested XML testcase')
    counts = Counter(v[0] for v in found.values())
    for k, n in [('tests', len(found)), ('failures', counts['failed']),
                 ('errors', counts['error']), ('skipped', counts['skipped'])]:
        require(int(suite.attrib[k]) == n, 'inconsistent XML count ' + k)
    return found


def legacy(raw, python, changes, rc):
    doc = parse(raw)
    fields = {
        'suite': 'R90_R91_R92_INHERITED_UNMODIFIED', 'runner': 'unittest', 'python': python,
        'variant': 'CURRENT_CANDIDATE', 'host_qualified': False, 'programme_release': 'DENY_FULL_RELEASE',
        'source_map_sha256': PINS['records/programme_r93.json'],
        'input_manifest_sha256': PINS['regression/legacy/inputs.sha256'],
        'expected_identities_sha256': PINS['regression/legacy/identities109.txt'],
        'r93_differences_before': changes, 'r93_differences_after': changes,
        'original_source_hashes_checked_before_and_after': 2918, 'expected': 109, 'run': 109,
        'all_identities_accounted_for': True,
    }
    found = {}
    for key, item in doc['identities'].items():
        outcome = item['outcome']
        require(outcome in LABELS, 'unknown unittest outcome ' + key)
        lines = item.get('reason', '').strip().splitlines()
        found[key] = (outcome, lines[-1][:220] if lines else '')
    counts = Counter(x[0] for x in found.values())
    require(len(found) == 109, 'incomplete legacy109 receipt')
    for label in LABELS:
        fields['errors' if label == 'error' else label] = counts[label]
    failed = bool(changes or counts['failed'] or counts['error'])
    fields['status'] = 'FAIL' if failed else ('PASS_WITH_HOST_SKIP' if counts['skipped'] else 'PASS')
    require(rc == int(failed), 'legacy109 exit code')
    for key, expected in fields.items():
        require(same(doc[key], expected), 'legacy109 mismatch ' + key)
    return found


def verify_row(row, expected, found, is_legacy):
    rc = row['returncode']
    counts = dict(Counter(v[0] for v in found.values()))
    require(type(rc) is int, 'invalid return code')
    require(found.keys() <= expected, 'unexpected observations ' + repr(sorted(found.keys() - expected)[:4]))
    checks = dict(expected=len(expected), observed=len(found), outcomes=counts,
                  missing=sorted(expected - found.keys()), unexpected=[],
                  all_passed=(rc == 0 and found.keys() == expected and counts == {'passed': len(expected)}))
    require(set(row) <= set(checks) | {'returncode', 'incomplete'}, 'unknown batch fields')
    for field, value in checks.items():
        require(same(row[field], value), 'declared ' + field + ' differs from receipt')
    if not found:
        require(rc != 0, 'successful run has no receipt')
    elif not is_legacy:
        require('incomplete' not in row, 'incomplete flag with observations')
        require(rc == int(bool(counts.get('failed') or counts.get('error'))), 'pytest exit code mismatch')


def reconcile_primary_r93(root, source, launch, raw, row, expected, found):
    """Reconcile only the recorded pytest root difference in the original primary receipt."""
    prefix = 'ffbbp-fix.regression.'
    classname = prefix + 'test_r93_custody'
    require(source == R93_SOURCE and launch == R93_MANIFEST and sha(raw) == R93_RAW_SHA,
            'unrecognized custody run or raw XML')
    require(sha(read(root / R93_TEST)) == R93_TEST_SHA, 'different custody test source')
    require(len(found) == len(expected) == 40 and
            all(case.get('classname') == classname for case in ET.fromstring(raw).iter('testcase')),
            'unexpected custody classname or count')
    require(found.keys() == {prefix + k for k in expected}, 'custody names fail exact bijection')
    require(same(row, dict(expected=40, observed=40, missing=sorted(expected), unexpected=sorted(found),
                           outcomes={'passed': 40}, returncode=0, all_passed=False)),
            'changed raw custody mismatch')
    canonical = {k.removeprefix(prefix): value for k, value in found.items()}
    # Keep every observed outcome. Verify the reconciled identities against the
    # original census and the independently parsed results against the raw counts.
    verify_row(dict(row, missing=[], unexpected=[], all_passed=True), expected, canonical, False)
    return canonical, dict(raw_batch=row, raw_xml_sha256=R93_RAW_SHA, removed_prefix=prefix,
                           test_file=R93_TEST, test_sha256=R93_TEST_SHA, source_sha256=source,
                           launch_manifest_sha256=launch, reconciled_identities=len(canonical))


def expected_sets(plan, retry, seen):
    if not retry:
        return plan
    result = defaultdict(set)
    for tag, keys in plan.items():
        for key in keys - seen.keys():
            name = tag if tag == 'legacy109' else tag + '--' + key.split('::', 1)[0]
            result[name].add(key)
    return dict(result)


def receipt_name(tag):
    return tag + ('.json' if tag == 'legacy109' else '.xml')


def collect(args):
    root = args.candidate.resolve(strict=True)
    inputs = [p.resolve(strict=True) for p in [args.primary, *args.retries]]
    dest = args.out.resolve()
    require(len(set(inputs)) == len(inputs), 'repeated result directory')
    require(not dest.exists() and not any(dest.is_relative_to(p) for p in [root, *inputs]),
            'output must be a new directory outside the package and raw receipts')
    manifest, source_sha, members, changes = inventory(root)
    rows, plan = roster(root)
    seen, launches, evidence, namespace_reconciliations = {}, [], {}, {}
    missing_primary = set(plan)
    python = None
    for i, folder in enumerate(inputs):
        stage = 'retry' + str(i) if i else 'primary'
        report_raw = read(folder / 'results.json')
        report = parse(report_raw)
        if python is None:
            python = report['python']
            require(isinstance(python, str) and re.fullmatch(r'\d+\.\d+\.\d+', python), 'invalid Python version')
        require(report['python'] == python and report['release_authorized'] is False,
                stage + ' has inconsistent runtime or release status')
        require(report['source_sha256'] == source_sha, stage + ' was run on a different source tree')
        pin = report['package_manifest_sha256']
        require(isinstance(pin, str) and re.fullmatch('[a-f0-9]{64}', pin), 'invalid launch manifest')
        require(type(report['workers']) is int and 1 <= report['workers'] <= 8, 'worker count')
        complete = 'source_unchanged' in report
        require(not complete or report['source_unchanged'] is True, stage + ' source changed')
        require(complete or args.partial, stage + ' lacks final source check')
        grouped = expected_sets(plan, i > 0, seen)
        runs = report['runs']
        require(isinstance(runs, dict), 'invalid run metadata')
        extra = runs.keys() - grouped.keys()
        require(not extra, stage + ' unexpected or duplicate batch ' + repr(sorted(extra)[:4]))
        if i == 0:
            missing_primary -= runs.keys()
        listed = {receipt_name(k) for k in (runs if complete else grouped)}
        files = {f.name for f in folder.iterdir() if f.suffix in ('.xml', '.json')} - {'results.json'}
        require(files <= listed, stage + ' unlisted receipts ' + repr(sorted(files - listed)[:4]))
        prior = len(seen)
        for tag, row in sorted(runs.items()):
            expected = grouped[tag]
            path = folder / receipt_name(tag)
            ref = stage + '/' + path.name
            try:
                require(not path.is_symlink(), 'linked receipt')
                raw = read(path) if path.exists() else None
                if not raw:
                    observed = {}
                elif tag == 'legacy109':
                    observed = legacy(raw, python, changes, row['returncode'])
                else:
                    observed = observations(raw)
                if i == 0 and tag == 'repeat_r93_custody' and observed.keys() - expected:
                    observed, namespace_reconciliations[ref] = reconcile_primary_r93(
                        root, source_sha, pin, raw, row, expected, observed)
                else:
                    verify_row(row, expected, observed, tag == 'legacy109')
                repeated = observed.keys() & seen.keys()
                require(not repeated, 'duplicate observation ' + repr(sorted(repeated)[:4]))
            except (KeyError, ValueError, TypeError, ET.ParseError) as exc:
                raise ValueError(f'{ref} — {exc}') from exc
            digest = sha(raw) if raw is not None else None
            evidence[ref] = dict(sha256=digest, expected=len(expected), observed=len(observed),
                                 returncode=row['returncode'], outcomes=row['outcomes'],
                                 missing=len(expected)-len(observed))
            for key, (outcome, msg) in observed.items():
                seen[key] = (outcome, msg, ref, digest)
        launches.append(dict(stage=stage, directory=folder.name, results_sha256=sha(report_raw),
                             launch_manifest_sha256=pin, matches_current_manifest=(manifest == pin),
                             source_unchanged=True if complete else None, workers=report['workers'],
                             reported_batches=len(runs), added_observations=len(seen)-prior))
    missing = sorted({row['local_identity'] for row in rows} - seen.keys())
    done = not missing and not missing_primary and all(r['source_unchanged'] for r in launches)
    totals, prior_counts, transitions, groups = Counter(), Counter(), defaultdict(Counter), defaultdict(Counter)
    changes_by_id = defaultdict(list)
    csv_text = io.StringIO(newline='')
    writer = csv.writer(csv_text, lineterminator='\n')
    writer.writerow(['group', 'frozen_identity', 'local_identity', 'prior_outcome', 'outcome',
                     'transition', 'detail', 'prior_receipt', 'receipt', 'receipt_sha256'])
    for row in rows:
        group, key, old = row['group'], row['local_identity'], row['outcome']
        label, detail, ref, digest = seen.get(key, ('missing', '', '', ''))
        totals[label] += 1
        prior_counts[old] += 1
        transitions[old][label] += 1
        groups[group][label] += 1
        if old != label and label != 'missing':
            changes_by_id[old + '_to_' + label].append(key)
        writer.writerow([group, row['frozen_identity'], key, old, label, old + '_to_' + label,
                         detail, row['receipt'], ref, digest])
    body = csv_text.getvalue().encode()
    # Keep a process-level failure visible even if every reported test passed.
    # Batches with no observations can only be recovered by a separate retry.
    failed_receipts = sorted(ref for ref, row in evidence.items()
                             if row['returncode'] and row['observed'])
    green = done and totals['passed'] == len(rows) and not failed_receipts
    comparison = dict(
        passed_to_nonpass=sum(transitions['passed'][k] for k in LABELS[1:]),
        nonpass_to_passed=sum(transitions[k]['passed'] for k in LABELS[1:]),
        nonpass_to_nonpass=sum(transitions[k][v] for k in LABELS[1:] for v in LABELS[1:]),
        passed_to_passed=transitions['passed']['passed'],
        unobserved=len(missing),
    )
    status = 'ALL_PASSED' if green else ('COMPLETE_WITH_NONPASSES' if done else 'INCOMPLETE')
    code = 0 if green else (1 if done else 2)
    report = dict(schema='PRIVATE_FFBBP_CANDIDATE_SWEEP_V1', status=status, exit_code=code,
                  expected=len(rows), observed=len(seen), missing=missing, unreported_primary_tags=sorted(missing_primary),
                  complete=done, all_passed=green, release_authorized=False, independent_acceptance=False,
                  source_sha256=source_sha, source_files=members, evaluated_manifest_sha256=manifest,
                  same_launch_manifest=all(x['matches_current_manifest'] for x in launches),
                  python=python, historical_pins=PINS, prior_counts=prior_counts, counts=totals,
                  groups=groups, transitions=transitions, changed_identities=changes_by_id,
                  comparison=comparison, failed_receipts=failed_receipts,
                  namespace_reconciliations=namespace_reconciliations,
                  launches=launches, receipts=evidence, csv_sha256=sha(body))
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    (dest / 'regression.csv').write_bytes(body)
    (dest / 'summary.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'observed', 'expected', 'counts', 'prior_counts',
                                           'transitions', 'same_launch_manifest')}, sort_keys=True))
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--primary', type=Path, required=True)
    parser.add_argument('--retries', type=Path, nargs='+', action='extend', default=[],
                        help='missing-only split batches in chronological order')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--partial', action='store_true', help='include pending batches in diagnostic counts')
    try:
        return collect(parser.parse_args())
    except (ValueError, KeyError, TypeError, AttributeError, OSError, csv.Error, ET.ParseError) as exc:
        print(f'Evidence refused — {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
