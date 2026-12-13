#!/usr/bin/env python3
"""Read-only explanation plus temporary leaf write/readback probe of actual host."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from ffbbp.p1_c4b_cgroup import CgroupV2
from ffbbp.p1_c4b_supervisor import load_policy

def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('--delegation-root',required=True,type=Path)
    args=p.parse_args(argv)
    q,sha,limits=load_policy()
    try:
        b=CgroupV2(args.delegation_root,limits)
    except (ValueError,OSError) as e:
        print(json.dumps({'schema':'FFBBP_P1_C4B_HOST_PREFLIGHT_V1','host_admitted':False,
              'reason':str(e),'profile_sha256':sha,'real_source_permissions':0,
              'production_qualified':False},sort_keys=True));return 2
    print(json.dumps({'schema':'FFBBP_P1_C4B_HOST_PREFLIGHT_V1','host_admitted':True,
        'delegated_cgroup_path':str(b.root),'profile_sha256':sha,'production_qualified':False,
        'real_source_permissions':0,'note':'Host admission only. Run actual tree escape, cancellation, OOM and restart campaigns.'},sort_keys=True))
    return 0
if __name__=='__main__':sys.exit(main())
