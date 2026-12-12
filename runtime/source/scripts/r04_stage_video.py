#!/usr/bin/env python3
"""Stage pinned public-demo-video frames; fails if the published protocol differs."""
import argparse,json
from pathlib import Path
from ffbbp.r04_video_pipeline import stage_video
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--video',type=Path,required=True);p.add_argument('--archive-sha256',required=True)
 p.add_argument('--out',type=Path,required=True);p.add_argument('--protocol',type=Path,required=True)
 a=p.parse_args()
 observed=stage_video(a.video,a.archive_sha256,a.out)
 expected=json.loads(a.protocol.read_text())
 if observed!=expected:raise RuntimeError('PINNED_DECODE_OR_SOURCE_MISMATCH')
 print(json.dumps({'accepted':True,'frames':60,'windows':[[1,30],[151,180]],'nominal_clock_only':True}))
