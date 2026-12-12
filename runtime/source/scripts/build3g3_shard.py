#!/usr/bin/env python3
"""Reproducible, bounded-memory shard run for private FFBBP Build 3G-3."""
import argparse,json,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.b017_build3g3_spatial_assembly import run,canonical
ap=argparse.ArgumentParser()
ap.add_argument('--root',type=Path,required=True)
ap.add_argument('--start',type=int,required=True)
ap.add_argument('--stop',type=int,required=True)
ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args();tic=time.monotonic()
obj=run(a.root,start_parent=a.start,stop_parent=a.stop)
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_bytes(canonical(obj))
print(json.dumps({'file':str(a.out),'start':a.start,'stop':a.stop,'arcs':obj['conditional_transition_arcs_checked'],'spatial_contexts':obj['distinct_spatial_contexts'],'seconds':round(time.monotonic()-tic,3)},sort_keys=True))
