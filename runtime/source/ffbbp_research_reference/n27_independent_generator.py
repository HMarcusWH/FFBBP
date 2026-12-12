"""N27 physically explicit source-separated simulator. DO NOT import N27 inferencer.

A and SENSOR have genuinely different physical response laws, but identical
observable H/C/O joint laws after unobserved physical responses are integrated.
The output's physical truth is held in a separate evaluator-only object, NEVER
injected into posterior evaluation or source observation records.
"""
from __future__ import annotations
import hashlib,json,math,random

FROZEN_MODELS=(
 'FIELD_PHYSICAL','SENSOR_COMMON_EQUIV','GROUP_INTERACTION','MISSINGNESS_ONLY','INDEPENDENT_NULL')
PHYSICAL_GENERATIVE={
 'FIELD_PHYSICAL':      {'stay':.83,'cnt':.50,'op':.80,'miss_neg':.25,'miss_pos':.25,'world':'TWO_PHYSICAL_RESPONSES_CAUSED_BY_COMMON_FIELD'},
 'SENSOR_COMMON_EQUIV': {'stay':.83,'cnt':.50,'op':.80,'miss_neg':.25,'miss_pos':.25,'world':'INDEPENDENT_PHYSICAL_RESPONSES_SHARED_SENSOR_DRIFT'},
 'GROUP_INTERACTION':   {'stay':.78,'cnt':.12,'op':.15,'miss_neg':.25,'miss_pos':.25,'world':'SECOND_AGENT_DIRECTLY_COPIES_FIRST'},
 'MISSINGNESS_ONLY':    {'stay':.88,'cnt':.0,'op':.0,'miss_neg':.12,'miss_pos':.80,'world':'INFORMATIVE_SENSOR_REPORT_SELECTION'},
 'INDEPENDENT_NULL':    {'stay':.50,'cnt':.0,'op':.0,'miss_neg':.35,'miss_pos':.35,'world':'INDEPENDENT_AGENTS_AND_OBSERVATIONS'},
}

def compact(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=False)
def hash_record(x):return hashlib.sha256(compact(x).encode()).hexdigest()
def coin(r,prob):return r.random()<prob
def sgn(r):return 1 if coin(r,.5) else -1

def poisson(r,rate):
    # Independently structured exact Poisson inverse sampler on full N0 support.
    threshold=math.exp(-rate);acc=1.;k=0
    while True:
        acc*=r.random()
        if acc<=threshold:return k
        k+=1
        if k>10000:raise RuntimeError('improbable Poisson resource escape')

def sample_case(protocol,mechanism,partition,index):
    if mechanism not in FROZEN_MODELS:raise ValueError('unrecognized causal world')
    spec=protocol['splits'][partition]
    if index<0 or index>=spec['worlds_per_model']:raise ValueError('outside frozen sample budget')
    # One independent RNG per physical world; no stochastic generator shared
    # with the inference implementation, study statistic, or oracle reviewer.
    case_id=f'{partition}-{mechanism}-{index:03d}'
    seed=int(hashlib.sha256(f'{protocol["protocol_sha256"]}/{spec["seed"]}/{case_id}'.encode()).hexdigest()[:16],16)
    r=random.Random(seed)
    v=PHYSICAL_GENERATIVE[mechanism]
    field=sgn(r);obs=[];phys=[]
    for t in range(6):
        if t and not coin(r,v['stay']):field=-field
        if mechanism=='FIELD_PHYSICAL':
            physical_a=field if coin(r,.90) else -field
            physical_b=field if coin(r,.90) else -field
            y_a=physical_a if coin(r,.85) else -physical_a
        elif mechanism=='SENSOR_COMMON_EQUIV':
            physical_a,physical_b=sgn(r),sgn(r)
            y_a=field if coin(r,.78) else -field
        elif mechanism=='GROUP_INTERACTION':
            physical_a=field
            physical_b=physical_a if coin(r,.90) else -physical_a
            y_a=physical_a if coin(r,.85) else -physical_a
        else:
            physical_a,physical_b=sgn(r),sgn(r)
            y_a=sgn(r)
        if t==2:
            status='UNAVAILABLE';y_b=None
        else:
            pm=v['miss_pos'] if field==1 else v['miss_neg']
            if coin(r,pm):status='SCHEDULED_MISSING';y_b=None
            else:
                status='ACTIVE'
                if mechanism in ('FIELD_PHYSICAL','GROUP_INTERACTION'):
                    y_b=physical_b if coin(r,.85) else -physical_b
                elif mechanism=='SENSOR_COMMON_EQUIV':
                    y_b=field if coin(r,.78) else -field
                else:y_b=sgn(r)
        exposure=1.0+.1*(t%3)
        rate=2.0*exposure*math.exp(v['cnt']*field)
        y_c=poisson(r,rate)
        y_o=r.gauss(v['op']*field,1.0)
        root={
            'H_A':f'{case_id}:raw-H-A:{t}',
            'H_B':None if status=='UNAVAILABLE' else f'{case_id}:raw-H-B:{t}',
            'C':f'{case_id}:raw-C:{t}',
            'O':f'{case_id}:raw-O:{t}' }
        obs.append({'epoch':t,'time':t,'h_a':y_a,'h_b':y_b,'b_status':status,'c_count':y_c,
                    'c_exposure':exposure,'o_value':y_o,'source_roots':root})
        phys.append({'epoch':t,'physical_response_A':physical_a,'physical_response_B':physical_b,
                     'hidden_common_process':field,'mechanism_physical_definition':v['world']})
    observations={'schema':'FFBBP_N27_SOURCE_SEPARATED_OBSERVATION_V1',
                  'law_sha256':protocol['law_sha256'],'protocol_sha256':protocol['protocol_sha256'],
                  'case_id':case_id,'partition':partition,'source_role':'INFERENCE_OBSERVATIONS_ONLY','epochs':obs}
    observations['source_sha256']=hash_record(observations)
    truth={'schema':'FFBBP_N27_EVALUATOR_ONLY_CAUSAL_TRUTH_V1','case_id':case_id,'partition':partition,
           'true_mechanism':mechanism,'physical_history':phys,'observation_source_sha256':observations['source_sha256'],
           'sealed_from_inference':True}
    truth['truth_sha256']=hash_record(truth)
    return observations,truth
