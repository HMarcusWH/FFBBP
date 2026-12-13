"""DEV57 review follow-up: derived public exports and explicit historical ownership.

This produces new records. It never rewrites an old report, updates a historical
source lock, or awards a current pass to a failed historical assertion.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE.parent / 'evidence'
SOURCE = ROOT / 'runtime/source'
sys.path.insert(0, str(HERE))
import dev55_recovery as recovery

XML_INPUTS = (
    'dev56_custody/tests.xml',
    'dev56_profiles/n17/tests.test_b017_native_beta_gamma_n17.xml',
    'dev56_profiles/u06/tests.test_u06_gp_graph_contract.xml',
)
XML_SHA = (
    '226b48a5b292dd3abbb1a9d7ce796d0fd700f7fe70ecd34e1dfd1a059bc8f998',
    'ce6eb10f8be95ddf271aeefa03e1ddbc64d0f448ab146959897f5ea3ef960290',
    'a543a2d83d6ac5ce20c1359272759405894067dd0fd1e2c84f06409e8b6b969a',
)
U01_SELECTORS = (
    'tests.test_u01_branch_integration::test_all_2724_mathematical_source_paths_are_unchanged',
    'tests.test_u01_branch_integration::test_all_62_product_additions_are_exact_and_conflict_is_explicit',
    'tests.test_u01_branch_integration::test_canonical_backlog_acceptance_and_release_guard_are_unchanged',
)
R92_SELECTOR = 'r92.tests.test_r92.R92::test_01_parent_2911_immutable'
PUBLIC_SUFFIXES = {'.json', '.jsonl', '.sqlite', '.md', '.txt', '.log', '.xml', '.exit', '.pid', '.pdf'}


def canonical(value):
    return json.dumps(value, sort_keys=True, indent=2, allow_nan=False).encode() + b'\n'


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def inventory(source):
    result = {}
    for path in sorted(source.rglob('*')):
        require(not path.is_symlink(), 'source symlink')
        if path.is_file() and '__pycache__' not in path.parts and path.suffix not in {'.pyc', '.pyo'}:
            result[path.relative_to(source).as_posix()] = digest(path.read_bytes())
    return result


def junit(raw):
    require(len(raw) < 5_000_000 and b'<!DOCTYPE' not in raw and b'<!ENTITY' not in raw,
            'unsupported XML input')
    root = ET.fromstring(raw)
    require(root.tag == 'testsuites', 'unexpected XML root')
    suites = list(root)
    require(suites and all(s.tag == 'testsuite' for s in suites), 'unexpected suite shape')
    outcomes = {}
    for suite in suites:
        cases = list(suite)
        require(all(c.tag == 'testcase' for c in cases), 'unexpected case shape')
        count = Counter()
        for case in cases:
            key = case.attrib['classname'] + '::' + case.attrib['name']
            require(key not in outcomes, 'duplicate test identity')
            children = list(case)
            require(len(children) <= 1 and (not children or children[0].tag in {'error', 'failure', 'skipped'}),
                    'unexpected outcome shape')
            outcome = children[0].tag if children else 'passed'
            outcomes[key] = outcome
            count[outcome] += 1
        require(int(suite.attrib['tests']) == len(cases)
                and int(suite.attrib['errors']) == count['error']
                and int(suite.attrib['failures']) == count['failure']
                and int(suite.attrib['skipped']) == count['skipped'], 'JUnit counts disagree')
    return root, outcomes


def normalize_junit(raw):
    """Change only hostname attribute bytes; all source observations stay intact."""
    root, before = junit(raw)
    hosts = [node for node in root.iter() if 'hostname' in node.attrib]
    require(hosts and all(node.tag == 'testsuite' for node in hosts), 'unexpected hostname location')
    output, count = re.subn(rb' hostname="[^"]*"', b' hostname="research-host"', raw)
    require(count == len(hosts), 'ambiguous hostname encoding')
    normalized, after = junit(output)
    for node in hosts:
        node.attrib['hostname'] = 'research-host'
    require(ET.tostring(root) == ET.tostring(normalized) and before == after,
            'normalization altered evidence')
    return output, before


def public_exports(out):
    out.mkdir(parents=True, exist_ok=True)
    exports = []
    for index, (relative, expected) in enumerate(zip(XML_INPUTS, XML_SHA, strict=True), start=1):
        raw = (DATA / relative).read_bytes()
        require(digest(raw) == expected, 'historical JUnit bytes changed')
        normalized, outcomes = normalize_junit(raw)
        name = f'{index:02d}-' + Path(relative).name
        (out / name).write_bytes(normalized)
        exports.append({'original': relative, 'original_sha256': expected,
                        'derived': name, 'derived_sha256': digest(normalized),
                        'identities': len(outcomes), 'outcomes': dict(Counter(outcomes.values())),
                        'identity_outcome_sha256': digest(canonical(outcomes))})
    report = {'schema': 'FFBBP_DEV57_PUBLIC_JUNIT_DERIVATION_1', 'exports': exports,
              'only_content_transformation': 'testsuite hostname -> research-host',
              'historical_originals_retained': True, 'new_test_executions': 0,
              'process_exit_codes_independently_observed': False,
              'source_state_independently_observed': False,
              'scope': 'Verifies saved identity/outcome consistency; original runs remain recorded evidence.'}
    (out / 'receipt.json').write_bytes(canonical(report))
    return report


def differences(expected, observed):
    return {path: {'expected_sha256': value, 'current_sha256': observed.get(path)}
            for path, value in sorted(expected.items()) if observed.get(path) != value}


def check_public_exports(out):
    report = recovery.parse((out / 'receipt.json').read_bytes())
    require(report['schema'] == 'FFBBP_DEV57_PUBLIC_JUNIT_DERIVATION_1' and
            len(report['exports']) == len(XML_INPUTS) and
            report['new_test_executions'] == 0 and
            report['historical_originals_retained'] is True and
            report['source_state_independently_observed'] is False and
            report['process_exit_codes_independently_observed'] is False,
            'derived report context changed')
    for index, (relative, expected, entry) in enumerate(zip(XML_INPUTS, XML_SHA, report['exports'], strict=True), start=1):
        raw = (DATA / relative).read_bytes()
        require(digest(raw) == expected, 'historical input changed')
        normalized, outcomes = normalize_junit(raw)
        name = f'{index:02d}-' + Path(relative).name
        require(entry['original'] == relative and entry['original_sha256'] == expected and
                entry['derived'] == name and entry['derived_sha256'] == digest(normalized) and
                (out / name).read_bytes() == normalized and
                entry['identities'] == len(outcomes) and
                entry['outcomes'] == dict(Counter(outcomes.values())) and
                entry['identity_outcome_sha256'] == digest(canonical(outcomes)),
                'derived evidence changed')
    return {'verified_exports': len(XML_INPUTS), 'originals_changed': False, 'new_test_executions': 0}


def owner_dispositions(r6_path, source=SOURCE):
    """Compare recovered original maps with the current source plus original data.

    This is a byte comparison, not another execution of the four original tests.
    Missing non-public data are measured from the verified R6 archive. Existing
    public source files always take precedence. No source map is modified.
    """
    require(recovery.file_digest(r6_path) == recovery.R6_SHA, 'R6 archive changed')
    public = inventory(source)
    with zipfile.ZipFile(r6_path) as archive:
        prefix, files = recovery.verify_members(archive, recovery.MANIFEST_SHA)
        staged = {path[7:]: value for path, value in files.items()
                  if path.startswith('source/') and Path(path).suffix.lower() in PUBLIC_SUFFIXES}
        staged.update(public)

        def read(relative):
            recovery.safe_path(relative)
            if relative.startswith('source/') and relative[7:] in public:
                raw = (source / relative[7:]).read_bytes()
            else:
                raw = archive.read(prefix + relative)
                require(digest(raw) == files[relative], 'archive member changed')
            return raw

        math_name = 'source/release/U01_PARENT_R84_SOURCE_MAP.json'
        product_name = 'source/release/U01_PARENT_C4B_SOURCE_MAP.json'
        r91_name = 'regression/legacy/fixtures/r91/evidence/R91_CHANGED_TREE_HASH_MAP.json'
        r93_name = 'records/programme_r93.json'
        math_raw, product_raw, r91_raw = (read(n) for n in (math_name, product_name, r91_name))
        math, product, r91 = (recovery.parse(b) for b in (math_raw, product_raw, r91_raw))
        r93_raw = read(r93_name)
        r93 = recovery.parse(r93_raw)
        require(len(r93) == 2918 and digest(r93_raw) == recovery.PINS[r93_name], 'R93 map drift')
        r93_delta = differences(r93, staged)
        r91_delta = differences(r91, staged)
        require(r91_delta.keys() <= r93_delta.keys() and
                all(r93_delta[name] == value for name, value in r91_delta.items()),
                'parent difference maps disagree')
        require(len(math) == 2724 and len(r91) == 2911, 'historical map census drift')
        additions = product.keys() - math.keys()
        conflicts = {k for k in product.keys() & math.keys() if product[k] != math[k]}
        require(len(additions) == 62 and conflicts == {'tools/verify_d24bn_independent.py'},
                'historical product adoption changed')
        product_expected = {path: product[path] for path in additions}
        product_observed = dict(staged)
        adjusted = 'tests/test_d24bn_trace_order_regression.py'
        raw = read('source/' + adjusted)
        replacement = raw.decode().replace(
            'from tools.verify_d24bn_issued_context import CASES, check_one, Reject',
            'from tools.verify_d24bn_independent import CASES, check_one, Reject')
        product_observed[adjusted] = digest(replacement.encode())
        product_expected.update({path: math[path] for path in conflicts})
        guard = {path: math[path] for path in ('release/FULL_BACKLOG_CANONICAL.json',
                    'release/P0_ACCEPTANCE_REGISTER.json', 'tools/p0_release_coverage_guard.py')}
        maps = [(U01_SELECTORS[0], math, staged),
                (U01_SELECTORS[1], product_expected, product_observed),
                (U01_SELECTORS[2], guard, staged),
                (R92_SELECTOR, r91, staged)]
        saved = recovery.parse((DATA / 'DEV56_REPLAY.json').read_bytes())
        previous = saved['modules']['tests/test_u01_branch_integration.py']['outcomes'] | saved['legacy']['outcomes']
        rows = []
        for identity, expected, actual in maps:
            key = digest(identity.encode())
            delta = differences(expected, actual)
            require(previous[key] == 'failed' and delta, 'unexpected historical comparison disposition')
            rows.append({'identity': identity, 'identity_sha256': key,
                         'historical_recorded_outcome': 'failed',
                         'historical_test_rerun_by_this_audit': False,
                         'disposition': 'ORIGINAL_INVARIANCE_ASSERTION_REMAINS_UNSATISFIED',
                         'expected_files': len(expected), 'different_files': len(delta),
                         'missing_files': sum(v['current_sha256'] is None for v in delta.values()),
                         'differences': delta, 'current_pass_credited': False})
    require(inventory(source) == public, 'source changed during comparison')
    return {'schema': 'FFBBP_DEV57_OTHER_OWNER_DISPOSITIONS_1',
            'r6_sha256': recovery.R6_SHA, 'r6_manifest_sha256': recovery.MANIFEST_SHA,
            'current_source_inventory_sha256': digest(canonical(public)),
            'source_maps_sha256': {math_name: digest(math_raw), product_name: digest(product_raw),
                                   r91_name: digest(r91_raw), r93_name: digest(r93_raw)},
            'full_legacy_r93_map_comparison': {
                'expected_files': len(r93), 'different_files': len(r93_delta),
                'missing_files': sum(v['current_sha256'] is None for v in r93_delta.values()),
                'additional_differences_beyond_r91_assertion': {
                    name: r93_delta[name] for name in sorted(r93_delta.keys() - r91_delta.keys())}},
            'source_unchanged_during_this_comparison': True,
            'auditor_sha256': digest(Path(__file__).read_bytes()),
            'observation': 'Direct complete map comparison with current files and verified original supplemental data',
            'historical_run_receipt_sha256': digest((DATA / 'DEV56_REPLAY.json').read_bytes()),
            'identities': rows, 'new_passes': 0, 'historical_assertions_modified': False,
            'independent_acceptance': False, 'release_authorized': False}


def check_owner_dispositions(path):
    """Check receipt bindings publicly; private maps are needed to repeat comparison."""
    report = recovery.parse(path.read_bytes())
    public = inventory(SOURCE)
    require(report['schema'] == 'FFBBP_DEV57_OTHER_OWNER_DISPOSITIONS_1' and
            report['current_source_inventory_sha256'] == digest(canonical(public)) and
            report['r6_sha256'] == recovery.R6_SHA and
            report['r6_manifest_sha256'] == recovery.MANIFEST_SHA and
            report['auditor_sha256'] == digest(Path(__file__).read_bytes()) and
            report['historical_run_receipt_sha256'] == digest((DATA / 'DEV56_REPLAY.json').read_bytes()) and
            report['new_passes'] == 0 and report['historical_assertions_modified'] is False and
            report['independent_acceptance'] is False and report['release_authorized'] is False,
            'owner receipt context changed')
    require([r['identity'] for r in report['identities']] == [*U01_SELECTORS, R92_SELECTOR],
            'owner identity census changed')
    r93 = report['full_legacy_r93_map_comparison']
    require(r93['expected_files'] == 2918 and r93['different_files'] == 38 and
            r93['missing_files'] == 1 and
            set(r93['additional_differences_beyond_r91_assertion']) == {'ffbbp/r92_synthetic_service_v1.py'},
            'full legacy owner comparison changed')
    for name, value in r93['additional_differences_beyond_r91_assertion'].items():
        require(public[name] == value['current_sha256'], 'R93 current owner changed')
    for row in report['identities']:
        require(row['identity_sha256'] == digest(row['identity'].encode()) and
                row['current_pass_credited'] is False and row['historical_recorded_outcome'] == 'failed' and
                row['historical_test_rerun_by_this_audit'] is False and
                row['disposition'] == 'ORIGINAL_INVARIANCE_ASSERTION_REMAINS_UNSATISFIED' and
                row['different_files'] == len(row['differences']) and
                row['missing_files'] == sum(v['current_sha256'] is None for v in row['differences'].values()),
                'owner disposition changed')
        for name, difference in row['differences'].items():
            recovery.safe_path(name)
            if name in public:
                require(difference['current_sha256'] == public[name], 'current owner byte mismatch')
    return {'receipt_bindings_valid': True, 'private_comparison_repeated': False,
            'historical_tests_rerun': False, 'new_passes': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exports', type=Path)
    parser.add_argument('--check-exports', type=Path)
    parser.add_argument('--r6', type=Path)
    parser.add_argument('--owners', type=Path)
    parser.add_argument('--check-owners', type=Path)
    args = parser.parse_args()
    require(bool(args.exports or args.check_exports or args.check_owners) or bool(args.r6 and args.owners), 'choose exports or owner comparison')
    if args.exports:
        print(json.dumps(public_exports(args.exports), sort_keys=True))
    if args.check_exports:
        print(json.dumps(check_public_exports(args.check_exports), sort_keys=True))
    if args.check_owners:
        print(json.dumps(check_owner_dispositions(args.check_owners), sort_keys=True))
    if args.r6:
        report = owner_dispositions(args.r6)
        args.owners.parent.mkdir(parents=True, exist_ok=True)
        args.owners.write_bytes(canonical(report))
        print(json.dumps({'identities': len(report['identities']), 'new_passes': report['new_passes']}))


if __name__ == '__main__':
    main()
