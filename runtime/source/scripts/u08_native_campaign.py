#!/usr/bin/env python3
"""Frozen no-tuning public-detection comparator run and separate native evaluation."""
import argparse, json, zipfile, os, sys, subprocess, time
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import asdict
from ffbbp.common import write_json
from ffbbp.u08_mot_native import SequenceInfo, ComparatorConfig, public_detections, run_stonesoup, mot_result_bytes, evaluate_trackeval, sha256

def stamp():return datetime.now(timezone.utc).isoformat()
def tree(root):return {p.relative_to(root).as_posix():sha256(p.read_bytes()) for p in root.rglob('*.py') if p.is_file()}

def worker(a):
    config=json.loads(Path(a.config).read_text());root=Path(a.out);info=SequenceInfo.parse((root/'observations'/a.sequence/'seqinfo.ini').read_bytes())
    raw=(root/'observations'/a.sequence/'det.txt').read_bytes()
    fs=public_detections(raw,info,config['sequences'][a.sequence]['detection_sha256'])
    r=run_stonesoup(fs,info,ComparatorConfig(**config['comparator_config']),a.stonesoup,config['stonesoup_python_manifest'])
    dest=root/'predictions'/'stonesoup'/'data';dest.mkdir(parents=True,exist_ok=True)
    (dest/(a.sequence+'.txt')).write_bytes(mot_result_bytes(r.pop('output_rows'),info))
    r['prediction_sha256']=sha256((dest/(a.sequence+'.txt')).read_bytes());r['detection_sha256']=sha256(raw)
    write_json(root/'predictions'/(a.sequence+'_receipt.json'),r)

def evaluate(a):
    root=Path(a.out);contract=json.loads(Path(a.config).read_text())
    infos=[SequenceInfo(**v['info']) for v in contract['sequences'].values()]
    r=evaluate_trackeval(a.trackeval,contract['trackeval_python_manifest'],root/'evaluator_only',root/'predictions',infos)
    write_json(root/'EVALUATION.json',r)

def invoke(argv,cwd,root,name):
    log=root/'logs'/name;log.mkdir(parents=True,exist_ok=False)
    start=time.monotonic();e=os.environ.copy();e.update(PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    with (log/'stdout.txt').open('wb') as so,(log/'stderr.txt').open('wb') as se:
        p=subprocess.run(argv,env=e,cwd=cwd,stdout=so,stderr=se,timeout=600)
    write_json(log/'terminal.json',{'argv':argv,'exit_code':p.returncode,'elapsed_seconds':time.monotonic()-start,'end_utc':stamp()})
    if p.returncode:raise RuntimeError(f'worker failed: {name}')

def main(a):
    if a.mode=='track':return worker(a)
    if a.mode=='evaluate':return evaluate(a)
    root=Path(a.out);root.mkdir(parents=True,exist_ok=False)
    source=Path(__file__).resolve().parents[1]
    seqs=('MOT17-09-FRCNN','MOT17-05-FRCNN')
    locks=json.loads((source/'release/U08_NATIVE_SOURCE_LOCKS.json').read_text())
    for name,location in (('stonesoup',a.stonesoup),('trackeval',a.trackeval)):
        if tree(Path(location))!=locks[name]['manifest']:
            raise RuntimeError('native library differs from sealed source lock: '+name)
    contract={'schema':'U08_FROZEN_NATIVE_COMPARATOR_PROTOCOL_V1','frozen_utc':stamp(),
       'split':'MOT17_train_development_not_untouched_confirmation','no_tuning_in_campaign':True,
       'source_archive_sha256':sha256(Path(a.dataset).read_bytes()),'comparator_config':asdict(ComparatorConfig()),
       'stonesoup_python_manifest':locks['stonesoup']['manifest'], 'trackeval_python_manifest':locks['trackeval']['manifest'],
       'sequences':{},'rights':'USER_SUPPLIED_PRIVATE_RESEARCH; NO_NEW_DISTRIBUTION_OR_PRODUCTION_PERMISSION',
       'truth_separation':'INPUT_AND_PROCESS_ROLE_SEPARATION_NOT_MALICIOUS_WORKER_CONFINEMENT'}
    # No ground-truth member is read in observation staging.
    with zipfile.ZipFile(a.dataset) as z:
        for seq in seqs:
            base=f'train/{seq}/';meta=z.read(base+'seqinfo.ini');dets=z.read(base+'det/det.txt');info=SequenceInfo.parse(meta)
            public_detections(dets,info,sha256(dets))
            dest=root/'observations'/seq;dest.mkdir(parents=True)
            (dest/'seqinfo.ini').write_bytes(meta);(dest/'det.txt').write_bytes(dets)
            contract['sequences'][seq]={'info':asdict(info),'detection_sha256':sha256(dets),'seqinfo_sha256':sha256(meta)}
    path=root/'FROZEN_PROTOCOL.json';write_json(path,contract)
    for seq in seqs:
        invoke([sys.executable,'-B',str(Path(__file__).resolve()),'--mode','track','--out',str(root),
                '--config',str(path),'--sequence',seq,'--stonesoup',a.stonesoup],source,root,'track_'+seq)
    write_json(root/'PREDICTION_FREEZE.json',{'utc':stamp(),'protocol_sha256':sha256(path.read_bytes()),
        'outputs':{p.name:sha256(p.read_bytes()) for p in (root/'predictions'/'stonesoup'/'data').glob('*.txt')},
        'ground_truth_loaded_by_coordinator_yet':False})
    # Ground truth first becomes available to the evaluator AFTER all outputs are frozen.
    gtmap={}
    with zipfile.ZipFile(a.dataset) as z:
        for seq in seqs:
            b=z.read(f'train/{seq}/gt/gt.txt');dest=root/'evaluator_only'/seq/'gt';dest.mkdir(parents=True)
            (dest/'gt.txt').write_bytes(b);gtmap[seq]=sha256(b)
    write_json(root/'EVALUATOR_INPUTS.json',{'utc':stamp(),'ground_truth_sha256':gtmap,'role':'EVALUATOR_ONLY'})
    invoke([sys.executable,'-B',str(Path(__file__).resolve()),'--mode','evaluate','--out',str(root),'--config',str(path),'--trackeval',a.trackeval],source,root,'evaluation')
    report=json.loads((root/'EVALUATION.json').read_text());summary={}
    for seq,m in report['sequences'].items():
        summary[seq]={'HOTA':sum(m['HOTA']['HOTA'])/len(m['HOTA']['HOTA']), 'MOTA':m['CLEAR']['MOTA'], 'IDF1':m['Identity']['IDF1']}
    write_json(root/'ACCEPTANCE.json',{'native_processes_executed':3,'accepted':True,'sequence_count':len(seqs),
        'frames':sum(v['info']['frames'] for v in contract['sequences'].values()),'summary':summary,
        'raw_detector_executed':False,'external_rights_qualification':False,'scientific_confirmation':False,
        'scope':'two complete development sequences, configured uncalibrated native comparator and evaluator'})
    print(json.dumps(summary),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mode',default='campaign',choices=['campaign','track','evaluate'])
    for k in ('out','dataset','stonesoup','trackeval','config','sequence'):p.add_argument('--'+k)
    main(p.parse_args())
