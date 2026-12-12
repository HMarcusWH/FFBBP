#!/usr/bin/env python3
"""Local entry point for the private FFBBP research build of 12 December 2026."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT/'source'
RECORDS = ROOT/'records'
POLICY = 'PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def inventory(root):
    payload = {}
    for p in root.rglob('*'):
        if p.is_symlink():
            raise ValueError(f'links are not part of this package: {p.relative_to(root)}')
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if rel.as_posix() == 'MANIFEST.json':
            continue
        # Ignore only interpreter caches. No editable input or output belongs here.
        if '__pycache__' in rel.parts and rel.suffix == '.pyc':
            continue
        payload[rel.as_posix()] = sha(p)
    return dict(sorted(payload.items()))


def check(root=ROOT):
    data = json.loads((root/'MANIFEST.json').read_bytes())
    current = inventory(root)
    expected = data['files']
    if (data.get('schema') != 'PRIVATE_FFBBP_PACKAGE_1' or data.get('release') != POLICY
            or not expected or expected != current):
        bad = sorted(k for k in set(expected)|set(current) if expected.get(k) != current.get(k))
        raise ValueError('package identity mismatch ' + repr(bad[:8]))
    return len(current)


def stage_parent(out):
    original = json.loads((RECORDS/'programme_r93.json').read_bytes())
    if out.exists() or out.is_symlink() or out.resolve().is_relative_to(ROOT):
        raise ValueError('use a new path outside this package')
    if len(original) != 2918:
        raise ValueError('source identity')
    out = out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as work:
        stage = Path(work)/'R93'
        for name, hexdigest in original.items():
            dest = stage/name
            if not dest.resolve().is_relative_to(stage):
                raise ValueError('unsafe path')
            src = ROOT/'parent'/name
            if not src.is_file():
                src = SOURCE/name
            if sha(src) != hexdigest:
                raise ValueError('incorrect parent ' + name)
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src, dest)
        if inventory(stage) != original:
            raise ValueError('reconstructed bytes differ')
        stage.rename(out)
    return {'reconstructed_parent':len(original), 'source_map_sha256':sha(RECORDS/'programme_r93.json')}


PREVIOUS_SHA = '27cf9fac083c55f6fd35c3493a64c197ed812e48d4039004f7f2530cc6fe19a4'


R2_SHA = 'd90451029a4b9a03d93b87719ee1985c874b2b0e985d2aa0d645c986ca875800'


def stage_previous(out):
    return _restore_verifier(out, 'delta.zip', PREVIOUS_SHA, 3048)


def _restore_verifier(out, archive_name, expected_sha, count_expected):
    """Recover the original verifier for historical V1 receipts with its original inputs."""
    if out.exists() or out.is_symlink() or out.resolve().is_relative_to(ROOT):
        raise ValueError('use a new path outside this package')
    out = out.resolve()
    out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(ROOT/'previous'/archive_name) as archive, tempfile.TemporaryDirectory(dir=out.parent) as work:
        old_manifest = archive.read('MANIFEST.json')
        if hashlib.sha256(old_manifest).hexdigest() != expected_sha:
            raise ValueError('wrong previous manifest')
        original = json.loads(old_manifest)['files']
        current = json.loads((ROOT/'MANIFEST.json').read_bytes())['files']
        differences = {k for k,v in original.items() if current.get(k) != v}
        members = archive.namelist()
        if len(set(members)) != len(members) or set(members) != differences | {'MANIFEST.json'}:
            raise ValueError('incorrect delta membership')
        stage = Path(work)/'previous'
        stage.mkdir()
        (stage/'MANIFEST.json').write_bytes(old_manifest)
        for name, digest in original.items():
            dest = stage/name
            if not dest.resolve().is_relative_to(stage):
                raise ValueError('unsafe path')
            dest.parent.mkdir(parents=True, exist_ok=True)
            if name in differences:
                dest.write_bytes(archive.read(name))
            else:
                shutil.copyfile(ROOT/name,dest)
            if sha(dest)!=digest:
                raise ValueError('incorrect previous bytes '+name)
        count = check(stage)
        if count!=count_expected:
            raise ValueError('unexpected previous membership')
        stage.rename(out)
    return dict(reconstructed_previous=count, manifest_sha256=expected_sha, release_authorized=False)


def read(name):
    return json.loads((RECORDS/(name+'.json')).read_bytes())


def describe():
    s = read('science_receipt')
    d = read('dynamic')
    b = read('bounds')
    a = read('privacy_audit')
    r = read('runtime_demo')
    p = read('programme')
    precision = read('precision')
    axes = [i for row in b['cases'].values() for i in row['enclosure']['positive_axes']]
    shared = b['cases']['SHARED_NB_NONLINEAR_O']['enclosure']
    if (p['policy'] != POLICY or p['independent_acceptances'] or b['full_release_authorized']
            or a['full_release_authorized'] or not all(i['use']=='SPLIT_INTERVAL_ONLY' for i in axes)
            or s['independent_study'] or d['limits']['release'] != 'DENY_FULL_RELEASE'
            or r['journey'][0]['positive_axis'] != {k:v for k,v in shared['positive_axes'][0].items() if k != 'diagnostics'}
            or r['journey'][0]['source_digest'] != shared['source_digest']):
        raise ValueError('incompatible scopes or authority')
    return {'policy':POLICY,'verified_records_only':True,'U07':dict(
            cases=len(b['cases']), smooth_output_maximum_errors=b['maxima'],
            axes=len(axes), prior_sign_estimates_outside=sum(x['diagnostics']['legacy_gate']=='OUTSIDE' for x in axes),
            shared_mean=r['journey'][0]['mean'], shared_P_X_positive=shared['positive_axes'][0]['probability_interval']),
            'three_scan': {key:precision[key] for key in ('b15_historical_decision','b16_disposition',
                            'b16_decimal_evidence_width','per_route_leaves')},
            'durable_generations':r['replay']['verified_generations'],
            'dynamic_trials':sum(len(row['seeds']) for row in d['matched_target_work']),
            'finite_histories':sum(v['native_histories_checked'] for v in s['finite'].values()),
            'external_inputs':{k:v['status'] for k,v in a['intake']['tracks'].items()},
            'inherited_development_runs': read('regression')['selected'],
            'independent_acceptances':0,'unqualified_requirements':len(p['remaining'])}


def review_packet():
    """Index the evidence required from independent parties. This cannot grant approval."""
    from ffbbp import advance_privacy_r97 as intake
    from scripts import advance_programme
    advance_programme.run()
    raw = (RECORDS/'privacy_r97_requirements.json').read_bytes()
    requirements = intake.requirements(raw)
    status = intake.empty_report(raw)
    groups = {g:dict(signers=list(intake.ROLE_MAP[g]), role=row['role'],
                     exclusions=row['cannot_substitute'],
                     slots=[{'id':f'{g}.{i:02}', 'requirement':text, 'attachment_sha256':None}
                            for i,text in enumerate(row['required_return'],1)])
              for g,row in requirements.items()}
    ordered = sorted(read('programme')['tasks'], key=lambda row:row['topological_index'])
    tasks = [dict(id=row['id'], owner=row['owner'], status=row['status'],
                  steps=[sub['id'] for sub in row['subtasks']], disposition=None)
             for row in ordered]
    if (len(tasks) != 74 or len({t['id'] for t in tasks}) != 74 or
            sum(len(t['steps']) for t in tasks)!=370 or
            any(t['status']!='OPEN_UNQUALIFIED' for t in tasks) or
            sum(len(x['slots']) for x in groups.values())!=24):
        raise ValueError('review inventory mismatch')
    return dict(schema='PRIVATE_REVIEW_PREPARATION_1', policy=POLICY,
                manifest_sha256=sha(ROOT/'MANIFEST.json'),
                programme_sha256=sha(RECORDS/'programme.json'),
                wheel_sha256=read('wheel-smoke')['wheel_sha256'],
                checklist_sha256=intake.REQUIREMENTS_SHA256, checkpoint_sha256=intake.CHECKPOINT_SHA256,
                tracks=groups, tasks=tasks, intake_status=status,
                release_authorized=False, independent_acceptances=0)


def replay():
    from scripts import (advance_bounds, advance_programme, advance_programme_supplement,
                         advance_runtime, advance_dynamic_study, advance_privacy, advance_hermite,
                         advance_precision)
    from ffbbp import advance_science_design, advance_conformance
    from ffbbp.common import canonical
    advance_programme.run()
    advance_programme_supplement.run()
    executed = []
    calls = [
        ('hermite', advance_hermite.run),
        ('precision', advance_precision.run),
        ('runtime_demo', advance_runtime.demo),
        ('bounds', advance_bounds.run),
        ('science_receipt', lambda:json.loads(advance_science_design.serialized(advance_science_design.run()))),
        ('dynamic', advance_dynamic_study.run),
        ('privacy_audit', lambda:advance_privacy.audit((RECORDS/'privacy_r97_requirements.json').read_bytes(), SOURCE)),
        ('conformance', advance_conformance.run)]
    for name, fn in calls:
        print('Recomputing', name, file=sys.stderr, flush=True)
        if canonical(fn()) != canonical(read(name)):
            raise ValueError('different local result for '+name+' (including environment fields)')
        executed.append(name)
    return dict(recomputed=executed,programme_rebuilt_in_memory=True,release=POLICY)


def main():
    sys.dont_write_bytecode = True
    for var in ['OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS']:
        os.environ[var]='1'
    sys.path.insert(0,str(SOURCE))
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest='op',required=True)
    for name in ['check','status','test','demo','replay','review-packet','require-release']:
        cmd.add_parser(name)
    for name in ['parent','previous','r2']:
        cmd.add_parser(name).add_argument('out',type=Path)
    opt = cli.parse_args()
    size = check()
    if opt.op == 'test':
        env = dict(os.environ,PYTHONPATH=str(SOURCE),PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
        return subprocess.call([sys.executable,'-B','-m','unittest','discover','-s','tests','-v'],
                               env=env,cwd=ROOT)
    if opt.op == 'check':
        from scripts import advance_programme, advance_programme_supplement
        report = advance_programme.run()
        advance_programme_supplement.run()
        sys.path.insert(0,str(ROOT/'regression'))
        from verify import verify
        report.update(package_files=size, inherited_development_runs=verify(), release_authorized=False)
    elif opt.op=='review-packet':
        report=review_packet()
    elif opt.op=='status':
        report=describe()
    elif opt.op=='demo':
        from scripts.advance_runtime import demo
        report=demo()
    elif opt.op=='replay':
        report=replay()
    elif opt.op=='previous':
        report=stage_previous(opt.out)
    elif opt.op=='r2':
        report=_restore_verifier(opt.out, 'r2.zip', R2_SHA, 3094)
    elif opt.op=='parent':
        report=stage_parent(opt.out)
    else:
        print(POLICY, file=sys.stderr)
        return 2
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError,ValueError,TypeError,KeyError,ImportError,zipfile.BadZipFile) as e:
        print(f'Check refused: {e}',file=sys.stderr)
        raise SystemExit(1)
