#!/usr/bin/env python3
"""Synthetic-only local P1-C4 WSGI service with process-supervised native updates.

Development profile: no independent administrator, external rights, production
cgroups, network namespace, mTLS, or real-source admission.
"""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer,WSGIRequestHandler,make_server
from ffbbp.p1_c4_supervisor import SupervisedSyntheticService
from ffbbp.p1_c3_wsgi import LocalAuthenticatedApp

class ThreadedLoopbackServer(ThreadingMixIn,WSGIServer):
    daemon_threads=True
    allow_reuse_address=False


def read_token(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file() or (p.stat().st_mode&0o077):
        raise ValueError('C4_TOKEN_MUST_BE_PRIVATE_FILE')
    token=p.read_text('ascii').strip()
    if not 40<=len(token)<=160:raise ValueError('C4_TOKEN_INVALID')
    return token


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,required=True)
    ap.add_argument('--token-file',type=Path,required=True)
    ap.add_argument('--port',type=int,default=8766)
    args=ap.parse_args(argv)
    if not 1024<=args.port<=65535:raise ValueError('C4_LOOPBACK_PORT_REQUIRED')
    service=SupervisedSyntheticService(args.root)
    app=LocalAuthenticatedApp(service,read_token(args.token_file))
    print(json.dumps({'listener':'127.0.0.1','port':args.port,
        'scope':'SYNTHETIC_ONLY','cgroup_enforced':False,
        'real_source_permissions':0,'claim_ceiling':'PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'}),flush=True)
    with make_server('127.0.0.1',args.port,app,server_class=ThreadedLoopbackServer,
                     handler_class=WSGIRequestHandler) as server:
        server.serve_forever(poll_interval=.5)

if __name__=='__main__':sys.exit(main())
