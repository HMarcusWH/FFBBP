#!/usr/bin/env python3
"""Bounded current-profile local operator CLI. Use a private mode-0700 root."""
import argparse,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.u04_service import CurrentService
from ffbbp.u04_wsgi import App,strict_json

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True)
    p.add_argument('action',choices=['capabilities','submit','token','run','edit','inspect','cancel','recover','verify','export','serve'])
    p.add_argument('--job');p.add_argument('--request',type=Path);p.add_argument('--port',type=int,default=8765)
    a=p.parse_args();s=CurrentService(a.root);body=strict_json(a.request.read_bytes()) if a.request else {}
    if a.action=='serve':
        from wsgiref.simple_server import make_server
        token=os.environ.get('FFBBP_U04_TOKEN','');app=App(s,token)
        with make_server('127.0.0.1',a.port,app) as server:server.serve_forever()
        return
    if a.action=='capabilities':r=s.capabilities()
    elif a.action=='submit':r=s.submit(body['case'],body['key'])
    elif a.action=='run':r=s.execute(a.job,body['key'],body['expected'])
    elif a.action=='edit':r=s.execute(a.job,body['key'],body['expected'],body['action'],body['slot'],body['payload'])
    else:r=getattr(s,a.action)(a.job)
    print(json.dumps(r,indent=2,allow_nan=False))
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError) as e:print(json.dumps({'error':str(e),'programme_release':'DENY_FULL_RELEASE'}));sys.exit(2)
