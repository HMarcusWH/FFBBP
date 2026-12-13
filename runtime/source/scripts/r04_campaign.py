#!/usr/bin/env python3
"""Run 60 pinned real-video-frame research inputs and separate native adapter oracle."""
import argparse,json,os,subprocess,sys,hashlib
from pathlib import Path
from ffbbp.r04_video_pipeline import validate_manifest,execute_video,PROTOCOL_SHA256
from ffbbp.r02_detector_core import DetectorCore,strict_json

def save(path,obj):Path(path).write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+'\n')

def compare_clips(adapter, direct, manifest):
    """Bind the complete ordered frame lists to the agreed development inputs."""
    validate_manifest(manifest,Path('.'),verify_bytes=False)
    if adapter['detection_calls'] != 60 or direct['trained_detector_calls'] != 60:
        raise ValueError('PARITY_CALL_COUNT')
    checks=[]
    for source,a,b in zip(manifest['clips'],adapter['clips'],direct['clips'],strict=True):
        n=len(source['frames'])
        if (source['name']!=a['name'] or a['name']!=b['name'] or a['frames']!=n or b['frames']!=n
                or len(a['native_detections'])!=n or len(b['native_detections'])!=n):
            raise ValueError('PARITY_CLIP_COUNT_OR_IDENTITY')
        det=True
        for f,q,r in zip(source['frames'],a['input_receipts'],b['detector_outputs'],strict=True):
            if (r['source_id']!=f"{source['name']}_{f['ordinal']}"
                    or q['frame']!=f['source_frame'] or q['ordinal']!=f['ordinal']
                    or q['encoded_sha256']!=f['sha256'] or q['rgb_sha256']!=f['rgb_sha256']):
                raise ValueError('PARITY_FRAME_IDENTITY')
            det &= all(q[k]==r[k] for k in ('detections','preprocessed_sha256','raw_logits_sha256','raw_boxes_sha256'))
        checks.append(dict(name=a['name'],frames=n,detector_exact=det,
            native_xyxy_to_ltwh_exact=a['native_detections']==b['native_detections'],
            tracker_exact=(a['tracking_rows']==b['tracking_rows'] and
                           a['tracking_output_sha256']==b['tracking_output_sha256']),
            track_rows=len(a['tracking_rows'])))
    return checks


def run(runtime:Path,checkpoint:Path,frames:Path,protocol:Path,out:Path)->dict:
    if out.exists():raise ValueError('NEW_CAMPAIGN_OUTPUT_DIRECTORY_REQUIRED')
    if protocol.is_symlink() or not protocol.is_file() or protocol.stat().st_size>131072:
        raise ValueError('PROTOCOL_INPUT')
    manifest=strict_json(protocol.read_bytes())
    validate_manifest(manifest,frames,verify_bytes=False)
    validate_manifest(manifest,frames)
    out.mkdir(parents=True)
    core=DetectorCore(runtime,checkpoint)
    adapter=execute_video(manifest,frames,core)
    save(out/'ADAPTER_RESULTS.json',adapter)
    # Send the verified snapshot to the second process. Never re-open caller input.
    code=("import sys,json;from pathlib import Path;"
          "from ffbbp_research_reference.r04_direct_video import direct_video;"
          "direct_video(json.load(sys.stdin),*map(Path,sys.argv[1:]))")
    env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1'
    args=[sys.executable,'-B','-c',code,str(frames),str(runtime),str(checkpoint),str(out/'direct')]
    with (out/'direct.stdout').open('wb') as so,(out/'direct.stderr').open('wb') as se:
        result=subprocess.run(args,input=json.dumps(manifest,allow_nan=False).encode(),env=env,stdout=so,stderr=se,timeout=900)
    save(out/'DIRECT_PROCESS.json',{'exit_code':result.returncode,'command':args,'timeout':False})
    if result.returncode:raise RuntimeError('DIRECT_NATIVE_FAILED')
    direct=strict_json((out/'direct/DIRECT_NATIVE.json').read_bytes())
    checks=compare_clips(adapter,direct,manifest)
    accepted=(len(checks)==2 and sum(c['frames'] for c in checks)==60
              and all(c['detector_exact'] and c['native_xyxy_to_ltwh_exact'] and c['tracker_exact'] for c in checks))
    status={'schema':'FFBBP_R04_CONTROLLED_VIDEO_ACCEPTANCE_V1','accepted':accepted,'checks':checks,'protocol_sha256':PROTOCOL_SHA256,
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
