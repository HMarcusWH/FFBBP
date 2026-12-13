"""Fresh isolated source copies for groups selected from the R94 identity ledger."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
from collections import defaultdict, Counter
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(BASE))
from verify import junit, verify
from ffbbp_build import check, sha, inventory

FIX = HERE/'fixtures'


def selections():
    groups = defaultdict(lambda:defaultdict(set))
    with (BASE/'records/regression.csv').open(newline='') as f:
        for row in csv.DictReader(f):
            group = row['group']
            if group in ('extra_103','extra_http6'):
                group = 'legacy109'
            groups[group][Path(row['receipt']).stem].add(row['local_identity'])
    return groups


def arguments(keys):
    if all(k.startswith('test_r93_custody::') for k in keys):
        return [str(HERE/'test_r93_custody.py')]
    files = set()
    for key in keys:
        module = key.split('::',1)[0].split('.')
        if (len(module)!=2 or module[0] not in ('tests','tests_subset') or
                not module[1].isidentifier() or not module[1].startswith('test_')):
            raise ValueError('unexpected module name')
        files.add('/'.join(module)+'.py')
    return sorted(files)


def isolated_copy(source, destination):
    """Use filesystem copy-on-write where available. Never hard link a writable fixture."""
    if sys.platform.startswith("linux"):
        import fcntl
        try:
            with open(source,'rb') as src, open(destination,'xb') as dst:
                fcntl.ioctl(dst.fileno(),0x40049409,src.fileno()) # FICLONE
            return shutil.copystat(source,destination)
        except OSError:
            pass
    return shutil.copy2(source,destination)


def run(tag,keys,out):
    log = out/(tag+'.log')
    xml = out/(tag+'.xml')
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        staged = root/'source'
        ref = root/'reference'
        ref.mkdir()
        for d in ('r83','r88'):
            for fixture in (HERE/'legacy'/'fixtures'/'r90'/'external'/d/'fixtures').glob('*.json'):
                shutil.copyfile(fixture,ref/fixture.name)
        shutil.copytree(BASE/'source', staged, copy_function=isolated_copy, ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        index = str(next(FIX.glob('*3I3*zip')))
        env = dict(os.environ, PYTHONPATH=str(staged), PYTHONDONTWRITEBYTECODE='1',
                   PYTHONNOUSERSITE='1', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', HF_HUB_OFFLINE='1',
                   OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
                   NUMEXPR_NUM_THREADS='1', FFBBP_N24_INPUT_DIR=str(FIX), N21_INDEXED_ARCHIVE=index,
                   N22_INDEXED_ARCHIVE=index, FFBBP_R93_ROOT=str(staged), FFBBP_R93_REFERENCE=str(ref),
                   D24BT_PHASE2_SOURCE_ROOT=str(staged),
                   FFBBP_P0_N33_DB=str(staged/'evidence/n33/N33_GOVERNED_JOURNAL.sqlite'))
        env.pop('PYTEST_ADDOPTS',None)
        cmd = [sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','--tb=short',
               '--continue-on-collection-errors','--junitxml='+str(xml),'--basetemp='+str(root/'tmp')]
        # The external R93 module must have the same JUnit name everywhere.
        # Pytest otherwise chooses a common ancestor of the package and temporary path.
        if all(k.startswith('test_r93_custody::') for k in keys):
            cmd.append('--rootdir='+str(HERE))
        with log.open('wb') as fh:
            rc = subprocess.call(cmd+arguments(keys),env=env,cwd=staged,stdout=fh,stderr=subprocess.STDOUT)
        observed = junit(xml.read_bytes()) if xml.exists() else {}
    return summary(keys,{k:v[0] for k,v in observed.items()},rc)


def summary(keys,observed,rc):
    results = Counter(observed.values())
    return dict(expected=len(keys),observed=len(observed),returncode=rc,
                missing=sorted(keys-observed.keys()),unexpected=sorted(observed.keys()-keys),
                outcomes=results,all_passed=rc==0 and set(observed)==keys and results=={'passed':len(keys)})


def run_group(name,tag,keys,out):
    if name != 'legacy109':
        return run(tag,keys,out)
    result = subprocess.run([sys.executable,'-I','-B',str(HERE/'legacy'/'run.py')],capture_output=True)
    (out/(tag+'.json')).write_bytes(result.stdout)
    (out/(tag+'.log')).write_bytes(result.stderr)
    entries = json.loads(result.stdout)['identities'] if result.stdout else {}
    return summary(keys,{k:v['outcome'] for k,v in entries.items()},result.returncode)


def source_id():
    return hashlib.sha256(json.dumps(inventory(BASE/'source'),sort_keys=True,
                                     separators=(',',':')).encode()).hexdigest()


def sweep(groups, out, jobs=1):
    before=source_id()
    report = dict(package_manifest_sha256=sha(BASE/'MANIFEST.json'),source_sha256=before,
                  python=sys.version.split()[0],workers=jobs,release_authorized=False,runs={})
    batches=[(name,tag,keys) for name,group in sorted(groups.items()) for tag,keys in sorted(group.items())]
    if len({tag for _,tag,_ in batches})!=len(batches):
        raise ValueError('duplicate regression tags')
    # Start historically expensive tests first so small batches can drain while these run.
    import zipfile
    import xml.etree.ElementTree as ET
    with zipfile.ZipFile(HERE/'receipts.zip') as archive:
        def cost(item):
            filename='local/'+item[1]+'.xml'
            if filename not in archive.namelist():
                return 0
            return float(next(ET.fromstring(archive.read(filename)).iter('testsuite')).attrib.get('time',0))
        batches.sort(key=cost,reverse=True)
    def save():
        tmp=out/'results.tmp'
        tmp.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
        tmp.replace(out/'results.json')
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        future_tags={pool.submit(run_group,name,tag,keys,out):(name,tag,keys)
                     for name,tag,keys in batches}
        for fut in as_completed(future_tags):
            name,tag,keys=future_tags[fut]
            try:
                row=fut.result()
            except Exception as exc:
                row=summary(keys,{},1)
                row['incomplete']=str(exc)
            report['runs'][tag]=row
            save()
            print(len(report['runs']),name,tag,row['returncode'],row['outcomes'],flush=True)
    if source_id()!=before:
        raise ValueError('candidate source changed during suite')
    report['source_unchanged']=True
    save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('group',nargs='?',help='one group name, or all')
    parser.add_argument('--out',type=Path,help='new output directory outside this package')
    parser.add_argument('--jobs',type=int,choices=range(1,9),default=1,help='parallel isolated batches')
    args = parser.parse_args()
    check()
    verify()
    groups = selections()
    if not args.group:
        print(json.dumps({g:sum(map(len,d.values())) for g,d in groups.items()},indent=2))
        return 0
    if args.group!='all' and args.group not in groups:
        parser.error('unknown group')
    if not args.out or args.out.resolve().is_relative_to(BASE):
        parser.error('use --out with a new directory outside the package')
    out = args.out.resolve()
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    report=sweep(groups if args.group=='all' else {args.group:groups[args.group]},out,args.jobs)
    check()
    return 0 if all(r['all_passed'] for r in report['runs'].values()) else 1


if __name__=='__main__':
    raise SystemExit(main())
