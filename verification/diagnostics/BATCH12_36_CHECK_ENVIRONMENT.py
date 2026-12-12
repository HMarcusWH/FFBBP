"""Review-only source-to-environment reconciliation; no new proof gate."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys

KINDS = {"theorem": "theorem", "lemma": "theorem", "def": "definition",
         "abbrev": "definition", "structure": "inductive", "inductive": "inductive",
         "class": "inductive", "axiom": "axiom", "opaque": "opaque"}
STANDARD = {"propext", "Quot.sound", "Classical.choice"}


def mask(text):
    """Mask nested comments and quoted strings without changing line positions."""
    out = list(text)
    i, depth, string = 0, 0, False
    while i < len(text):
        pair = text[i:i+2]
        if depth:
            if pair == '/-':
                depth += 1
                n = 2
            elif pair == '-/':
                depth -= 1
                n = 2
            else:
                n = 1
        elif string:
            n = 2 if text[i] == '\\' else 1
            if text[i] == '"':
                string = False
        elif pair == '/-':
            depth = 1
            n = 2
        elif pair == '--':
            j = text.find('\n', i)
            n = (len(text) if j < 0 else j) - i
        elif text[i] == '"':
            string = True
            n = 1
        else:
            i += 1
            continue
        for j in range(i, min(i+n, len(text))):
            if out[j] != '\n':
                out[j] = ' '
        i += n
    if depth or string:
        raise ValueError('Unbalanced comment or string')
    return ''.join(out)


def source_entries(path, text):
    stack, entries = [], []
    module = path.removesuffix('.lean').replace('/', '.')
    for i, line in enumerate(mask(text).splitlines(), 1):
        t = line.strip()
        m = re.fullmatch(r'namespace\s+(\S+)', t)
        if m:
            stack.append(('namespace', m[1]))
            continue
        m = re.fullmatch(r'(?:noncomputable\s+)?section(?:\s+(\S+))?', t)
        if m:
            stack.append(('section', m[1] or ''))
            continue
        m = re.fullmatch(r'end(?:\s+(\S+))?', t)
        if m:
            if not stack or (m[1] and stack[-1][1] != m[1]):
                raise ValueError(f'Unbalanced namespace in {path}:{i}')
            stack.pop()
            continue
        t = re.sub(r'^@\[[^\]]+\]\s*', '', t)
        m = re.match(r'^((?:(?:private|protected|noncomputable|local|scoped|partial|unsafe|nonrec)\s+)*)(theorem|lemma|def|abbrev|structure|inductive|class|axiom|opaque)\s+([^\s(:{\[⟨]+)', t)
        if m:
            name = m[3]
            ns = '.'.join(n for k, n in stack if k == 'namespace')
            full = name[7:] if name.startswith('_root_.') else '.'.join(x for x in (ns, name) if x)
            entries.append((module, full, KINDS[m[2]], bool(re.search(r'\b(private|local)\b', m[1]))))
    if stack:
        raise ValueError(f'Unclosed namespace in {path}')
    return entries


def read_environment(text):
    rows, modules, done = [], [], []
    for line in text.splitlines():
        for prefix, target in [('FFBBP_ENV_ROW ', rows), ('FFBBP_ENV_MODULE ', modules), ('FFBBP_ENV_COMPLETE ', done)]:
            if line.startswith(prefix):
                target.append(json.loads(line[len(prefix):]))
                break
    if done != [len(rows)] or not rows or len(set(modules)) != len(modules):
        raise ValueError('Missing or inconsistent native completion record')
    names = [r['name'] for r in rows]
    if len(set(names)) != len(names):
        raise ValueError('Duplicate native names')
    if any(r['module'] not in modules for r in rows):
        raise ValueError('Unregistered owning module')
    return rows, modules


def classify(axioms):
    return 'empty' if not axioms else 'standard_only' if set(axioms) <= STANDARD else 'additional_trust'


def check_proof_sources(root):
    """Also bind all 51 integrated modules when checking a loose native log."""
    # Sorted relative path -> SHA-256 of exact file bytes at strict 5bc31d4.
    # This verifier also runs on isolated copies with no .git directory.
    digests = {}
    for p in [root / 'FFBBP.lean', *(root / 'FFBBP').rglob('*.lean')]:
        name = p.relative_to(root).as_posix()
        if not p.is_file() or p.resolve() != root.resolve() / name:
            raise ValueError(f'Unexpected proof source {name}')
        digests[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    data = json.dumps(digests, sort_keys=True, separators=(',', ':')).encode()
    if hashlib.sha256(data).hexdigest() != 'c949916b7540ee9cc6c4fb11d32aac4ef855acda8b984f8ce9a88bb23cbc7fcd':
        raise ValueError('Integrated proof sources differ from the strict baseline')


def reconcile(root, text, extension_report=None):
    if extension_report is not None:
        check_proof_sources(root)
    rows, modules = read_environment(text)
    paths = [root / 'FFBBP.lean', *sorted((root / 'FFBBP').rglob('*.lean'))]
    expected_modules = {p.relative_to(root).as_posix().removesuffix('.lean').replace('/', '.') for p in paths}
    source = [e for p in paths for e in source_entries(p.relative_to(root).as_posix(), p.read_text())]
    counts = [sum(e[2] == 'theorem' and not e[3] for e in source),
              sum(e[2] == 'theorem' and e[3] for e in source),
              sum(e[2] != 'theorem' for e in source)]
    problems = []
    if len(set(source)) != len(source):
        problems.append('Duplicate explicit source declarations')
    if extension_report is None and (len(paths) != 49 or counts != [1075, 151, 401]):
        problems.append('Static inventory differs from Batch 12.35')
    if set(modules) != expected_modules:
        problems.append('Imported project module set differs from production paths')
    by_key = collections.defaultdict(list)
    for r in rows:
        by_key[(r['module'], r['user_name'], r['kind'], r['private'])].append(r)
    matches = {e: by_key[e] for e in source}
    unmatched = [e for e, found in matches.items() if len(found) != 1]
    if unmatched:
        problems.append('Explicit declaration mapping missing or ambiguous')
    explicit = {found[0]['name'] for found in matches.values() if len(found) == 1}
    report = (root/'verification/evidence/BATCH12_27_R3_AXIOM_REPORT.txt').read_text()
    if extension_report is not None:
        report += extension_report.read_text()
    report_names = re.findall(r"^'([^']+)' does not depend on any axioms$", report, re.M)
    named = set(report_names)
    if len(report_names) != len(named) or len(named) != len(report.splitlines()):
        problems.append('Malformed or duplicate strict report entries')
    by_name = {r['name']: r for r in rows}
    public_source = {e[1] for e in source if e[2] == 'theorem' and not e[3]}
    named_bad = sorted(n for n in named if n not in by_name or by_name[n]['axioms'] or by_name[n]['kind'] != 'theorem' or by_name[n]['private'] or by_name[n]['unsafe'])
    if named != public_source or named_bad:
        problems.append('Existing strict named theorem correspondence failed')
    # Nonempty dependencies outside the original strict gate are findings, not accepted proofs.
    return {'status': 'PASS_RECONCILIATION' if not problems else 'INCOMPLETE',
            'problems': problems, 'modules': len(modules), 'source_counts': counts,
            'explicit_source_matched': len(source)-len(unmatched), 'unmatched_source': unmatched,
            'named_count': len(named), 'named_bad': named_bad,
            'visible_native_constants': len(rows), 'non_source_matched_constants': len(rows)-len(explicit),
            'by_kind': dict(collections.Counter(r['kind'] for r in rows)),
            'by_axiom_class': dict(collections.Counter(classify(r['axioms']) for r in rows)),
            'nonempty_dependencies': [r for r in rows if r['axioms']],
            'unsafe_constants': [r for r in rows if r['unsafe']]}


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('log', type=Path)
    parser.add_argument('dest', type=Path)
    parser.add_argument('--extension-report', type=Path)
    args = parser.parse_args()
    dest = args.dest
    result = reconcile(args.root, args.log.read_text(), args.extension_report)
    dest.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('nonempty_dependencies', 'unsafe_constants', 'unmatched_source')}, sort_keys=True))
    sys.exit(0 if result['status'] == 'PASS_RECONCILIATION' else 1)
