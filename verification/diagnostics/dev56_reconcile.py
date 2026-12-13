"""Check the candidate census without converting a failed suite into approval."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev56_replay as replay
import dev56_profiles as profiles
import dev56_native as native
from dev55_recovery import digest, file_digest, parse, require
from dev56_replay import EVIDENCE, SOURCE_SHA, sweep

sys.path.insert(0, str(sweep.ROOT))
from ci18 import verify

SUMMARY = EVIDENCE / 'DEV56_COVERAGE.json'
REPLAY = '54253b0b743333cef5b25bcbfa96672fbc5a35e7000b815f0676c4f74efb1974'
NATIVE = '7861ef9ff5a1b028dfb74fa38604367da8dea4c7086898ddca3142bbada4c64d'
OWNER = 'e7da4075ad1796eec6c8cc6d2051d9ebc637529288c4d1085dc0be11d7f52e00'
CUSTODY = '0107d55a02cc792453c3475f6071463a2654a61476e82d0f1fa1306b98554ce5'


def pinned(path, expected):
    raw = path.read_bytes()
    require(digest(raw) == expected, 'changed evidence ' + path.name)
    return parse(raw)


def ids(rows, reason):
    return {key for key, row in rows.items() if row['reason_key'] == reason}


def custody(rows):
    base = EVIDENCE / 'dev56_custody'
    report = pinned(base / 'report.json', CUSTODY)
    require(report['receipt_valid'] and report['source_unchanged_after_tests'] and
            report['source_sha256'] == SOURCE_SHA and report['counts'] == {'passed': 40}, 'custody run')
    for name, expected in report['evidence_sha256'].items():
        path = replay.PUBLIC if name == 'source-manifest.json' else base / name
        require(file_digest(path) == expected, 'changed custody artifact')
    observed = sweep.junit((base / 'tests.xml').read_bytes())
    collection = parse((base / 'collection.json').read_bytes())
    expected = ids(rows, 'CUSTODY40_SEPARATE_CONTEXT')
    require(not collection['collection_errors'] and [v['identity'] for v in collection['collected']] ==
            list(observed) and len(observed) == len(expected) == 40 and
            {digest(k.encode()) for k, v in observed.items() if v['outcome'] == 'passed'} == expected,
            'custody IDs')
    return expected


def check_owner(data, public, owners):
    """Bind both profiles and keep caught source refusals visible within raw passes."""
    require(data['current_source_manifest_sha256'] == SOURCE_SHA
            and data['audit_sha256'] == file_digest(HERE / 'dev56_owner.py')
            and data['new_credit_for_owner_refusals'] == 0
            and data['historical_assertions_modified'] is False
            and data['current_owner_certificates_issued'] is False
            and data['release_authorized'] is False, 'owner audit context')
    profile = data['historical_profile']
    prior, current = profile['historical'], profile['current']
    caught = current['passed_with_owner_refusal_during_call']
    require(profile['matching_transcripts'] == data['public']['matching_transcripts']
            and prior['outcomes'] == {'passed': 175} and not prior['refused']
            and not prior['passed_with_owner_refusal_during_call']
            and current['outcomes'] == {'passed': 140, 'failure': 8, 'error': 27}
            and len(current['refused']) == len(owners) == 35
            and {digest(key.encode()) for key in current['refused']} == owners,
            'owner comparisons changed')
    # Call-phase selectors use pytest paths. The frozen inventory uses JUnit class names.
    keys = set()
    for selector in caught:
        module, case = selector.split('.py::', 1)
        keys.add(digest((module.replace('/', '.') + '::' + case).encode()))
    require(len(caught) == len(keys) == 50 and keys <= public and not keys & owners,
            'incorrect passing controls with source refusals')
    return keys


def check_private(data, rows):
    require(data['source_sha256'] == SOURCE_SHA and data['runner_sha256'] == file_digest(replay.__file__)
            and data['sweep_sha256'] == sweep.RUNNER_SHA256 and data['r6_sha256'] == replay.recovery.R6_SHA
            and data['prior_sha256'] == [replay.D15, replay.D24J]
            and data['environment']['matches_public_replay_profile'] is True
            and data['independent_acceptance'] is data['release_authorized'] is False, 'replay context')
    modules = {v['source_module'] for v in rows.values() if v['classification'] == 'MISSING_ORIGINAL_INPUTS'
               and v['reason_key'] not in replay.EXTERNAL | {replay.LEGACY}}
    require(set(data['modules']) == modules and len(modules) == 31, 'incomplete replay selection')
    outcomes = {}
    for name, module in data['modules'].items():
        actual = module['outcomes']
        expected = {k for k, r in rows.items() if r['source_module'] == name}
        require(actual.keys() == expected, 'module identity drift')
        require(set(actual.values()) <= {'passed', 'skipped', 'failed', 'error'}
                and module['returncode'] == int(any(x in ('failed', 'error') for x in actual.values())),
                'inconsistent outcomes')
        outcomes.update(actual)
    require(Counter(outcomes.values()) == {'passed': 957, 'skipped': 10, 'failed': 3}
            and {k for k, v in outcomes.items() if v == 'skipped'} == ids(rows, 'HOST_QUALIFICATION')
            and {k for k, v in outcomes.items() if v == 'failed'} <= ids(rows, 'U01_ORIGINAL_SOURCE_MAPS'),
            'unexpected replay dispositions')
    legacy = data['legacy']
    require(legacy['status'] == 'FAIL' and legacy['returncode'] == 1 and legacy['owner_differences'] == 37
            and legacy['outcomes'].keys() == ids(rows, replay.LEGACY)
            and Counter(legacy['outcomes'].values()) == {'passed': 107, 'failed': 1, 'skipped': 1},
            'legacy result or owner refusal changed')
    return outcomes, legacy['outcomes']


def profile_sets(rows):
    report = profiles.reconcile(profiles.SAVED)
    require(sweep.canonical(report) == (profiles.SAVED / 'report.json').read_bytes(), 'profile drift')
    data = pinned(profiles.SAVED / 'native/report.json', NATIVE)
    require(data['source_inventory_sha256'] == SOURCE_SHA and data['runner_sha256'] == file_digest(native.__file__)
            and data['sweep_sha256'] == sweep.RUNNER_SHA256 and data['sweep_ledger_sha256'] == replay.CSV_SHA
            and data['release_authorized'] is data['host_qualified'] is False, 'native context')
    passed = set(native.selected(rows.values(), data['campaigns']['native']))
    strict = set(native.selected(rows.values(), data['campaigns']['warnings_error']))
    require(len(passed) == 69 and len(strict) == 24 and strict < passed, 'native profile count')
    return set(report['passed_sha256']), set(report['owner_blocked_sha256']), strict, passed - strict


def join(rows, groups):
    seen = set()
    for label, keys in groups.items():
        require(keys <= rows.keys() and not seen.intersection(keys), 'invalid or overlapping group ' + label)
        seen.update(keys)
    require(seen == rows.keys(), 'incomplete frozen census')


def reconcile(guests=None):
    from dev56_sweep import verified_passes

    rows = replay.baseline()
    public = verified_passes()
    require(public == ids(rows, 'CURRENT_PASS'), 'public sweep changed since DEV54')
    module, legacy = check_private(pinned(EVIDENCE / 'DEV56_REPLAY.json', REPLAY), rows)
    gp, moved, strict_native, regular_only = profile_sets(rows)
    strict = sweep.strict_identities()
    owners = ids(rows, 'ORIGINAL_COMMON_OWNER') | moved
    require(moved == ids(rows, 'N17_ORIGINAL_ABI'), 'N17 owner')
    caught = check_owner(pinned(EVIDENCE / 'DEV56_OWNER.json', OWNER), public, owners)
    host = ids(rows, 'HOST_QUALIFICATION') | {k for k, v in legacy.items() if v == 'skipped'}
    other_owners = {k for k, v in (legacy | module).items() if v == 'failed'}
    passes = {'public_sweep': public, 'custody': custody(rows),
              'restored_modules': {k for k, v in module.items() if v == 'passed'} - public,
              'legacy_individual': {k for k, v in legacy.items() if v == 'passed'},
              'gp': gp, 'native_both_policies': strict_native, 'native_normal_policy_only': regular_only}
    pending = {'common_owner': owners, 'other_owner': other_owners, 'linux_host': host}
    guest_result = None
    if guests is not None:
        guest_result = verify.aggregate(guests, replay.SOURCE)
        require(guest_result['passed'] is True and guest_result['counts'] == {'passed': 18}
                and guest_result['identities'] == len(strict) == 18, 'guest verification failed')
        passes['numerical_guests'] = strict
    else:
        pending['numerical_guests'] = strict
    join(rows, passes | pending)
    return {'schema': 'FFBBP_DEV56_DISTINCT_1', 'source_sha256': SOURCE_SHA,
            'frozen_identities': len(rows), 'individual_passes': sum(map(len, passes.values())),
            'disjoint_contributions': {k: len(v) for k, v in passes.items()},
            'remaining_counts': {k: len(v) for k, v in pending.items()},
            'remaining': {k: [rows[key]['historical_identity'] for key in sorted(v)] for k, v in pending.items()},
            'guest_verification': guest_result, 'legacy_suite': 'FAIL', 'all_suites_passed': False,
            'native_warnings_error_nonpasses': len(regular_only),
            'passes_with_prior_source_refusal': len(caught), 'owner_audit_sha256': OWNER,
            'host_qualified': False, 'independent_acceptance': False, 'release_authorized': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--local', action='store_true', help='print the pre-guest summary')
    mode.add_argument('--guests', type=Path, help='raw a, b and c receipt directories under this path')
    args = parser.parse_args()
    local = sweep.canonical(reconcile())
    if not args.local:
        require(local == SUMMARY.read_bytes(), 'local summary changed')
    result = sweep.canonical(reconcile(args.guests)) if args.guests else local
    sys.stdout.buffer.write(result)
