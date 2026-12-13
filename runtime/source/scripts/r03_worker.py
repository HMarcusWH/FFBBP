#!/usr/bin/env python3
"""One local, source-bound R03 worker entrypoint; no network or identity API."""
import argparse,json,sys
from pathlib import Path
from ffbbp.r02_detector_core import DetectorCore,strict_json
from ffbbp.r03_scene_pipeline import parse_protocol,run_scene,Refusal
from ffbbp.u08c_bytetrack import ByteTrackConfig

def main():
 p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--checkpoint',required=True)
 p.add_argument('--images',required=True);p.add_argument('--protocol',required=True);p.add_argument('--out',required=True)
 a=p.parse_args();output=Path(a.out)
 if output.exists():raise Refusal('OUTPUT_EXISTS')
 scenes=parse_protocol(strict_json(Path(a.protocol).read_bytes()))
 detector=DetectorCore(a.runtime,a.checkpoint)
 results=[run_scene(s,Path(a.images),detector,ByteTrackConfig()) for s in scenes]
 output.parent.mkdir(parents=True,exist_ok=True)
 output.write_text(json.dumps({'schema':'FFBBP_R03_WORKER_V1','results':results,
                 'real_motion_qualified':False,'posterior_authority':False,
                 'identity_authority':False,'production_authorized':False},sort_keys=True,indent=2,allow_nan=False)+'\n')
 print(json.dumps({'scenes':len(scenes),'detector_calls':sum(len(s.frames) for s in scenes),'result':'PASS_CONTROLLED_DEVELOPMENT'}))
if __name__=='__main__':
 try: main()
 except (Refusal,ValueError) as e:
  print(json.dumps({'result':'REFUSED','reason':str(e)}));sys.exit(2)
