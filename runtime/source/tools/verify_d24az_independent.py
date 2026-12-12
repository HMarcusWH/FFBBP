"""Standalone independent reviewer of D24AZ exact-rational witnesses.

Does not import the producer, source model classes, ledgers or posterior owner.
Reconstructs conditional factor values from frozen toy physical law and replays
all published revisions on fresh 16-state enumeration.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import hashlib,json,sys

class ReviewRefusal(ValueError):pass

SCHEMA='FFBBP_D24AZ_SOURCE_SCOPED_INDEPENDENT_WITNESS_V1'
EVENT='FFBBP_D24AZ_REVISIONED_FACTOR_JOURNAL_V1'
CLAIM='PRIVATE_SOFT_ONLY_NOT_OPERATIONAL'
PORT_MEASURE={'JOINT_SENSOR':'FINITE_MARK_COUNTING','EXPOSURE_COUNT':'COUNTING','INVERSE_OPERATOR':'COUNTING'}
PARENT='24fe4c73cdbd1f9ca2afc9e75e76e61c10d78ff67ea24e88e01a566326773aae'


def canonical(x):return json.dumps(x,sort_keys=True,separators=(',', ':'),allow_nan=False,ensure_ascii=True)

def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()

def rq(x):
    if type(x)is not str:raise ReviewRefusal('untyped number')
    try: v=Q(x)
    except (TypeError,ValueError,ZeroDivisionError) as e: raise ReviewRefusal('bad rational') from e
    if str(v)!=x:raise ReviewRefusal('noncanonical rational')
    return v

STATES=list(product((0,1),repeat=4))
RAW_PRIOR=[Q(1+2*(h==g)+3*(h==c)+4*(g==o)) for h,g,c,o in STATES]
PRIORDEN=sum(RAW_PRIOR,Q(0))
MODEL_ID='FFBBP_D24AY_TINY_HGCO_CONTRACT_DEMONSTRATOR_V1'
MODEL_SHA=digest({'model_id':MODEL_ID,'worlds':[list(v) for v in STATES],
                  'prior':[str(v/PRIORDEN) for v in RAW_PRIOR], 'measure':'FINITE_HGCO_COUNTING'})


def independent_factor(case):
    ops=case['observations']
    if not ops:raise ReviewRefusal('empty opportunities')
    port=ops[0]['port']
    if port not in PORT_MEASURE or any(o['port']!=port for o in ops):raise ReviewRefusal('port mismatch')
    vals=[]
    for h,g,c,o in STATES:
        if port=='JOINT_SENSOR':
            p=Q(0)
            for u in (0,1):
                term=Q(2,5) if u==0 else Q(3,5)
                for op in ops:
                    if op['status']=='UNAVAILABLE':continue
                    if op['sensor']=='A': e=Q(2+h+g+u,8)
                    elif op['sensor']=='B':e=Q(1+g+o+u,8)
                    else:raise ReviewRefusal('toy sensor unsupported')
                    if op['status']=='SCHEDULED_MISSING':term*=Q(2+g+u,8)
                    elif op['marks']==['1']:term*=e
                    elif op['marks']==['0']:term*=1-e
                    elif op['marks']==[]:term*=Q(1,2)*(1-e)
                    else:raise ReviewRefusal('unknown sensor mark')
                p+=term
            vals.append(p)
        elif port=='EXPOSURE_COUNT':
            if len(ops)!=1:raise ReviewRefusal('count duplicate')
            op=ops[0]
            if op['status']=='UNAVAILABLE': vals.append(Q(1));continue
            if op['status']=='SCHEDULED_MISSING':vals.append(Q(1+c,4));continue
            if rq(op['exposure'])==0:vals.append(Q(1));continue
            if rq(op['exposure'])!=2:raise ReviewRefusal('not frozen count exposure')
            p=Q(1+2*c+h,8);n=op['marks']
            vals.append({'0':(1-p)**2,'1':2*p*(1-p),'2':p*p}[n[0]])
        else:
            if len(ops)!=1:raise ReviewRefusal('operator duplicate')
            op=ops[0];p=Q(2+2*o+g+c,8)
            if op['status']=='UNAVAILABLE':vals.append(Q(1))
            elif op['status']=='SCHEDULED_MISSING':vals.append(Q(1+o,4))
            elif op['marks']==['1']:vals.append(p)
            elif op['marks']==['0']:vals.append(1-p)
            else:raise ReviewRefusal('bad inverse mark')
    return vals


def check_case_record(r):
    if r['schema']!=EVENT or r['clock_contract']!='EXACT_EPOCH_TIME' or r['worker_role']!='CONDITIONAL_LIKELIHOOD_ONLY':
        raise ReviewRefusal('scope clock or worker role violation')
    if rq(r['physical_time'])<0:raise ReviewRefusal('bad clock')
    sc=r['source_case'];pr=r['proposal']
    if sc['model_id']!=MODEL_ID or sc['source_class']!='SYNTHETIC_TEST_ONLY' or sc['source_revision']!=f"{r['block_id']}:r{r['revision']}":
        raise ReviewRefusal('source profile mismatch')
    if sc['conditional_independence_declaration']!='SYNTHETIC_CONDITIONAL_INDEPENDENCE_OF_BLOCKS_GIVEN_ALL_HGCO':
        raise ReviewRefusal('unsupported independence premise')
    obs=sc['observations'];blocks={x['block_id'] for x in obs}
    if blocks!={r['block_id']} or len(sc['factor_commitments'])!=1:raise ReviewRefusal('blocks not joint')
    kinds={q['port'] for q in obs}
    if len(kinds)!=1:raise ReviewRefusal('mixed ports')
    roots=[q['raw_root'] for q in obs if q['raw_root'] is not None]
    if len(set(roots))!=len(roots):raise ReviewRefusal('duplicate raw root within block')
    if any(x not in roots for x in sc['derived_raw_roots']):raise ReviewRefusal('derived cross source')
    if pr['block_id']!=r['block_id'] or pr['model_digest']!=MODEL_SHA or pr['role']!='CONDITIONAL_LIKELIHOOD_ONLY' or pr['port'] not in PORT_MEASURE or pr['base_measure']!=PORT_MEASURE[pr['port']]:
        raise ReviewRefusal('proposal type/model mismatch')
    for op in obs:
        if op['status'] not in ('ACTIVE','UNAVAILABLE','SCHEDULED_MISSING') or (op['status']=='UNAVAILABLE' and (op['marks'] or op['raw_root'] is not None)) or (op['status']=='SCHEDULED_MISSING' and op['marks']):
            raise ReviewRefusal('source opportunity invalid')
    source_case_sha=digest({'schema':'FFBBP_D24AY_SOURCE_CASE_V1',**sc})
    # D24AY digest stores factor_commitments as array pair, same as parsed list.
    if pr['source_case_sha256']!=source_case_sha:raise ReviewRefusal('source digest invalid')
    vals=independent_factor(sc)
    if [str(v) for v in vals]!=pr['likelihoods']:raise ReviewRefusal('factor values disagree with independent law')
    table_sha=digest({'block_id':r['block_id'],'model_digest':MODEL_SHA,'port':pr['port'],
             'base_measure':pr['base_measure'],'likelihoods':[str(v) for v in vals]})
    if sc['factor_commitments']!=[[r['block_id'],table_sha]]:raise ReviewRefusal('factor commitment mismatch')
    return vals


def recompute(records):
    probs=[]
    for i in range(16):
        p=RAW_PRIOR[i]/PRIORDEN
        for rec in records:
            p*=independent_factor(rec['source_case'])[i]
        probs.append(p)
    denom=sum(probs,Q(0))
    if denom<=0:raise ReviewRefusal('zero evidence')
    post=[p/denom for p in probs]
    marg={}
    for index,field in enumerate('HGCO'):
        marg[field]=[str(sum((post[i] for i,state in enumerate(STATES) if state[index]==bit),Q(0))) for bit in (0,1)]
    return {'evidence':str(denom), 'posterior':[str(p) for p in post],'marginals':marg,
            'active_blocks':[{'block_id':q['block_id'],'revision':q['revision'],
                'epoch':q['source_case']['observations'][0]['epoch'],
                'source_case_sha256':q['proposal']['source_case_sha256'],
                'factor_sha256':q['source_case']['factor_commitments'][0][1]} for q in sorted(records,key=lambda x:x['block_id'])]}


def review(doc):
    if type(doc)!=dict or set(doc)!=set(['schema','classification','claim','model_role','parent_D24AY_sha256',
       'independent_native_W3W4_port_parity','real_actor_attribution','continuous_Beta_precision_certified','cases']):
        raise ReviewRefusal('unexpected scientific evidence schema')
    if (doc['schema']!=SCHEMA or doc['classification']!='PRIVATE' or doc['claim']!=CLAIM
        or doc['model_role']!='SYNTHETIC_TEST_ONLY' or doc['parent_D24AY_sha256']!=PARENT
        or any(doc[x] is not False for x in ('independent_native_W3W4_port_parity','real_actor_attribution','continuous_Beta_precision_certified'))):
        raise ReviewRefusal('unsupported scientific claim')
    if {x['initial_B_status'] for x in doc['cases']}!={'ACTIVE','UNAVAILABLE','SCHEDULED_MISSING'}:
        raise ReviewRefusal('missing source modes')
    for case in doc['cases']:
        active={};prev='GENESIS'
        if len(case['events'])!=5:raise ReviewRefusal('missing revisions')
        for idx,event in enumerate(case['events'],1):
            r=event['revision'];vals=check_case_record(r)
            bodysha=hashlib.sha256(canonical(r).encode()).hexdigest()
            tip=digest({'schema':EVENT,'generation':idx,'prev_digest':prev,'event_sha256':bodysha})
            if event['generation']!=idx or event['journal_tip']!=tip:
                raise ReviewRefusal('event chain mismatched')
            old=active.get(r['block_id']);previous_rev=old['revision'] if old else None
            if r['revision']!=(previous_rev+1 if old else 1) or r['supersedes']!=previous_rev:
                raise ReviewRefusal('revision replay invalid')
            active[r['block_id']]=r
            roots={};nuisance={};clocks={}
            for x in active.values():
                for op in x['source_case']['observations']:
                    key=op['raw_root'];block=x['block_id'];epoch=op['epoch']
                    if epoch in clocks and clocks[epoch]!=x['physical_time']:raise ReviewRefusal('time conflict')
                    clocks[epoch]=x['physical_time']
                    if key is not None:
                        if key in roots and roots[key]!=block:raise ReviewRefusal('source duplicate')
                        roots[key]=block
                    if op['shared_nuisance'] is not None:
                        nk=(epoch,op['shared_nuisance'])
                        if nk in nuisance and nuisance[nk]!=block:raise ReviewRefusal('nuisance split')
                        nuisance[nk]=block
            if event['snapshot']!=recompute(list(active.values())):
                raise ReviewRefusal('independent rational replay mismatch')
            prev=tip
        if case['final_generation']!=5 or case['tip']!=prev:raise ReviewRefusal('last owner position invalid')
    return {'status':'PASS_SOURCE_SCOPED_ONLY','independent_cases':len(doc['cases']),
       'independent_event_updates':sum(len(x['events']) for x in doc['cases']),
       'states_per_case':16,'certified_native_integration':False,'independent_math':'EXACT_RATIONAL'}


if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: verify_d24az_independent.py WITNESS.json')
    try:r=review(json.loads(Path(sys.argv[1]).read_text()))
    except (ReviewRefusal,KeyError,IndexError,TypeError,ValueError) as exc:
        print('REFUSED:',exc,file=sys.stderr);sys.exit(1)
    print(json.dumps(r,sort_keys=True,indent=2))
