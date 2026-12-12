#!/usr/bin/env python3
"""Two actual owners behind typed routes; durable replay, not posterior fusion."""
from pathlib import Path
from dataclasses import replace
import argparse,json
from ffbbp.common import write_json,digest
from ffbbp.u08b_profile_broker import ProfileBroker,R8_PROFILE,CO_PROFILE
from ffbbp.u07_count_laws import CountFactor
from ffbbp.u07_operator_laws import OperatorFactor
from ffbbp.u07_joint_reference import COModel


def execute(out):
    out.mkdir(parents=True,exist_ok=False)
    root=out/'private';b=ProfileBroker(root)
    source=Path(__file__).resolve().parents[1]
    case=json.loads(next((source/'research_cases').glob('R80_CASE_02_*')).read_text())
    cm=COModel((0.,),((.2,),),('rate',),(
        CountFactor(source_id='C',revision=0,axis=0,cell_id='cell',lower=2,upper=2),
        OperatorFactor(source_id='O',revision=0,linear=(.5,),quadratic=((.1,),),reading=.7,scale=1.2)))
    r=b.register(R8_PROFILE,case,'r8')['route_id'];c=b.register(CO_PROFILE,cm.spec(),'co')['route_id']
    traces=[]
    r8_steps=[('RUN',None,None),('CORRECT','E1_C',{'status':'ACTIVE','count':3}),
              ('WITHDRAW','E1_C',None),('RETURN','E1_C',{'status':'ACTIVE','count':2})]
    for i,(action,slot,payload) in enumerate(r8_steps):
        other=b.token(c,CO_PROFILE)
        req={'key':f'r8-{i}','expected':b.token(r,R8_PROFILE),'action':action,'slot':slot,'payload':payload}
        response=b.execute(r,R8_PROFILE,req)
        assert ProfileBroker(root).execute(r,R8_PROFILE,req)==response
        assert b.token(c,CO_PROFILE)==other
        traces.append({'profile':R8_PROFILE,'step':action,'posterior_source_token':b.token(r,R8_PROFILE),
                       'native_result_digest':digest(b.inspect(r,R8_PROFILE)['native']['result'])})
    for i,change in enumerate([{'lower':3,'upper':3},{'status':'WITHDRAWN','lower':None,'upper':None},
                              {'status':'OBSERVED','lower':3,'upper':3}]):
        before=b.inspect(c,CO_PROFILE)['native']['result']['functional_target'];m=COModel.from_spec(before)
        f=replace(m.factors[0],revision=m.factors[0].revision+1,**change)
        target=replace(m,factors=(f,m.factors[1])).spec();other=b.token(r,R8_PROFILE)
        req={'key':f'co-{i}','expected':b.token(c,CO_PROFILE),'target_spec':target}
        response=b.execute(c,CO_PROFILE,req)
        b=ProfileBroker(root);assert b.execute(c,CO_PROFILE,req)==response
        assert b.token(r,R8_PROFILE)==other
        traces.append({'profile':CO_PROFILE,'step':i,'posterior_source_token':b.token(c,CO_PROFILE),
                       'native_result_digest':digest(b.inspect(c,CO_PROFILE)['native']['result'])})
    r8check=b.verify(r,R8_PROFILE);cocheck=b.verify(c,CO_PROFILE)
    assert r8check['native']['full_functional_snapshots_recomputed']==4
    assert cocheck['native']['verified_generations']==4
    r8export=b.export(r,R8_PROFILE);coexport=b.export(c,CO_PROFILE)
    # Do not ship the scratch databases, bearer keys, or local absolute file paths.
    r8info={k:v for k,v in r8export['native'].items() if k!='path'}
    receipt={'schema':'U08B_TWO_PROFILE_OPERATOR_JOURNEY_V1','routes':{R8_PROFILE:r,CO_PROFILE:c},
             'steps':traces,'r8_verification':r8check,'co_verification':cocheck,
             'r8_export_kind':r8export['kind'],'co_export_kind':coexport['kind'],
             'r8_export_verification':r8info,'co_export_digest':digest(coexport['native']),
             'independent_profile_state_preserved':True,'idempotent_restart_retries':True,
             'registered_profiles':2,'r8_generations':4,'co_generations':4,
             'cross_profile_fusion':False,'external_science':False,'production_authorized':False,
             'programme_release':'DENY_FULL_RELEASE'}
    write_json(out/'BROKER_ACCEPTANCE.json',receipt)
    write_json(out/'CO_FULL_HISTORY.json',coexport)
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args()
    result=execute(Path(a.out));print(json.dumps({'profiles':2,'r8_generations':4,'co_generations':4,'accepted':True}))
