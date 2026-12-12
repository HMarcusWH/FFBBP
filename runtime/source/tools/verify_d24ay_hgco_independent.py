"""Independently recomputed 16-world synthetic H/G/C/O reference.

Does not import the new typed owner/producer.  This is a *toy* mathematical
oracle, not a native W3/W4/C/O integration or real-source verification.
"""
import hashlib,json,sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path

class Refusal(ValueError): pass


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def review(witness:dict):
    expected={'schema','classification','claim','source_class','model_id','model_digest',
              'native_HGCO_integration_qualified','real_source_or_actor_inference',
              'new_B_task_acceptances','cases'}
    if set(witness)!=expected:raise Refusal('extra or missing witness status fields')
    if witness.get('schema')!='FFBBP_D24AY_TYPED_HGCO_TINY_WITNESS_V1':raise Refusal('unsupported witness')
    if witness.get('classification')!='PRIVATE' or witness.get('claim')!='SOFT_ONLY' or witness.get('source_class')!='SYNTHETIC_TEST_ONLY':raise Refusal('scope violation')
    if witness.get('model_id')!='FFBBP_D24AY_TINY_HGCO_CONTRACT_DEMONSTRATOR_V1':raise Refusal('unsupported model')
    if witness.get('native_HGCO_integration_qualified') is not False or witness.get('real_source_or_actor_inference') is not False or witness.get('new_B_task_acceptances')!=0:raise Refusal('forged scientific acceptance')
    statuses=('ACTIVE','UNAVAILABLE','SCHEDULED_MISSING')
    cases=witness.get('cases')
    if type(cases)!=list or len(cases)!=3 or {c.get('sensor_B_status') for c in cases}!=set(statuses):raise Refusal('missing frozen synthetic cases')
    evidence_by_status={}
    worlds=list(product((0,1),repeat=4))
    prior=[F(1+2*(h==g)+3*(h==c)+4*(g==o)) for h,g,c,o in worlds]
    priorZ=sum(prior)
    model_digest=digest({'model_id':witness['model_id'],'worlds':[list(w) for w in worlds],
        'prior':[str(p/priorZ) for p in prior],'measure':'FINITE_HGCO_COUNTING'})
    if witness['model_digest']!=model_digest:raise Refusal('model digest mismatch')
    for record in cases:
        if set(record)!={'sensor_B_status','source_sha256','factor_count','table_digests',
          'evidence_exact','posterior_exact','marginals_exact'}:raise Refusal('extra or missing source case')
        mode=record['sensor_B_status'];vals=[];factor_masses={'AB0':[],'C1':[],'O1':[]}
        for h,g,c,o in product((0,1),repeat=4):
            prior=F(1+2*(h==g)+3*(h==c)+4*(g==o))
            ab=F(0)
            for u,nuisance_p in ((0,F(2,5)),(1,F(3,5))):
                pa=F(2+h+g+u,8)
                pb=F(1+g+o+u,8)
                if mode=='ACTIVE':bobs=1-pb
                elif mode=='UNAVAILABLE':bobs=F(1)
                else:bobs=F(2+g+u,8)
                ab+=nuisance_p*pa*bobs
            pcount=F(1+2*c+h,8)
            count=2*pcount*(1-pcount)
            obs_operator=F(2+2*o+g+c,8)
            vals.append(prior*ab*count*obs_operator)
            factor_masses['AB0'].append(ab)
            factor_masses['C1'].append(count)
            factor_masses['O1'].append(obs_operator)
        Z=sum(vals);priorZ=sum(F(1+2*(h==g)+3*(h==c)+4*(g==o)) for h,g,c,o in product((0,1),repeat=4))
        expected_ev=Z/priorZ
        expected_p=tuple(x/Z for x in vals)
        if F(record['evidence_exact'])!=expected_ev or tuple(map(F,record['posterior_exact']))!=expected_p:
            raise Refusal('source factor or joint posterior mismatched independent direct enumeration')
        if len(record['posterior_exact'])!=16 or record.get('factor_count')!=3 or len(record.get('table_digests',[]))!=3:
            raise Refusal('incomplete ports or posterior')
        ports={'AB0':('JOINT_SENSOR','FINITE_MARK_COUNTING'),
               'C1':('EXPOSURE_COUNT','COUNTING'),'O1':('INVERSE_OPERATOR','COUNTING')}
        ordered=[]
        for key in ('AB0','C1','O1'):
            port,measure=ports[key]
            ordered.append(digest({'block_id':key,'model_digest':model_digest,'port':port,
                       'base_measure':measure,'likelihoods':[str(m) for m in factor_masses[key]]}))
        if ordered!=record['table_digests']:raise Refusal('tampered likelihood table commitments')
        observations=[
          {'block_id':'AB0','epoch':0,'sensor':'A','port':'JOINT_SENSOR','status':'ACTIVE',
             'marks':['1'],'raw_root':'camera-A0','shared_nuisance':'nuisance-epoch0','exposure':None},
          {'block_id':'AB0','epoch':0,'sensor':'B','port':'JOINT_SENSOR','status':mode,
             'marks':['0'] if mode=='ACTIVE' else [],'raw_root':None if mode=='UNAVAILABLE' else 'raw-B0',
             'shared_nuisance':'nuisance-epoch0','exposure':None},
          {'block_id':'C1','epoch':1,'sensor':'COUNT','port':'EXPOSURE_COUNT','status':'ACTIVE',
             'marks':['1'],'raw_root':'meter-count1','shared_nuisance':None,'exposure':'2'},
          {'block_id':'O1','epoch':1,'sensor':'OPERATOR','port':'INVERSE_OPERATOR','status':'ACTIVE',
             'marks':['1'],'raw_root':'meter-operator1','shared_nuisance':None,'exposure':None}]
        source_digest=digest({'schema':'FFBBP_D24AY_SOURCE_CASE_V1','model_id':witness['model_id'],
         'source_revision':'synthetic-rev-1','source_class':'SYNTHETIC_TEST_ONLY',
         'observations':sorted(observations,key=lambda x:(x['epoch'],x['block_id'],x['sensor'])),
         'derived_raw_roots':['camera-A0'],
         'factor_commitments':[['AB0',ordered[0]],['C1',ordered[1]],['O1',ordered[2]]],
         'conditional_independence_declaration':'SYNTHETIC_CONDITIONAL_INDEPENDENCE_OF_BLOCKS_GIVEN_ALL_HGCO'})
        if record['source_sha256']!=source_digest:raise Refusal('unrecognized source revision/digest')
        expected_m={}
        for pos,name in enumerate(('H','G','C','O')):
            actual=F(record['marginals_exact'][name]['1'])
            target=sum(p for j,p in enumerate(expected_p) if list(product((0,1),repeat=4))[j][pos]==1)
            if actual!=target:raise Refusal('marginal does not match same joint')
            expected_m[name]=target
        evidence_by_status[mode]=expected_ev
    if len(set(evidence_by_status.values()))!=3:
        raise Refusal('active/scheduled-missing/unavailable collapse')
    return {'decision':'PASS_INDEPENDENT_SYNTHETIC_HGCO_16_WORLD_REFERENCE_ONLY',
            'cases_checked':3,'worlds_per_case':16,'model':'SYNTHETIC_TEST_ONLY',
            'native_HGCO_integrated':False}

if __name__=='__main__':
    v=json.loads(Path(sys.argv[1]).read_text());print(json.dumps(review(v),sort_keys=True))
