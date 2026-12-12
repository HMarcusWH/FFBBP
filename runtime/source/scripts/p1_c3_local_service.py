#!/usr/bin/env python3
"""PRIVATE synthetic-only FFBBP P1-C3 local WSGI developer service.

No external binding, TLS, real-source admission or production authentication.
Create a random local bearer outside the sealed source/release archive.
"""
from __future__ import annotations
import argparse,json,os,secrets,stat,sys,time
from pathlib import Path
from wsgiref.simple_server import make_server
from ffbbp.p1_c3_service import SyntheticService, STEPS
from ffbbp.p1_c3_wsgi import LocalAuthenticatedApp


def token(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_mode & 0o077:
        raise ValueError('TOKEN_FILE_MUST_BE_PRIVATE_REGULAR_FILE_0600')
    v=p.read_text('ascii').strip()
    if len(v)<40 or len(v)>160:raise ValueError('TOKEN_FILE_INVALID')
    return v


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='cmd',required=True)
    t=sub.add_parser('init-token');t.add_argument('--out',type=Path,required=True)
    v=sub.add_parser('serve');v.add_argument('--root',type=Path,required=True)
    v.add_argument('--token-file',type=Path,required=True);v.add_argument('--port',type=int,default=8765)
    d=sub.add_parser('demo');d.add_argument('--root',type=Path,required=True)
    args=ap.parse_args(argv)
    try:
        if args.cmd=='init-token':
            flags=os.O_CREAT|os.O_EXCL|os.O_WRONLY
            if hasattr(os,'O_NOFOLLOW'): flags|=os.O_NOFOLLOW
            secret=secrets.token_urlsafe(48)+'\n'
            fd=os.open(args.out,flags,0o600)
            with os.fdopen(fd,'w') as f:f.write(secret);f.flush();os.fsync(f.fileno())
            out={'created':str(args.out),'token_printed':False,'readable_by_group_or_others':False}
        else:
            if args.cmd=='serve':
                if not 1024<=args.port<=65535:raise ValueError('INVALID_LOOPBACK_PORT')
                service=SyntheticService(args.root)
                app=LocalAuthenticatedApp(service,token(args.token_file))
                print('LOCAL_LOOPBACK_ONLY http://127.0.0.1:'+str(args.port),flush=True)
                with make_server('127.0.0.1',args.port,app) as server: server.serve_forever()
                return 0
            if args.root.exists():raise ValueError('DEMO_REQUIRES_NEW_ROOT')
            args.root.mkdir(mode=0o700,parents=False)
            service=SyntheticService(args.root)
            req=service.make_request(request_id='local-demo',idempotency_key='demo-create')
            created=service.submit(req)
            job=created['job_id']
            for i,step in enumerate(STEPS):
                q=service.mutation_request(job,step,i,'demo-'+str(i),'demo-step-'+str(i))
                result=service.step(job,q,step)
            final=service.replay(job)
            out={'job_id':job,'status':service.status(job)['state'],
                 'generation':final['generation'],'internal_replay':final['status'],
                 'independent_enrollment':False,'real_source_permissions':0,
                 'claim_ceiling':final['claim_ceiling']}
        print(json.dumps(out,indent=2,sort_keys=True))
        return 0
    except (OSError,ValueError) as ex:
        print(json.dumps({'status':'REFUSED','reason':str(ex),
            'claim_ceiling':'PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'}))
        return 2
if __name__=='__main__':sys.exit(main())
