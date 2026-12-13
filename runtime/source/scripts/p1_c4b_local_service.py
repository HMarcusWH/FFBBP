#!/usr/bin/env python3
"""No-fallback loopback synthetic service: requires real delegated cgroup v2."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from wsgiref.simple_server import WSGIRequestHandler,make_server
from ffbbp.p1_c3_wsgi import LocalAuthenticatedApp
from ffbbp.p1_c4b_supervisor import CgroupSupervisedSyntheticService
from scripts.p1_c4_local_service import ThreadedLoopbackServer,read_token

def main(argv=None):
    ap=argparse.ArgumentParser();ap.add_argument('--root',required=True,type=Path)
    ap.add_argument('--delegation-root',required=True,type=Path)
    ap.add_argument('--token-file',required=True,type=Path);ap.add_argument('--port',type=int,default=8767)
    args=ap.parse_args(argv)
    if not 1024<=args.port<=65535:raise ValueError('C4B_LOOPBACK_PORT_REQUIRED')
    service=CgroupSupervisedSyntheticService(args.root,delegation_root=args.delegation_root)
    app=LocalAuthenticatedApp(service,read_token(args.token_file))
    print(json.dumps({'listener':'127.0.0.1','port':args.port,'scope':'SYNTHETIC_ONLY',
        'kernel_cgroup_admission':True,'production_qualified':False,
        'real_source_permissions':0,'claim_ceiling':'PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'}),flush=True)
    with make_server('127.0.0.1',args.port,app,server_class=ThreadedLoopbackServer,handler_class=WSGIRequestHandler) as server:
        server.serve_forever(poll_interval=.5)
if __name__=='__main__':sys.exit(main())
