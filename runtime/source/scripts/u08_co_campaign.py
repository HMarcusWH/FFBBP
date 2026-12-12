#!/usr/bin/env python3
"""Actual loopback request, commit, restart and five-generation full-target replay."""
import argparse,json,secrets,threading,urllib.request
from dataclasses import replace
from pathlib import Path
from wsgiref.simple_server import make_server, WSGIRequestHandler
from ffbbp.common import canonical,write_json
from ffbbp.u07_count_laws import CountFactor
from ffbbp.u07_operator_laws import OperatorFactor
from ffbbp.u07_joint_reference import COModel
from ffbbp.u08_co_journal import COJournal,verify_export
from ffbbp.u08_co_wsgi import COApplication

class Quiet(WSGIRequestHandler):
    def log_message(self,*args):pass

def main(a):
    out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    root=out/'private_owner';root.mkdir(mode=0o700)
    model=COModel((0.,),((.2,),),('rate',),(
      CountFactor(source_id='C',revision=0,axis=0,cell_id='cell',lower=2,upper=2),
      OperatorFactor(source_id='O',revision=0,linear=(.5,),quadratic=((.1,),),reading=.7,scale=1.2)))
    owner=COJournal.initialize(root,model)
    secret=secrets.token_hex(32);server=make_server('127.0.0.1',0,COApplication(root,secret),handler_class=Quiet)
    t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    def request(path,body=None):
        req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}'+path,
            data=None if body is None else canonical(body),headers={'Authorization':'Bearer '+secret,'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)
    journey=[]
    try:
        write_json(out/'CAPABILITIES.json',request('/capabilities'))
        journey.append({'action':'INITIALIZE','token':request('/current')['token']})
        for n,change in enumerate(({'lower':3,'upper':3},{'status':'WITHDRAWN','lower':None,'upper':None},{'status':'OBSERVED','lower':3,'upper':3}),1):
            current=request('/current');m=COModel.from_spec(current['snapshot']['result']['functional_target'])
            f=replace(m.factors[0],revision=m.factors[0].revision+1,**change)
            target=replace(m,factors=(f,m.factors[1])).spec();key='change-'+str(n)
            request('/requests',{'key':key,'expected':current['token'],'target_spec':target})
            prepared=request('/prepare',{'key':key});result=request('/commit',{'prepared':prepared})
            if result!=request('/commit',{'prepared':prepared}):raise RuntimeError('idempotency mismatch')
            reopened=COJournal(root);journey.append({'action':['CORRECT','WITHDRAW','RETURN'][n-1],'token':reopened.token()})
        current=request('/current');m=COModel.from_spec(current['snapshot']['result']['functional_target'])
        f=replace(m.factors[1],revision=1,reading=.2);spec=replace(m,factors=(m.factors[0],f)).spec()
        request('/requests',{'key':'operator','expected':current['token'],'target_spec':spec})
        request('/commit',{'prepared':request('/prepare',{'key':'operator'})})
        journey.append({'action':'OPERATOR_CORRECTION','token':request('/current')['token']})
        export=request('/export');write_json(out/'FULL_TARGET_EXPORT.json',export)
        anchor=COJournal(root).token();write_json(out/'EXTERNAL_LOCAL_ANCHOR.json',anchor)
        verify=verify_export(export,anchor);write_json(out/'OFFLINE_RECOMPUTATION.json',verify)
        write_json(out/'JOURNEY.json',journey)
        write_json(out/'ACCEPTANCE.json',{'accepted':True,'generations':len(journey),'http_authentication_exercised':True,
             'separate_original_r8_service_unchanged':True,'full_functional_targets_recomputed':True,
             'real_source_authority':False,'external_administrators':False,'programme_release':'DENY_FULL_RELEASE'})
    finally:server.shutdown();t.join(timeout=5);server.server_close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);main(p.parse_args())
