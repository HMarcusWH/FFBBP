"""Read-only private R6 recovery audit. No extraction, execution or release authority."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

R6_SHA = 'ef15278a8c3b4d48d69a6184c99418599973874f355fe6da6601d35adc0a1d29'
MANIFEST_SHA = '3b80e0d71c3badb44482062c8f63ec92696dc0fac722c9f6a5d732f66d37f89a'
PUBLIC_SHA = 'f5588a1f23e77f02dc4f63edf3e12bae2b250401db161346d5f316e755595c0c'
RECOVERY_PLAN_SHA = '92c9a260972cd2272e837799b2e90ef5e1c85fd1715c53ad56706191c4d97732'
PINS = {
    'records/programme_r93.json': '003bfec5ce666f38cdf83fd4d9ef79ab015198248f677cbdf4112a628ed6a091',
    'regression/legacy/inputs.sha256': 'ebe21efb86b7ed00f65819ebe7aa45386e5b314c5731fd87889081c5b3e0b306',
    'regression/legacy/identities109.txt': '705618a090aae43ac79b7beca04fc16073586d3261555e90169de8219156e0b9',
}
# External prerequisites explicitly identified by DEV54. The four named
# native environment/root obligations and prior-source obligation are not
# silently replaced by similarly named files.
ARCHIVED_EXTERNAL = {
    'FFBBP_B017_BUILD3I3_EXPLICIT_INDEX_ADD_ONLY_2026-10-24.zip':
        'regression/fixtures/FFBBP_B017_BUILD3I3_EXPLICIT_INDEX_ADD_ONLY_2026-10-24.zip',
    'FFBBP_B017_N21_ORIGINAL_D4_Q2_MARGINALS_ADD_ONLY_2026-10-27.zip':
        'regression/fixtures/FFBBP_B017_N21_ORIGINAL_D4_Q2_MARGINALS_ADD_ONLY_2026-10-27.zip',
    'FFBBP_P0_N33_DB original frozen N33 synthetic journal':
        'source/evidence/n33/N33_GOVERNED_JOURNAL.sqlite',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def parse(data):
    def pairs(items):
        obj = {}
        for k, v in items:
            require(k not in obj, 'duplicate JSON key')
            obj[k] = v
        return obj
    def reject(_):
        raise ValueError('nonfinite JSON value')
    return json.loads(data, object_pairs_hook=pairs, parse_constant=reject)


def safe_path(name):
    require(isinstance(name, str) and name and '\\' not in name and ':' not in name and '\x00' not in name,
            'invalid archive path')
    p = PurePosixPath(name)
    require(bool(p.parts) and not p.is_absolute() and p.as_posix() == name and
            all(part not in ('.', '..') for part in p.parts), 'invalid archive path')
    return name


def verify_members(archive, manifest_sha):
    """Verify a single-root manifest archive; return metadata, never file contents."""
    entries = archive.infolist()
    require(0 < len(entries) <= 10000, 'archive entry limit')
    require(sum(e.file_size for e in entries) <= 2_000_000_000, 'archive size limit')
    names = [safe_path(e.filename) for e in entries]
    require(len(names) == len(set(names)), 'duplicate archive member')
    roots = {n.split('/', 1)[0] for n in names}
    require(len(roots) == 1 and all('/' in n for n in names), 'not one package root')
    require(all(not e.is_dir() and stat.S_IFMT(e.external_attr >> 16) in (0, stat.S_IFREG)
                for e in entries), 'non-regular archive member')
    prefix = roots.pop() + '/'
    manifest_bytes = archive.read(prefix + 'MANIFEST.json')
    require(digest(manifest_bytes) == manifest_sha, 'manifest digest mismatch')
    meta = parse(manifest_bytes)
    require(meta.get('schema') == 'PRIVATE_FFBBP_PACKAGE_1' and
            meta.get('release') == 'PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE', 'wrong package policy')
    files = meta['files']
    require(isinstance(files, dict) and set(names) == {prefix + 'MANIFEST.json'} |
            {prefix + safe_path(p) for p in files}, 'manifest membership mismatch')
    for path, expected in files.items():
        with archive.open(prefix + path) as member:
            actual = hashlib.file_digest(member, 'sha256').hexdigest()
        require(actual == expected, 'manifest member digest mismatch: ' + path)
    return prefix, files


def owner_partition(original, files):
    result = {'unchanged_source': 0, 'separate_parent': 0, 'unresolved': 0}
    for path, expected in original.items():
        safe_path(path)
        if files.get('source/' + path) == expected:
            result['unchanged_source'] += 1
        elif files.get('parent/' + path) == expected:
            result['separate_parent'] += 1
        else:
            result['unresolved'] += 1
    return result


def reason_inventory(catalog, files):
    rows = {}
    plan = {}
    for key, row in sorted(catalog.items()):
        if row['category'] != 'MISSING_ORIGINAL_INPUTS':
            continue
        required = [safe_path(p.removeprefix('runtime/'))
                    for p, check in row['input_checks'].items()
                    if not any(v is True for v in check.values())]
        external = row['external_inputs']
        present = sum(p in files for p in required)
        ext_present = sum(ARCHIVED_EXTERNAL.get(x) in files for x in external)
        count = row['historical_identity_count']
        require(type(count) is int and count > 0, 'invalid historical count')
        plan[key] = [count, sorted(required), sorted(external)]
        complete = present == len(required) and ext_present == len(external)
        rows[key] = {'identities': count, 'named_paths_present': present,
                     'named_paths_required': len(required),
                     'external_candidates_present': ext_present,
                     'external_candidates_required': len(external),
                     'first_prerequisites_located': complete,
                     'new_test_passes': 0}
    require(sum(x['identities'] for x in rows.values()) == 458, 'wrong DEV54 missing-input census')
    require(digest(json.dumps(plan, sort_keys=True, separators=(',', ':')).encode()) ==
            RECOVERY_PLAN_SHA, 'changed DEV54 recovery plan')
    return rows


def audit(archive_path, public_manifest_path, classification_path):
    require(file_digest(archive_path) == R6_SHA, 'R6 archive digest mismatch')
    public_bytes = Path(public_manifest_path).read_bytes()
    require(digest(public_bytes) == PUBLIC_SHA, 'DEV54 source inventory mismatch')
    public = parse(public_bytes)
    require(len(public) == 1690, 'wrong DEV54 source count')
    classification_bytes = Path(classification_path).read_bytes()
    classification = parse(classification_bytes)
    require(classification['historical_identity_total'] == 8028 and
            classification['bindings']['source_sha256'] == PUBLIC_SHA and
            classification['classification_counts']['MISSING_ORIGINAL_INPUTS'] == 458,
            'wrong classification baseline')
    with zipfile.ZipFile(archive_path) as archive:
        prefix, files = verify_members(archive, MANIFEST_SHA)
        require(len(files) == 3138, 'wrong R6 membership count')
        for path, expected in PINS.items():
            require(files.get(path) == expected, 'original pin mismatch: ' + path)
        original = parse(archive.read(prefix + 'records/programme_r93.json'))
        owner = owner_partition(original, files)
        require(len(original) == 2918 and not owner['unresolved'], 'incomplete original owner')
        fixtures = {}
        for line in archive.read(prefix + 'regression/legacy/inputs.sha256').decode().splitlines():
            expected, path = line.split('  ', 1)
            path = safe_path('regression/legacy/' + path)
            require(path not in fixtures and files.get(path) == expected, 'legacy fixture mismatch')
            fixtures[path] = expected
        identities = archive.read(prefix + 'regression/legacy/identities109.txt').decode().splitlines()
        require(len(identities) == len(set(identities)) == 109, 'wrong legacy identity census')
        matches = sum(files.get('source/' + path) == value for path, value in public.items())
        rows = reason_inventory(classification['reason_catalog'], files)
        located = sum(x['identities'] for x in rows.values() if x['first_prerequisites_located'])
    return {'schema': 'FFBBP_DEV55_PRIVATE_RECOVERY_1', 'r6_files_verified': len(files),
            'r6_archive_sha256': R6_SHA, 'r6_manifest_sha256': MANIFEST_SHA,
            'recovery_plan_sha256': RECOVERY_PLAN_SHA,
            'dev54_source_sha256': PUBLIC_SHA, 'original_owner': owner,
            'legacy_fixture_pins_verified': len(fixtures), 'legacy_identities': len(identities),
            'public_source_exact_matches': matches, 'public_source_different_or_absent': len(public)-matches,
            'missing_input_identities': 458, 'first_prerequisites_located_for': located,
            'first_prerequisites_not_fully_located_for': 458-located,
            'reasons': rows, 'new_test_passes': 0, 'independent_acceptance': False,
            'release_authorized': False,
            'scope': 'Archive byte identity and first-prerequisite availability only; no test execution or rights grant.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--public-manifest', type=Path, required=True)
    parser.add_argument('--classification', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.archive, args.public_manifest, args.classification), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
