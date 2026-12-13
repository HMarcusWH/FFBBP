#!/usr/bin/env python3
"""Deterministic merging of disjoint exact source-replayed B017 shards."""
import argparse,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.b017_build3g3_spatial_assembly import generate_from_shards
p=argparse.ArgumentParser()
p.add_argument('--shards',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
files=sorted(a.shards.glob('SHARD_*.json'))
if not files:raise ValueError('no shards found')
r=generate_from_shards(files,a.out)
print(json.dumps({'status':'PASS_SCOPED_ONLY','shards':len(files),'conditional_arcs':r['source_conditional_arcs_covered'],'spatial_contexts':r['distinct_spatial_contexts_all_support'],'TV_upper':r['two_epoch_hybrid_normalized_path_TV_upper_18dp']},sort_keys=True))
