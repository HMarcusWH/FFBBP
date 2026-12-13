#!/usr/bin/env python3
"""Run 60 pinned real-video-frame research inputs and separate native adapter oracle."""
import argparse,json,os,subprocess,sys,hashlib
from pathlib import Path
from ffbbp.r04_video_pipeline import validate_manifest,execute_video,SCHEMA
from ffbbp.r02_detector_core import DetectorCore,strict_json

def save(path,obj):Path(path).write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+'\n')

def run(runtime:Path,checkpoint:Path,frames:Path,protocol:Path,out:Path)->dict:
    if out.exists():raise ValueError('NEW_CAMPAIGN_OUTPUT_DIRECTORY_REQUIRED')
    manifest=strict_json(protocol.read_bytes())
    validate_manifest(manifest,frames)
    out.mkdir(parents=True)
    core=DetectorCore(runtime,checkpoint)
    adapter=execute_video(manifest,frames,core)
    save(out/'ADAPTER_RESULTS.json',adapter)
    code=("from pathlib import Path;from ffbbp.r02_detector_core import strict_json;"
          "from ffbbp_research_reference.r04_direct_video import direct_video;"
          "direct_video(strict_json(Path(%r).read_bytes()),Path(%r),Path(%r),Path(%r),Path(%r))" %
          (str(protocol),str(frames),str(runtime),str(checkpoint),str(out/'direct')))
    env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1'
    args=[sys.executable,'-B','-c',code]
    with (out/'direct.stdout').open('wb') as so,(out/'direct.stderr').open('wb') as se:
        result=subprocess.run(args,env=env,stdout=so,stderr=se,timeout=900)
    save(out/'DIRECT_PROCESS.json',{'exit_code':result.returncode,'command':args,'timeout':False})
    if result.returncode:raise RuntimeError('DIRECT_NATIVE_FAILED')
    direct=strict_json((out/'direct/DIRECT_NATIVE.json').read_bytes())
    checks=[]
    for a,b in zip(adapter['clips'],direct['clips']):
        det=all(all(q[k]==r[k] for k in ('detections','preprocessed_sha256','raw_logits_sha256','raw_boxes_sha256'))
                for q,r in zip(a['input_receipts'],b['detector_outputs']))
        native=a['native_detections']==b['native_detections']
        track=a['tracking_rows']==b['tracking_rows'] and a['tracking_output_sha256']==b['tracking_output_sha256']
        checks.append({'name':a['name'],'frames':a['frames'],'detector_exact':det,
                       'native_xyxy_to_ltwh_exact':native,'tracker_exact':track,
                       'track_rows':len(a['tracking_rows'])})
    accepted=(len(checks)==2 and sum(c['frames'] for c in checks)==60
              and all(c['detector_exact'] and c['native_xyxy_to_ltwh_exact'] and c['tracker_exact'] for c in checks))
    status={'schema':'FFBBP_R04_CONTROLLED_VIDEO_ACCEPTANCE_V1','accepted':accepted,'checks':checks,
            'source_video_sha256':manifest['video']['sha256'],'trained_detector_calls':60,
            'clip_state_reset':True,'nominal_fps':30,'camera_clock_calibrated':False,
            'evaluation_ground_truth_used':False,'source_mot17':False,'real_motion_sequence_processed':True,
            'detection_performance_qualified':False,'identity_authority':False,
            'posterior_authority':False,'host_isolation_qualified':False,'production_authorized':False}
    save(out/'ACCEPTANCE.json',status)
    if not accepted:raise RuntimeError('PARITY_REJECTED')
    return status

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('runtime','checkpoint','frames','protocol','out'):p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args()
    r=run(a.runtime,a.checkpoint,a.frames,a.protocol,a.out)
    print(json.dumps({'accepted':r['accepted'],'frames':r['trained_detector_calls'],'clips':len(r['checks'])}))
