"""Actual retained TrackEval execution in an explicitly separate, trusted process.

Only the two documented, removed NumPy aliases are restored process-locally.
Metric, dataset preprocessing and assignment algorithms are not replaced or edited.
"""
from __future__ import annotations
from pathlib import Path, PurePosixPath
import csv, hashlib, importlib, json, math, os, subprocess, sys, time
from collections import Counter
from ffbbp.common import Refusal, BudgetExceeded, plain, digest, write_json
from ffbbp.u08_mot_data import verify_bundle, require_sha


def verify_native(root: str|Path, lock: dict) -> None:
    root=Path(root).resolve()
    if lock.get('schema')!='U08_TRACKEVAL_SOURCE_LOCK_V1':raise Refusal('unknown native lock')
    require_sha(lock['archive_sha256'])
    expected=lock['members']
    actual={str(p.relative_to(root)).replace(os.sep,'/') for p in root.rglob('*')
            if p.is_file() and '__pycache__' not in p.parts}
    if actual!=set(expected):raise Refusal('native source membership changed')
    for rel,h in expected.items():
        p=PurePosixPath(rel)
        if p.is_absolute() or '..' in p.parts or '\\' in rel:raise Refusal('unsafe native lock path')
        f=root/rel
        if f.is_symlink() or hashlib.sha256(f.read_bytes()).hexdigest()!=require_sha(h):
            raise Refusal('native source bytes changed: '+rel)
    if not any('license' in n.lower() for n in expected):raise Refusal('native license absent')


def load_native(root: str|Path, lock: dict):
    if os.environ.get('FFBBP_U08_NATIVE_CHILD')!='1':
        raise Refusal('native evaluation requires its dedicated process')
    verify_native(root,lock)
    import numpy as np
    aliases={}
    for name,value in [('float',float),('int',int)]:
        if name in np.__dict__ and np.__dict__[name] is not value:
            raise Refusal('unexpected existing NumPy legacy alias')
        if name not in np.__dict__:setattr(np,name,value);aliases[name]=value.__name__
    root=Path(root).resolve()
    sys.path.insert(0,str(root))
    native=importlib.import_module('trackeval')
    if Path(native.__file__).resolve()!=root/'trackeval/__init__.py':
        raise Refusal('native import shadowed by a different module')
    return native,aliases


def _assert_finite(value):
    if isinstance(value,dict):
        for x in value.values():_assert_finite(x)
    elif isinstance(value,list):
        for x in value:_assert_finite(x)
    elif type(value) in (int,float) and not math.isfinite(value):
        raise Refusal('nonfinite native metric')


def evaluate_bundle(bundle_root: str|Path, expected_bundle_digest: str,
                    native_root: str|Path, lock: dict, *, max_similarity_pairs: int=50000000)->dict:
    if type(max_similarity_pairs)is not int or max_similarity_pairs<1:
        raise Refusal('invalid similarity-work limit')
    manifest=verify_bundle(bundle_root,expected_bundle_digest)
    root=Path(bundle_root).resolve();native,aliases=load_native(native_root,lock)
    config={'GT_FOLDER':str(root/'evaluator_only/gt'),
        'TRACKERS_FOLDER':str(root/'evaluator_only/trackers'),
        'OUTPUT_FOLDER':None,'SKIP_SPLIT_FOL':True,'BENCHMARK':'MOT17','SPLIT_TO_EVAL':'train',
        'TRACKERS_TO_EVAL':['ARCHIVED_REFERENCE'],'CLASSES_TO_EVAL':['pedestrian'],
        'PRINT_CONFIG':False,'DO_PREPROC':True,'INPUT_AS_ZIP':False,
        'SEQ_INFO':{x['sequence']['name']:x['sequence']['frames'] for x in manifest['sequences']}}
    ds=native.datasets.MotChallenge2DBox(config)
    metrics=[native.metrics.HOTA(),native.metrics.CLEAR({'PRINT_CONFIG':False,'THRESHOLD':.5}),
             native.metrics.Identity({'PRINT_CONFIG':False,'THRESHOLD':.5}),native.metrics.Count()]
    results={};audit=[];used=0
    for name in sorted(config['SEQ_INFO']):
        def frame_counts(path):
            with path.open() as f:return Counter(int(float(r[0])) for r in csv.reader(f) if r)
        gc=frame_counts(root/f'evaluator_only/gt/{name}/gt/gt.txt')
        tc=frame_counts(root/f'evaluator_only/trackers/ARCHIVED_REFERENCE/data/{name}.txt')
        pairs=sum(v*tc.get(k,0) for k,v in gc.items());used+=pairs
        if used>max_similarity_pairs:raise BudgetExceeded('declared similarity-pair work limit exceeded')
        raw=ds.get_raw_seq_data('ARCHIVED_REFERENCE',name)
        data=ds.get_preprocessed_seq_data(raw,'pedestrian')
        results[name]={'pedestrian':{m.get_name():m.eval_sequence(data) for m in metrics}}
        audit.append({'sequence':name,'raw_truth_rows':sum(map(len,raw['gt_ids'])),
            'raw_prediction_rows':sum(map(len,raw['tracker_ids'])),
            'evaluated_truth_rows':int(data['num_gt_dets']),
            'evaluated_prediction_rows':int(data['num_tracker_dets']),
            'frames':int(data['num_timesteps']),'similarity_pairs':pairs})
    results['COMBINED_SEQ']={'pedestrian':{m.get_name():m.combine_sequences(
        {n:r['pedestrian'][m.get_name()] for n,r in results.items()}) for m in metrics}}
    results=plain(results)
    _assert_finite(results)
    # Refuse accepted output when an input or executable member changed during evaluation.
    verify_bundle(root,expected_bundle_digest);verify_native(native_root,lock)
    import scipy,numpy
    result={'schema':'U08_NATIVE_TRACKEVAL_RESULT_V1','profile':manifest['profile'],
        'bundle_digest':expected_bundle_digest,'native_archive_sha256':lock['archive_sha256'],
        'native_tree_digest':digest(lock['members']),'metrics':results,'preprocessing':audit,
        'native_config':{k:v for k,v in config.items() if k not in ('GT_FOLDER','TRACKERS_FOLDER')},
        'environment':{'python':sys.version.split()[0],'numpy':numpy.__version__,'scipy':scipy.__version__,
           'compatibility_aliases':aliases,'legacy_alias_semantics':'numpy.float=float; numpy.int=int'},
        'work':{'similarity_pairs':used,'max_similarity_pairs':max_similarity_pairs,'os_resource_enforcement':False},
        'scope':{'actual_native_code_executed':True,'native_code_modified':False,
          'data_kind':manifest['data_kind'],
          'development_only':True,'detector_or_tracker_run':False,
          'new_ffbbp_tracking_performance_claim':False,'independent_physical_sequences':len({s['physical_sequence'] for s in manifest['sequences']}),
          'evaluated_detector_views':len(manifest['sequences']),'input_roles_separated':True,
          'hostile_worker_isolation':False,'physical_source_calibration':False,
          'commercial_rights_accepted':False,'programme_release':'DENY_FULL_RELEASE'}}
    result['content_digest']=digest(result)
    return result


def run_native_job(source_root: str|Path,bundle_root: str|Path,bundle_digest: str,
                   native_root: str|Path,lock_path: str|Path,out: str|Path,
                   *,timeout_seconds:float=240.,max_similarity_pairs:int=50000000)->dict:
    if type(timeout_seconds) not in (int,float) or not math.isfinite(timeout_seconds) or not 0<timeout_seconds<=1200:
        raise Refusal('invalid native timeout')
    if type(max_similarity_pairs)is not int or max_similarity_pairs<1:
        raise Refusal('invalid similarity-work limit')
    out=Path(out)
    if out.exists():raise Refusal('fresh run directory required')
    out.mkdir(parents=True)
    source_root=Path(source_root).resolve()
    request={'schema':'U08_NATIVE_EVALUATION_REQUEST_V1','bundle_root':str(Path(bundle_root).resolve()),
        'bundle_digest':require_sha(bundle_digest),'native_root':str(Path(native_root).resolve()),
        'lock':json.loads(Path(lock_path).read_text()),'max_similarity_pairs':max_similarity_pairs,'result_path':str((out/'result.json').resolve())}
    request['content_digest']=digest(request);write_json(out/'request.json',request)
    cmd=[sys.executable,'-I','-B',str(source_root/'scripts/u08_native_evaluator.py'),str((out/'request.json').resolve())]
    env=os.environ.copy();env.update(FFBBP_U08_NATIVE_CHILD='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',
                                    PYTHONDONTWRITEBYTECODE='1')
    write_json(out/'command.json',{'argv':cmd,'timeout_seconds':timeout_seconds,'separate_process':True,
        'os_sandbox':False,'env_overrides':{'FFBBP_U08_NATIVE_CHILD':'1','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}})
    start=time.monotonic(); timedout=False
    with (out/'stdout.txt').open('wb') as so,(out/'stderr.txt').open('wb') as se:
        try:
            completed=subprocess.run(cmd,cwd=out.resolve(),env=env,stdout=so,stderr=se,timeout=timeout_seconds)
            code=completed.returncode
        except subprocess.TimeoutExpired:
            code=None;timedout=True
    receipt={'schema':'U08_NATIVE_PROCESS_TERMINAL_V1','exit_code':code,'timed_out':timedout,
             'elapsed_seconds':time.monotonic()-start,'request_digest':request['content_digest']}
    write_json(out/'terminal.json',receipt)
    if code!=0 or timedout:raise Refusal('native worker failed; raw terminal and diagnostics retained')
    try:result=json.loads((out/'result.json').read_text())
    except (OSError,ValueError) as exc:raise Refusal('native worker result absent or malformed') from exc
    claimed=result.pop('content_digest',None)
    if digest(result)!=claimed or result['bundle_digest']!=bundle_digest:
        raise Refusal('native result identity mismatch')
    result['content_digest']=claimed
    verify_bundle(bundle_root,bundle_digest)
    if result['scope']['programme_release']!='DENY_FULL_RELEASE':raise Refusal('unauthorized promotion')
    return result
