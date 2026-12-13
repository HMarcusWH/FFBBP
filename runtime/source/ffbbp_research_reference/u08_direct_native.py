#!/usr/bin/env python3
"""Direct original Evaluator API control. Does not import FFBBP adapter code."""
from pathlib import Path
import argparse,hashlib,json,sys
import numpy as np

def main():
    a=argparse.ArgumentParser();a.add_argument('--bundle',required=True);a.add_argument('--native',required=True)
    a.add_argument('--lock',required=True);a.add_argument('--out',required=True);args=a.parse_args()
    root=Path(args.bundle);native=Path(args.native).resolve();lock=json.loads(Path(args.lock).read_text())
    for rel,h in lock['members'].items():
        assert hashlib.sha256((native/rel).read_bytes()).hexdigest()==h
    for name,builtin in [('float',float),('int',int)]:
        if name not in np.__dict__:setattr(np,name,builtin)
        assert np.__dict__[name] is builtin
    sys.path.insert(0,str(native));import trackeval
    assert Path(trackeval.__file__).resolve()==native/'trackeval/__init__.py'
    manifest=json.loads((root/'bundle.json').read_text())
    ds=trackeval.datasets.MotChallenge2DBox({'GT_FOLDER':str(root/'evaluator_only/gt'),
      'TRACKERS_FOLDER':str(root/'evaluator_only/trackers'),'OUTPUT_FOLDER':None,
      'SKIP_SPLIT_FOL':True,'BENCHMARK':'MOT17','SPLIT_TO_EVAL':'train',
      'TRACKERS_TO_EVAL':['ARCHIVED_REFERENCE'],'CLASSES_TO_EVAL':['pedestrian'],
      'PRINT_CONFIG':False,'DO_PREPROC':True,'INPUT_AS_ZIP':False,
      'SEQ_INFO':{x['sequence']['name']:x['sequence']['frames'] for x in manifest['sequences']}})
    ev=trackeval.Evaluator({'USE_PARALLEL':False,'PRINT_RESULTS':False,'PRINT_CONFIG':False,'TIME_PROGRESS':False,
      'OUTPUT_SUMMARY':False,'OUTPUT_DETAILED':False,'PLOT_CURVES':False,'LOG_ON_ERROR':None,'BREAK_ON_ERROR':True})
    results,messages=ev.evaluate([ds],[trackeval.metrics.HOTA(),trackeval.metrics.CLEAR({'PRINT_CONFIG':False,'THRESHOLD':.5}),
                                     trackeval.metrics.Identity({'PRINT_CONFIG':False,'THRESHOLD':.5})])
    def convert(x):
        if isinstance(x,np.ndarray):return x.tolist()
        if isinstance(x,np.generic):return x.item()
        if isinstance(x,dict):return {k:convert(v) for k,v in x.items()}
        if isinstance(x,(tuple,list)):return [convert(v) for v in x]
        return x
    assert messages['MotChallenge2DBox']['ARCHIVED_REFERENCE']=='Success'
    out=Path(args.out)
    if out.exists():raise ValueError('no overwrite')
    out.write_text(json.dumps(convert(results['MotChallenge2DBox']['ARCHIVED_REFERENCE']),sort_keys=True,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
