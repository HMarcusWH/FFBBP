#!/usr/bin/env python3
"""Fixed public-detection ByteTrack campaign; predictions before evaluator truth.

Uses actual upstream BYTETracker and TrackEval in separate child processes.
The seven unique FRCNN training sequences are development material, not reserved
scientific confirmation. No training, checkpoint or image detector is run here.
"""
from __future__ import annotations
import argparse, hashlib, json, os, subprocess, sys, time, zipfile
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import asdict
import numpy as np
from ffbbp.common import write_json, digest
from ffbbp.u08_mot_native import SequenceInfo, public_detections, mot_result_bytes, evaluate_trackeval
from ffbbp.u08c_bytetrack import ByteTrackConfig, run_bytetrack, admit_bytetrack, LOCK_PATH
from ffbbp_research_reference.u08c_native_oracle import inclusive_overlap, brute_assignment_objective, direct_tracker_rows

SEQUENCES = tuple(f'MOT17-{n}-FRCNN' for n in ('02','04','05','09','10','11','13'))
sha = lambda x: hashlib.sha256(x).hexdigest()
stamp = lambda: datetime.now(timezone.utc).isoformat()


def _input(root, config, sequence):
    meta = (root/'observations'/sequence/'seqinfo.ini').read_bytes()
    if sha(meta) != config['sequences'][sequence]['seqinfo_sha256']:
        raise ValueError('sequence metadata changed')
    info = SequenceInfo.parse(meta)
    raw = (root/'observations'/sequence/'det.txt').read_bytes()
    frames = public_detections(raw, info, config['sequences'][sequence]['detection_sha256'])
    return info, frames


def track(a):
    root=Path(a.out); contract=json.loads(Path(a.config).read_text())
    info, frames=_input(root,contract,a.sequence); cfg=ByteTrackConfig(**contract['configuration'])
    cpu=time.process_time(); wall=time.monotonic()
    if a.mode=='direct':
        admit_bytetrack(allow_native_research=True)
        rows=direct_tracker_rows(frames,info,cfg)
        dest=root/'direct_native'/a.sequence; dest.mkdir(parents=True,exist_ok=False)
        (dest/'predictions.txt').write_bytes(mot_result_bytes(rows,info))
        write_json(dest/'receipt.json',{'direct_native_adapter_check':True,'independent_tracker_algorithm':False,
            'rows':len(rows),'prediction_sha256':sha((dest/'predictions.txt').read_bytes()),
            'process_cpu_seconds':time.process_time()-cpu,'wall_seconds':time.monotonic()-wall})
        return
    result=run_bytetrack(frames,info,cfg,allow_native_research=True)
    result['process_cpu_seconds']=time.process_time()-cpu;result['wall_seconds']=time.monotonic()-wall
    dest=root/'predictions'/'bytetrack'/'data';dest.mkdir(parents=True,exist_ok=True)
    rows=result.pop('output_rows'); data=mot_result_bytes(rows,info); (dest/(a.sequence+'.txt')).write_bytes(data)
    result.update(prediction_sha256=sha(data), output_row_count=len(rows),
                  detection_sha256=contract['sequences'][a.sequence]['detection_sha256'])
    write_json(root/'predictions'/(a.sequence+'_receipt.json'),result)


def primitives(a):
    runtime=admit_bytetrack(allow_native_research=True)
    import cython_bbox, lap
    rng=np.random.default_rng(20261111);largest=0.;cases=0
    for n,m in ((0,3),(3,0),(1,1),(5,8),(19,17)):
        for repeat in range(5):
            boxes=rng.uniform(-50,50,(n,4));queries=rng.uniform(-50,50,(m,4))
            boxes[:,2:]=boxes[:,:2]+rng.uniform(.01,100,(n,2))
            queries[:,2:]=queries[:,:2]+rng.uniform(.01,100,(m,2))
            native=cython_bbox.bbox_overlaps(np.ascontiguousarray(boxes),np.ascontiguousarray(queries))
            ref=inclusive_overlap(boxes,queries)
            largest=max(largest,float(np.max(np.abs(native-ref))) if native.size else 0.);cases+=1
    # Exact boundary behavior matters: native IoU is inclusive (+1), not continuous-area IoU.
    point=np.array([[0.,0.,0.,0.],[1.,1.,2.,2.]])
    assert np.array_equal(cython_bbox.bbox_overlaps(point,point),inclusive_overlap(point,point))
    assignment_max=0.;assignment_cases=0
    for n in range(1,5):
        for m in range(1,5):
            for limit in (.3,.8,1.4):
                cost=rng.uniform(0,2,(n,m))
                _,x,y=lap.lapjv(cost,extend_cost=True,cost_limit=limit)
                matched=[(i,int(j)) for i,j in enumerate(x) if j>=0]
                assert len({j for _,j in matched})==len(matched)
                assert all(y[j]==i for i,j in matched)
                value=sum(cost[i,j] for i,j in matched)+(n+m-2*len(matched))*limit/2
                assignment_max=max(assignment_max,abs(value-brute_assignment_objective(cost,limit)))
                assignment_cases+=1
    gate=1e-12
    if largest>gate or assignment_max>gate:
        raise ValueError('primitive parity gate failed')
    write_json(Path(a.out)/'PRIMITIVE_PARITY.json',{'runtime':runtime,'overlap_random_cases':cases,
        'overlap_boundary_case':True,'max_overlap_absolute_difference':largest,
        'assignment_cases':assignment_cases,'max_assignment_objective_difference':assignment_max,
        'gate':gate,'accepted':True,'scope':'independent finite numerical primitive checks, not certified rounding or tracking accuracy'})


def evaluate(a):
    root=Path(a.out); c=json.loads(Path(a.config).read_text())
    infos=[SequenceInfo(**v['info']) for v in c['sequences'].values()]
    r=evaluate_trackeval(a.trackeval,c['trackeval_manifest'],root/'evaluator_only',root/'predictions',infos,tracker_name='bytetrack')
    write_json(root/'EVALUATION.json',r)


def invoke(command, source, out, name):
    log=out/'logs'/name;log.mkdir(parents=True,exist_ok=False)
    env=os.environ.copy();env.update(PYTHONPATH=str(source),PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    start=stamp();clock=time.monotonic();code=None;timeout=False
    with (log/'stdout.txt').open('wb') as so,(log/'stderr.txt').open('wb') as se:
        try:
            p=subprocess.run(command,cwd=source,env=env,stdout=so,stderr=se,timeout=900)
            code=p.returncode
        except subprocess.TimeoutExpired:
            timeout=True
    write_json(log/'terminal.json',{'argv':command,'start_utc':start,'end_utc':stamp(),
        'exit_code':code,'timeout':timeout,'elapsed_seconds':time.monotonic()-clock})
    if code!=0 or timeout:raise RuntimeError('native campaign process failed: '+name)


def main(a):
    if a.mode in ('track','direct'):return track(a)
    if a.mode=='primitives':return primitives(a)
    if a.mode=='evaluate':return evaluate(a)
    root=Path(a.out)
    if root.exists():raise ValueError('new campaign directory required')
    root.mkdir(parents=True,exist_ok=False)
    source=Path(__file__).resolve().parents[1];script=Path(__file__).resolve()
    evaluator_lock=json.loads((source/'release/U08_NATIVE_SOURCE_LOCKS.json').read_text())['trackeval']
    contract={'schema':'FFBBP_U08C_FROZEN_PUBLIC_DETECTION_PROTOCOL_V1','frozen_utc':stamp(),
        'dataset_sha256':sha(Path(a.dataset).read_bytes()),'native_lock_sha256':sha(LOCK_PATH.read_bytes()),
        'configuration':asdict(ByteTrackConfig()),'sequence_ids':SEQUENCES,'sequences':{},
        'trackeval_manifest':evaluator_lock['manifest'],'split':'TRAIN_DEVELOPMENT_NOT_UNTOUCHED_CONFIRMATION',
        'parameter_tuning_in_campaign':False,'score_based_acceptance':False,'primitive_comparison_gate':1e-12,
        'preprocessing':'UNCHANGED_NATIVE_BYTETRACK_MOT20_FALSE; NO_SCORE_OR_BOX_RESCALE',
        'image_detector_executed':False,'checkpoint_executed':False,
        'rights':'USER_SUPPLIED_PRIVATE_RESEARCH_NOT_NEW_RIGHTS_OR_REDISTRIBUTION_APPROVAL',
        'truth_boundary':'ROLE_AND_DATA_FLOW_SEPARATION_NOT_MALICIOUS_PROCESS_SANDBOX'}
    # Only public observations and sequence metadata are read before the complete prediction freeze.
    with zipfile.ZipFile(a.dataset) as z:
        for seq in SEQUENCES:
            meta=z.read(f'train/{seq}/seqinfo.ini');raw=z.read(f'train/{seq}/det/det.txt');info=SequenceInfo.parse(meta)
            frames=public_detections(raw,info,sha(raw))
            d=root/'observations'/seq;d.mkdir(parents=True);(d/'seqinfo.ini').write_bytes(meta);(d/'det.txt').write_bytes(raw)
            contract['sequences'][seq]={'info':asdict(info),'seqinfo_sha256':sha(meta),'detection_sha256':sha(raw),
                'detection_rows':sum(map(len,frames)),'empty_frames':sum(not x for x in frames)}
    path=root/'FROZEN_PROTOCOL.json';write_json(path,contract)
    invoke([sys.executable,'-B',str(script),'--mode','primitives','--out',str(root)],source,root,'primitives')
    for seq in SEQUENCES:
        for mode in ('track','direct'):
            invoke([sys.executable,'-B',str(script),'--mode',mode,'--out',str(root),'--config',str(path),'--sequence',seq],source,root,mode+'_'+seq)
        own=(root/'predictions'/'bytetrack'/'data'/(seq+'.txt')).read_bytes()
        direct=(root/'direct_native'/seq/'predictions.txt').read_bytes()
        if own!=direct:raise RuntimeError('direct native adapter parity failed: '+seq)
        print(json.dumps({'sequence':seq,'adapter_direct_bytes_equal':True,'prediction_sha256':sha(own)}),flush=True)
    frozen={seq:sha((root/'predictions'/'bytetrack'/'data'/(seq+'.txt')).read_bytes()) for seq in SEQUENCES}
    write_json(root/'PREDICTION_FREEZE.json',{'utc':stamp(),'protocol_sha256':sha(path.read_bytes()),'outputs':frozen,
        'ground_truth_read_yet':False,'all_direct_native_bytes_equal':True})
    gtmap={}
    with zipfile.ZipFile(a.dataset) as z:
        for seq in SEQUENCES:
            raw=z.read(f'train/{seq}/gt/gt.txt');dest=root/'evaluator_only'/seq/'gt';dest.mkdir(parents=True)
            (dest/'gt.txt').write_bytes(raw);gtmap[seq]=sha(raw)
    write_json(root/'EVALUATOR_INPUTS.json',{'utc':stamp(),'ground_truth_sha256':gtmap,'role':'EVALUATOR_ONLY_AFTER_PREDICTION_FREEZE'})
    invoke([sys.executable,'-B',str(script),'--mode','evaluate','--out',str(root),'--config',str(path),'--trackeval',a.trackeval],source,root,'evaluate')
    assert all(sha((root/'predictions'/'bytetrack'/'data'/(seq+'.txt')).read_bytes())==h for seq,h in frozen.items())
    ev=json.loads((root/'EVALUATION.json').read_text());summary={}
    for seq,m in ev['sequences'].items():
        receipt=json.loads((root/'predictions'/(seq+'_receipt.json')).read_text())
        summary[seq]={'HOTA':float(np.mean(m['HOTA']['HOTA'])),'MOTA':m['CLEAR']['MOTA'],'IDF1':m['Identity']['IDF1'],
            'output_rows':receipt['output_row_count'],'process_cpu_seconds':receipt['process_cpu_seconds'],
            'empty_frames':contract['sequences'][seq]['empty_frames']}
    acceptance={'schema':'FFBBP_U08C_NATIVE_COMPARATOR_ACCEPTANCE_V1','accepted':True,'native_processes':16,
        'sequences':len(SEQUENCES),'frames':sum(v['info']['frames'] for v in contract['sequences'].values()),
        'detection_rows':sum(v['detection_rows'] for v in contract['sequences'].values()),'summary':summary,
        'prediction_hashes':frozen,'evaluator_report_digest':digest(ev),'direct_native_exact_parity':True,
        'raw_image_execution':False,'trained_checkpoint_execution':False,'external_scientific_confirmation':False,
        'uncertainty_calibration':False,'production_authorized':False,'programme_release':'DENY_FULL_RELEASE'}
    write_json(root/'ACCEPTANCE.json',acceptance);print(json.dumps(acceptance),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['campaign','track','direct','primitives','evaluate'],default='campaign')
    p.add_argument('--out',required=True)
    for n in ('dataset','trackeval','config','sequence'):p.add_argument('--'+n)
    main(p.parse_args())
