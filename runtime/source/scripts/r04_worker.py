#!/usr/bin/env python3
"""CLI entrypoint for explicitly bounded development-video native campaign."""
from scripts.r04_campaign import run
import argparse,json
from pathlib import Path
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for name in ('runtime','checkpoint','frames','protocol','out'):p.add_argument('--'+name,required=True,type=Path)
 a=p.parse_args();r=run(a.runtime,a.checkpoint,a.frames,a.protocol,a.out)
 print(json.dumps({'accepted':r['accepted'],'video_qualified':False,'frames':60}))
