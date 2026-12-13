#!/usr/bin/env python3
"""Reproducible two-scene development campaign, NOT motion validation."""
from __future__ import annotations
import argparse,hashlib,json,os,subprocess,sys,time
from pathlib import Path
from datetime import datetime,timezone
from dataclasses import asdict
from ffbbp.r02_detector_core import DetectorCore,strict_json,sha256
from ffbbp.r03_scene_pipeline import parse_protocol,run_scene
from ffbbp.u08c_bytetrack import ByteTrackConfig

STAMP=lambda:datetime.now(timezone.utc).isoformat()
def save(path,obj): Path(path).write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+'\n')


def main():
    p=argparse.ArgumentParser();p.add_argument('--runtime',type=Path,required=True);p.add_argument('--checkpoint',type=Path,required=True)
    p.add_argument('--images',type=Path,required=True);p.add_argument('--protocol',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists():raise ValueError('NEW_OUTPUT_DIRECTORY_REQUIRED')
    a.out.mkdir(parents=True)
    contract=strict_json(a.protocol.read_bytes());scenes=parse_protocol(contract)
    started=STAMP();t=time.perf_counter();detector=DetectorCore(a.runtime,a.checkpoint);primary=[]
    config=ByteTrackConfig()
    for scene in scenes:primary.append(run_scene(scene,a.images,detector,config))
    save(a.out/'ADAPTER_RESULTS.json',{'schema':'FFBBP_R03_ADAPTER_RESULTS_V1','scenes':primary})
    # Run a genuinely separate Python process for direct-native detector and
    # tracker invocation, without using the R03 adapter/bridge.
    code=('from pathlib import Path;from ffbbp.r02_detector_core import strict_json;'
          'from ffbbp.r03_scene_pipeline import parse_protocol;'
          'from ffbbp_research_reference.r03_direct_native import direct_reference;'
          'scenes=parse_protocol(strict_json(Path(%r).read_bytes()));'
          'direct_reference(scenes,Path(%r),Path(%r),Path(%r),Path(%r))' %
          (str(a.protocol),str(a.images),str(a.runtime),str(a.checkpoint),str(a.out/'direct')))
    env=os.environ.copy(); env.setdefault('PYTHONDONTWRITEBYTECODE','1')
    cmd=[sys.executable,'-B','-c',code];start=STAMP()
    with (a.out/'direct.stdout').open('wb') as so,(a.out/'direct.stderr').open('wb') as se:
        result=subprocess.run(cmd,env=env,stdout=so,stderr=se,timeout=360)
    save(a.out/'DIRECT_PROCESS.json',{'command':cmd,'start_utc':start,'end_utc':STAMP(),
        'exit_code':result.returncode,'timed_out':False})
    if result.returncode:raise RuntimeError('DIRECT_NATIVE_PROCESS_FAILED')
    reference=strict_json((a.out/'direct/DIRECT_NATIVE.json').read_bytes())
    checks=[]
    if len(reference['scenes'])!=len(primary):raise RuntimeError('SCENE_COUNT')
    for arow,brow in zip(primary,reference['scenes']):
        detector_equal=all(arow['input_receipts'][i][k] == brow['detector_outputs'][i][k]
                           for i in range(len(arow['input_receipts']))
                           for k in ('detections','preprocessed_sha256','raw_logits_sha256','raw_boxes_sha256'))
        native_equal=arow['native_detections']==brow['native_detections']
        tracking_equal=arow['tracking_rows']==brow['tracking_rows'] and arow['tracking_output_sha256']==brow['tracking_output_sha256']
        checks.append({'scene':arow['scene']['name'],'frames':len(arow['input_receipts']),
                       'detector_exact':detector_equal,'source_to_native_exact':native_equal,
                       'tracker_exact':tracking_equal,'track_rows':len(arow['tracking_rows'])})
    accepted=all(c['detector_exact'] and c['source_to_native_exact'] and c['tracker_exact'] for c in checks)
    acceptance={'schema':'FFBBP_R03_CONTROLLED_SCENE_ACCEPTANCE_V1','accepted':accepted,'scenes':checks,
        'trained_detector_calls':sum(c['frames'] for c in checks),'elapsed_seconds':time.perf_counter()-t,
        'started_utc':started,'finished_utc':STAMP(),
        'real_motion_qualified':False,'full_detector_facade_qualified':False,
        'source_role':'REPEATED_STILL_DEVELOPMENT','identity_authority':False,
        'calibration_qualified':False,'posterior_authority':False,'production_authorized':False}
    save(a.out/'ACCEPTANCE.json',acceptance)
    if not accepted:raise RuntimeError('NATIVE_PARITY_MISMATCH')
    print(json.dumps({'result':'PASS_R03_CONTROLLED_NATIVE_DETECTOR_AND_TRACKER',
                      'scenes':len(checks),'calls':acceptance['trained_detector_calls']}))

if __name__=='__main__':main()
