"""Reproduce the 92 historical nonpasses, preserving the original verdicts.

Run one explicitly selected lane at a time in its own provisioned environment.
A passed preflight only permits a test attempt. It never asserts verification.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from importlib import metadata, util
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
SOURCE = BASE/'source'
LEGACY = BASE/'regression/legacy'
PLAN = 'f1e9f21ea922dd0ae300b92fdf668785703b8f79da63f5ce6642e921b1a37fde'
LEDGER = '9080f05564267333369aaf2e62ab17db726a016afc3621fef7075be703e9fd20'
R93 = '003bfec5ce666f38cdf83fd4d9ef79ab015198248f677cbdf4112a628ed6a091'
LEGACY_PIN = 'ebe21efb86b7ed00f65819ebe7aa45386e5b314c5731fd87889081c5b3e0b306'
NATIVE = {'u06': 2, 'u08b': 14, 'u08c': 35, 'r01': 3, 'r02': 7, 'r03': 2}
HOST = {'kernel': 10, 'cgroup': 1}
COUNTS = {**NATIVE, **HOST, 'strict': 18, 'assets': 8, 'stack': 5}
# Original input panel, checked against the R02 capture by native_inputs.py.
IMAGES = {
    'astronaut.png': '88431cd9653ccd539741b555fb0a46b61558b301d4110412b5bc28b5e3ea6cb5',
    'camera.png': 'b0793d2adda0fa6ae899c03989482bff9a42d3d5690fc7e3648f2795d730c23a',
    'chelsea.png': '596aa1e7cb875eb79f437e310381d26b338a81c2da23439704a73c4651e8c4bb',
    'coffee.png': 'cc02f8ca188b167c775a7101b5d767d1e71792cf762c33d6fa15a4599b5a8de7',
}
STACKS = {
    'primary': {'python':'3.12.16', 'numpy':'2.3.5', 'scipy':'1.17.0',
                'pytest':'8.4.2', 'pillow':'13.0.0', 'mpmath':'1.3.0'},
    'secondary': {'python':'3.13.5', 'numpy':'2.2.4', 'scipy':'1.15.3',
                  'pytest':'8.4.2', 'pillow':'11.1.0', 'mpmath':'1.3.0'},
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def regular(path):
    require(not path.is_symlink() and not any(p.is_symlink() for p in path.parents),
            'linked input '+path.name)
    require(path.is_file(), 'missing file '+path.name)


def checked(path, expected):
    regular(path)
    require(sha(path)==expected, 'wrong digest '+path.name)


def tree(root, expected):
    """Reject additional executable content, including bytecode, at vendor roots."""
    require(root.is_dir() and not root.is_symlink()
            and not any(p.is_symlink() for p in root.parents), 'invalid root '+root.name)
    seen=set()
    for path in root.rglob('*'):
        require(not path.is_symlink(), 'linked entry '+path.name)
        if path.is_dir():
            continue
        name=path.relative_to(root).as_posix()
        require(name in expected, 'extra entry '+name)
        checked(path, expected[name])
        seen.add(name)
    require(seen==set(expected), 'missing files in '+root.name)
    return len(seen)


def plan():
    checked(HERE/'plan.json', PLAN)
    checked(BASE/'records/regression.csv', LEDGER)
    lanes=json.loads((HERE/'plan.json').read_bytes())['lanes']
    require({k:len(v) for k,v in lanes.items()}==COUNTS,'wrong lane sizes')
    keys=[key for group in lanes.values() for key in group]
    with (BASE/'records/regression.csv').open(newline='') as f:
        earlier={r['local_identity'] for r in csv.DictReader(f) if r['outcome']!='passed'}
    require(len(keys)==len(set(keys))==105 and set(keys)<=earlier,'unexpected identities')
    return lanes


def frozen_source():
    """Bind the unmodified tests, numerical evidence, archived inputs and lockfiles."""
    checked(BASE/'records/programme_r93.json', R93)
    mapping=json.loads((BASE/'records/programme_r93.json').read_bytes())
    require(len(mapping)==2918,'wrong R93 size')
    exempt=sorted(p.relative_to(BASE/'parent').as_posix() for p in (BASE/'parent').rglob('*')
                  if p.is_file() and p.suffix!='.pyc')
    require(hashlib.sha256(json.dumps(exempt,separators=(',',':')).encode()).hexdigest()
            =='ae68da215babbf45070f88c318dfda6ddcd143fa87d23208b911ed8f559acb15','unexpected historical replacements')
    for rel, expected in mapping.items():
        parent=BASE/'parent'/rel
        checked(parent if rel in exempt else SOURCE/rel,expected)
    for lane, keys in plan().items():
        if lane=='cgroup':
            continue
        for module in {key.split('::')[0] for key in keys}:
            rel=module.replace('.','/')+'.py'
            checked(SOURCE/rel, mapping[rel])
    for name in ('U08B_NATIVE_GRAPH_LOCK.json','U08C_BYTETRACK_NATIVE_LOCK.json',
                 'R02_DETECTOR_LOCK.json'):
        checked(SOURCE/'release'/name,mapping['release/'+name])
    checked(SOURCE/'requirements-tested.txt',mapping['requirements-tested.txt'])
    checked(LEGACY/'inputs.sha256',LEGACY_PIN)
    for line in (LEGACY/'inputs.sha256').read_text().splitlines():
        digest, rel=line.split('  ',1)
        checked(LEGACY/rel,digest)
    return mapping


def version(package):
    if package=='python':
        return platform.python_version()
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        # The recorded primary runner can use the retained source checkout of pytest.
        if package=='pytest':
            spec=util.find_spec('_pytest')
            if spec and spec.origin:
                path=Path(spec.origin).with_name('_version.py')
                if path.is_file():
                    m=re.search(r'''^version\s*=\s*["']([.\d]+)["']''', path.read_text(),re.M)
                    if m:
                        return m[1]
        return None


def reference_stack():
    rows=(SOURCE/'requirements-tested.txt').read_text().splitlines()
    return {'python':'3.13.5',**dict(line.split('==',1) for line in rows if '==' in line)}


def locks():
    return [json.loads((SOURCE/'release'/name).read_bytes()) for name in
            ('U08B_NATIVE_GRAPH_LOCK.json','U08C_BYTETRACK_NATIVE_LOCK.json','R02_DETECTOR_LOCK.json')]


def checked_inputs(kind, inputs, graph_root, graph, byte, model):
    if kind=='graph':
        require(graph_root is not None, 'graph root required')
        members={p:v for entries in graph['packages'].values() for p,v in entries.items()}
        tree(graph_root,members)
        return {k:len(entries) for k,entries in graph['packages'].items()}
    require(inputs is not None, 'checked detector/tracker inputs required')
    if kind=='tracker':
        checked(inputs/'U08C_NATIVE_RUNTIME.zip',byte['runtime_archive_sha256'])
        files={root+'/'+k:v for root,entry in byte['root_manifests'].items() for k,v in entry.items()}
        return {'tracker_files':tree(inputs/'native',files)}
    require(kind=='detector','unknown input type')
    checkpoint=inputs/'checkpoint.pth'
    regular(checkpoint)
    require(checkpoint.stat().st_size==model['checkpoint_bytes'],'checkpoint size')
    checked(checkpoint,model['checkpoint_sha256'])
    return {'checkpoint_sha256':model['checkpoint_sha256'],
            'detector_files':tree(inputs/'runtime',model['runtime_members']),
            'images':tree(inputs/'images',IMAGES)}


def preflight(lanes, stack, inputs=None, graph_root=None):
    frozen_source()
    graph,byte,model=locks()
    reference=reference_stack()
    target=reference if stack=='reference' else STACKS[stack]
    host={'system':platform.system(),'machine':platform.machine(),'implementation':platform.python_implementation(),
          'root':getattr(os,'geteuid',lambda:None)()==0,
          'cgroup_v2':Path('/sys/fs/cgroup/cgroup.controllers').is_file(),
          'network_namespace':Path('/proc/self/ns/net').exists()}
    report={'schema':'FFBBP_R3_PREFLIGHT_V1','plan_sha256':PLAN,'r93_sha256':R93,'host':host,
            'profile':stack,'inputs':{},'lanes':{},'release_authorized':False,
            'acceptance_changed':False,'tests_executed':False}
    detected={}
    for lane in lanes:
        reasons=[]
        needs=set()
        pins=target.copy()
        if host['system']!='Linux' or host['machine']!=byte['machine'] or host['implementation']!='CPython':
            reasons.append('requires CPython on Linux '+byte['machine'])
        if lane in NATIVE:
            pins={**reference,'torch':byte['torch_version']}
            if lane in ('r02','r03'):
                pins.update(model['host_versions'])
            if lane=='u08b':
                needs.add('graph')
                pins['torch']=graph['torch_version']
            if stack!='reference':
                reasons.append('use reference profile')
            if host['root']:
                reasons.append('dedicated unprivileged process required')
        if lane in ('r02','r03','assets'):
            needs.add('detector')
        if lane in ('r01','r03','u08c','assets'):
            needs.add('tracker')
        if lane=='stack' and stack!='secondary':
            reasons.append('use secondary profile')
        if lane=='kernel':
            if not (host['root'] and host['network_namespace']):
                reasons.append('dedicated privileged Linux namespace test host required')
            if not os.access('/usr/bin/unshare',os.X_OK):
                reasons.append('unshare missing')
            from ctypes.util import find_library
            if find_library('seccomp') is None:
                reasons.append('libseccomp missing')
        if lane=='cgroup' and not host['cgroup_v2']:
            reasons.append('requires actual non-delegated cgroup v2 mount')
        for name,expected in pins.items():
            if name not in detected:
                detected[name]=version(name)
            if detected[name]!=expected:
                reasons.append(name+' expected '+expected)
        for kind in sorted(needs):
            if kind not in report['inputs']:
                try:
                    result=checked_inputs(kind,inputs,graph_root,graph,byte,model)
                    report['inputs'][kind]={'verified':True,**result}
                except (ValueError,OSError) as exc:
                    report['inputs'][kind]={'verified':False,'reason':str(exc)}
            if not report['inputs'][kind]['verified']:
                reasons.append('unverified '+kind+' inputs')
        report['lanes'][lane]={'count':COUNTS[lane],'ready':not reasons,'blockers':reasons}
    report['detected']=detected
    report['ready']=all(r['ready'] for r in report['lanes'].values())
    return report


def environment(lane, staged, root, inputs, graph_root):
    env={k:v for k,v in os.environ.items() if k in ('PATH','LANG','LC_ALL','TZ')}
    env.update(HOME=str(root),TMPDIR=str(root),PYTHONPATH=str(staged),PYTHONNOUSERSITE='1',
               PYTHONDONTWRITEBYTECODE='1',PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',HF_HUB_OFFLINE='1',
               OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',
               FFBBP_R92_PARENT_WORK_ROOT=str(root),FFBBP_P0_N33_DB=str(staged/'evidence/n33/N33_GOVERNED_JOURNAL.sqlite'))
    if lane in ('assets','u08c','r01','r03'):
        env['U08C_RUNTIME_ARCHIVE']=str(inputs/'U08C_NATIVE_RUNTIME.zip')
        if lane!='assets':
            env['U08C_NATIVE_PROCESS']='1'
        for name in ('bytetrack','lap','thop','bbox'):
            env['U08C_'+name.upper()+'_ROOT']=str(inputs/'native'/name)
    if lane in ('assets','r02','r03'):
        env.update(R02_NATIVE_ROOT=str(inputs/'runtime'),R02_CHECKPOINT=str(inputs/'checkpoint.pth'),
                   R02_IMAGE_ROOT=str(inputs/'images'))
    if lane=='u08b':
        env.update(U08B_PYG_ROOT=str(graph_root),U08B_XXHASH_ROOT=str(graph_root))
    return env


def classify(keys, observed, rc):
    require(set(observed)==set(keys),'missing or unexpected identities')
    counts=Counter(r[0] for r in observed.values())
    require(set(counts)<={'error','failed','skipped','passed'},'unknown result')
    return {'outcomes':dict(sorted((k,v[0]) for k,v in observed.items())),
            'counts':dict(counts),'returncode':rc,
            'passed':rc==0 and counts=={'passed':len(keys)}}


def execute(report, lane, inputs, graph_root, out):
    require(report['ready'] and report['lanes'][lane]['ready'],'failed preflight')
    require(not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(BASE),
            'use a new path outside this package')
    sys.path.insert(0,str(BASE/'regression'))
    import run as historical
    historical.check()
    sid=historical.source_id()
    out.mkdir(mode=0o700,parents=True)
    keys=plan()[lane]
    with tempfile.TemporaryDirectory(prefix='r3-') as tmp:
        root=Path(tmp)
        stage=root/'r93/source'
        if lane=='cgroup':
            for sub in (LEGACY/'fixtures').iterdir():
                shutil.copytree(sub,root/sub.name)
        shutil.copytree(SOURCE,stage,copy_function=historical.isolated_copy,
                        ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        if lane=='kernel':
            # Allow the existing test worker's group to traverse this private
            # copy without opening host files or the pytest scratch directory.
            os.chown(root,-1,65534)
            root.chmod(0o710)
        if lane=='cgroup':
            tests=root/'r93/tests'
            selectors=[str(tests/'test_r92_process.py')+'::Process::'+keys[0].split('::')[1]]
            cwd=tests
        else:
            selectors=[module.replace('.','/')+'.py::'+func
                       for module,func in (k.split('::',1) for k in keys)]
            cwd=stage
        xml=out/'tests.xml'
        cmd=[sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','--tb=short',
             '--rootdir='+str(cwd),'--junitxml='+str(xml),*selectors]
        with (out/'run.log').open('xb') as log:
            rc=subprocess.call(cmd,cwd=cwd,env=environment(lane,stage,root,inputs,graph_root),
                               stdout=log,stderr=subprocess.STDOUT)
        verdict=classify(keys,historical.junit(xml.read_bytes()),rc)
    historical.check()
    require(sid==historical.source_id(),'source changed')
    require(report==preflight([lane],report['profile'],inputs,graph_root),'environment or inputs changed')
    result={'lane':lane,'preflight':report,'source_sha256':sid,
            'test_xml_sha256':sha(xml),'run_log_sha256':sha(out/'run.log'),
            'release_authorized':False,'acceptance_changed':False,**verdict}
    (out/'result.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile',choices=['primary','secondary','reference'],default='primary')
    parser.add_argument('--lane',choices=sorted(COUNTS))
    parser.add_argument('--inputs',type=Path,help='directory prepared by regression/native_inputs.py')
    parser.add_argument('--graph-root',type=Path,help='parent of torch_geometric/ and xxhash/')
    parser.add_argument('--execute',type=Path,metavar='OUT',help='attempt selected tests and save separate receipts')
    args=parser.parse_args()
    if args.execute and not args.lane:
        parser.error('--execute requires one explicit --lane')
    inputs=args.inputs.absolute() if args.inputs else None
    graph=args.graph_root.absolute() if args.graph_root else None
    report=preflight([args.lane] if args.lane else COUNTS,args.profile,inputs,graph)
    if not report['ready'] or not args.execute:
        print(json.dumps(report,indent=2,sort_keys=True))
        return 0 if report['ready'] else 2
    result=execute(report,args.lane,inputs,graph,args.execute.absolute())
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0 if result['passed'] else 1


if __name__=='__main__':
    try:
        sys.exit(main())
    except (ValueError,OSError,KeyError) as exc:
        print('Compatibility run refused. '+str(exc),file=sys.stderr)
        sys.exit(2)
