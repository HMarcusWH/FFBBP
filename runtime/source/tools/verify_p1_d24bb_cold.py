"""Read-only independent D24BB P1 joint-coordinate and source/factor reviewer.

Does NOT import P1 production bridge, D24BA producer, D24BB producer, or P1
journal writer.  The D24BB independent source-law reference remains the math
owner. Signed source identity / malicious-host rollback remains OUT OF SCOPE.
"""
from __future__ import annotations
from collections import defaultdict
from itertools import product
from pathlib import Path
from hashlib import sha256
import json,math,sqlite3,sys
from tools.verify_d24bb_independent import (
    review,clock_source_checks,clock_buckets,Refusal as MathRefusal)
from tools import verify_d24ba_independent as ref
from tools.verify_d24bb_journal_readonly import verify as verify_original

SCHEMA='FFBBP_P1_D24BB_CROSS_EPOCH_FACTOR_OWNER_V1'
PROFILE_ID='D24BB_SHARED_DISCRETE_CLOCK_HGCO_V1'
MODEL_IDENTITY='88e4a8527b4f17f0a928ce800d7c3d0d4e423e23897d93fb699582eb77908d74'
CARD_SHA='d2a4749942453c56b54719dec58f69d5ef88ffdda4f21ecb5b4358e34a937970'
FAMS=('HG','C','O','CC')

class Refusal(ValueError):pass

def canon(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,allow_nan=False,separators=(',',':'))
def sha_string(x):return sha256(x.encode()).hexdigest()

def independent_full_joint(native,clocked):
    """Construct unnormalized path density from scratch, terminal-state-first."""
    ref.certified_source(native)
    cc_ops=clock_source_checks(clocked,native)
    g={(f,k):ref.o_conditional(f,k,native['O']) for f in (-1,1) for k in (0,1)}
    hg=native['HG']['epochs']; c=native['C']['epochs']
    l0={s:ref.hg_likelihood(s,hg[0])*ref.c_likelihood(s,c[0]) for s in ref.STATES}
    l1={s:ref.hg_likelihood(s,hg[1])*ref.c_likelihood(s,c[1]) for s in ref.STATES}
    mass={}
    for s1 in ref.STATES:
        trailing=l1[s1]*g[(s1[1],s1[2])][0]
        for s0 in ref.STATES:
            raw=ref.prior(s0)*l0[s0]*ref.transition(s0,s1)*trailing
            if raw<=0:continue
            lik=math.fsum(clock_buckets(s0,s1,cc_ops,'SHARED_CLOCK').values())
            value=raw*lik
            if value>0:mass[(s0,s1)]=value
    norm=math.fsum(mass.values())
    if not math.isfinite(norm) or norm<=0:raise Refusal('independent evidence nonpositive')
    return {key:value/norm for key,value in mass.items()},norm

def _raws(native,clocked):
    records=[];seen=set()
    for fam in ('HG','C','O'):
        case=native[fam]
        if fam in ('HG','C'):
            seq=[(i,x) for i,ep in enumerate(case['epochs']) for x in ep['opportunities']]
        else:
            seq=[(1,x) for x in case['opportunities']]
        for epoch,o in seq:
            root=o.get('raw_origin_id',o.get('source_id'))
            if root is not None:
                if root in seen:raise Refusal('cross-family reused raw origin')
                seen.add(root)
            records.append((fam,epoch,o['sensor'],o['status'],root))
    for o in clocked['opportunities']:
        root=o['raw_origin_id']
        if root is not None:
            if root in seen:raise Refusal('clock raw root collides with native source')
            seen.add(root)
        records.append(('CC',None,o['sensor'],o['status'],root))
    return records

def _check_projection(p,active,gen,tip):
    if type(p)!=dict or p.get('schema')!=SCHEMA or p.get('model_profile_id')!=PROFILE_ID or \
        p.get('model_profile_digest')!=MODEL_IDENTITY or p.get('claim')!='PRIVATE_SOFT_ONLY_SYNTHETIC_NOT_OPERATIONAL' or \
        p.get('real_world_qualified') is not False or p.get('source_generation')!=gen or \
        p.get('source_chain_tip_sha')!=tip or p.get('d24bb_clock_card_sha')!=CARD_SHA:
        raise Refusal('P1 profile or source generation substituted')
    if p.get('physical_transition_epoch_ids')!=[0,1] or \
       p.get('O_reported_t2_conditions_on_state_epoch')!=1 or \
       p.get('clocked_t_half_does_not_create_a_transition') is not True or \
       p.get('no_derived_proposals_as_evidence') is not True:
        raise Refusal('P1 physical clock semantics violated')
    expected_all=set(active)==set(FAMS)
    if p.get('model_complete') is not expected_all or len(p.get('epochs',[]))!=2 or \
       len(p.get('source_cards',[]))!=len(active):
        raise Refusal('P1 scope completeness or source register false')
    if {x['source_id'].removeprefix('D24BB_NATIVE_SOURCE_') for x in p['source_cards']}!=set(active):
        raise Refusal('source card family mismatch')
    for card in p['source_cards']:
        fam=card['source_id'].removeprefix('D24BB_NATIVE_SOURCE_')
        raw=active[fam]['case']
        key='case_sha256' if fam=='HG' else 'source_sha256'
        if (card['byte_root_sha256']!=raw[key] or card['source_class']!='SYNTHETIC' or
            card['partition']!='RESEARCH' or card['rights_status']!='UNASSESSED'):
            raise Refusal('source origin/partition/digest changed')
    projected=p.get('native_opportunities',[])
    by_key={(x['channel_id'],x['epoch_id'],x['sensor_id']):x for x in projected}
    expected=[];roots=set()
    for fam in ('HG','C','O'):
        if fam not in active:continue
        case=active[fam]['case']
        seq=([(i,o) for i,ep in enumerate(case['epochs']) for o in ep['opportunities']]
            if fam in ('HG','C') else [(1,o) for o in case['opportunities']])
        for epoch,o in seq:
            root=o.get('raw_origin_id',o.get('source_id'));expected.append((fam,epoch,o['sensor']))
            z=by_key.get((fam,epoch,o['sensor']))
            if z is None or z['raw_event_id']!=root or z['channel_id']!=fam:
                raise Refusal('native opportunity source or state not bound')
            if o['status']=='UNAVAILABLE' and (z['status']!='UNAVAILABLE' or root is not None):
                raise Refusal('unavailable manufactured as evidence')
            if o['status']=='SCHEDULED_MISSING' and z['status']!='SCHEDULED_MISSING':
                raise Refusal('reporting-missing source dropped')
            if o['status']=='ACTIVE' and z['status'] not in ('ACTIVE_EMPTY','ACTIVE_MARKED'):
                raise Refusal('active empty/marked conflated')
            if root:
                if root in roots:raise Refusal('raw source reused')
                roots.add(root)
    if len(projected)!=len(expected) or len(by_key)!=len(expected):
        raise Refusal('native opportunity missing/duplicated')
    cc=p.get('clocked_opportunities',[])
    if 'CC' in active:
        raw=active['CC']['case']
        if len(cc)!=2 or {x['sensor'] for x in cc}!={'A','B'}:
            raise Refusal('clock opportunity multiplicity')
        for row in raw['opportunities']:
            z=next(x for x in cc if x['sensor']==row['sensor'])
            if z['status']!=row['status'] or z['raw_event_id']!=row['raw_origin_id'] or \
               z['latent_epoch_support']!=[0,1] or z['shared_clock_prior']!=[[2,5],[3,5]]:
                raise Refusal('discrete clock origin/prior falsified')
            if z['exposure_float64']!=float(row['exposure']).hex():
                raise Refusal('clock exposure altered')
            if row['raw_origin_id']:
                if row['raw_origin_id'] in roots:raise Refusal('clock source reused')
                roots.add(row['raw_origin_id'])
        cf=p.get('cross_epoch_clock_factor')
        if not isinstance(cf,dict) or cf['raw_event_ids']!=sorted(x['raw_origin_id'] for x in raw['opportunities'] if x['raw_origin_id']) or \
          cf['integrated_at_path_level_before_normalization'] is not True or cf['prior_mass']!=['2/5','3/5']:
            raise Refusal('clock factor dependencies/density omitted')
    elif cc or p.get('cross_epoch_clock_factor') is not None:
        raise Refusal('unobserved clock source artificially added')
    factors=p.get('factors',[])
    factor_roots=set()
    for f in factors:
        if f['source_revision_id']!=tip or f['base_measure_id'] not in {
            'MARKED_POINT_PROCESS_MIXED_DISCRETE_LEBESGUE','COUNTING_TIMES_MARK_LEBESGUE',
            'ACTIVE_READINGS_LEBESGUE_WITH_REPORT_MASS'}:
            raise Refusal('wrong factor law/source revision')
        if not f['joint_dependency_id'] or not f['shared_nuisance_id']:
            raise Refusal('independent nuisance incorrectly asserted')
        for root in f['raw_event_ids']:
            if root in factor_roots:raise Refusal('double counted raw root')
            factor_roots.add(root)
    native_roots={z['raw_event_id'] for z in projected if z['raw_event_id'] is not None}
    if factor_roots!=native_roots:raise Refusal('source factor omitted or invented')
    if p.get('factor_commitment')!=sha_string(canon(factors)):
        raise Refusal('factor commitment inconsistent with complete record')
    expected_factors=set()
    for fam in ('HG','C','O'):
        if fam not in active:continue
        case=active[fam]['case']
        seq=([(i,o) for i,ep in enumerate(case['epochs']) for o in ep['opportunities']]
             if fam in ('HG','C') else [(1,o) for o in case['opportunities']])
        for epoch,o in seq:
            if o.get('raw_origin_id',o.get('source_id')) is not None:
                expected_factors.add(f'D24BB:{fam}:{epoch}')
    if {f['factor_id'] for f in factors}!=expected_factors or len(factors)!=len(expected_factors):
        raise Refusal('native conditional factors omitted or multiplied')

def verify(dbpath):
    prior=verify_original(dbpath) # Original independent D24BB journal + marginal reviewer.
    if prior['kind']!='SHARED_CLOCK':raise Refusal('independent-clock model not admitted')
    with sqlite3.connect('file:'+Path(dbpath).resolve().as_posix()+'?mode=ro',uri=True) as db:
        events=db.execute('SELECT generation,body,body_sha,tip_sha FROM events ORDER BY generation').fetchall()
        rows=db.execute('''SELECT generation,event_body_sha,projection_json,projection_sha,
                            full_joint_json,full_joint_sha,model_profile_digest
                            FROM p1_d24bb_binding ORDER BY generation''').fetchall()
    if len(rows)!=len(events):raise Refusal('missing P1 source bindings')
    active={};complete=0;coords=0;max_abs_error=0.;checks=[]
    for (gen,body,bsha,tip), (rn,rb,pjson,p_sha,jjson,jsha,mid) in zip(events,rows):
        if gen!=rn or bsha!=rb or sha_string(pjson)!=p_sha or mid!=MODEL_IDENTITY:
            raise Refusal('P1 source binding/hash mismatch')
        record=json.loads(body);active[record['family']]=record
        proj=json.loads(pjson)
        if canon(proj)!=pjson:raise Refusal('noncanonical P1 contract')
        _check_projection(proj,active,gen,tip)
        if set(active)==set(FAMS):
            if jjson is None or sha_string(jjson)!=jsha:raise Refusal('missing full joint digest')
            obj=json.loads(jjson)
            if canon(obj)!=jjson or obj.get('schema')!=SCHEMA+'_FULL_JOINT' or \
               obj.get('model_profile_id')!=PROFILE_ID or obj.get('complete_coordinate_count')!=10000:
                raise Refusal('bad full joint support/model contract')
            native={f:active[f]['case'] for f in ('HG','C','O')}; cc=active['CC']['case']
            independent=review(native,cc,'SHARED_CLOCK')
            expected,evidence=independent_full_joint(native,cc)
            if not math.isclose(evidence,independent['evidence_density'],rel_tol=4e-10,abs_tol=4e-14):
                raise Refusal('independent evidence crosscheck failed')
            rows2=obj.get('coordinates')
            if type(rows2)!=list or len(rows2)!=len(expected):
                raise Refusal('full joint coordinate support missing')
            actual={}
            for row in rows2:
                if type(row)!=dict or set(row)!={'s0','s1','probability_binary64_hex'}:
                    raise Refusal('noncanonical coordinate encoding')
                key=(tuple(row['s0']),tuple(row['s1']))
                if key in actual:raise Refusal('repeated coordinate')
                try:val=float.fromhex(row['probability_binary64_hex'])
                except (ValueError,TypeError):raise Refusal('bad binary64')
                if val<0 or not math.isfinite(val):raise Refusal('invalid coordinate mass')
                actual[key]=val
            if set(actual)!=set(expected):raise Refusal('posterior support altered')
            err=max(abs(actual[k]-expected[k]) for k in expected)
            max_abs_error=max(max_abs_error,err)
            if any(not math.isclose(actual[k],expected[k],rel_tol=4e-10,abs_tol=4e-14) for k in expected):
                raise Refusal('full joint differs from independent reference')
            if not math.isclose(math.fsum(actual.values()),1,abs_tol=5e-12):
                raise Refusal('posterior not normalized')
            if not math.isclose(float.fromhex(obj['evidence_density_float64_hex']),evidence,rel_tol=4e-10,abs_tol=4e-14):
                raise Refusal('independent evidence denominator mismatch')
            checks.append({'generation':gen,'coordinates':len(actual),'maximum_absolute_coordinate_error':err,
                           'evidence_density':evidence})
            complete+=1;coords+=len(actual)
        elif jjson is not None or jsha is not None:
            raise Refusal('partial source state forged full posterior')
    return {'schema':'FFBBP_P1_D24BB_INDEPENDENT_FULL_COORDINATE_REVIEW_V1',
        'status':'PASS_SCOPED_DISCRETE_CLOCK_ONLY','claim':'PRIVATE_SOFT_ONLY',
        'events_reviewed':len(events),'complete_generations':complete,
        'complete_coordinates_checked':coords,'max_absolute_coordinate_difference':max_abs_error,
        'clock_prior_exact_rational':[[2,5],[3,5]],'checks':checks,
        'no_N29_equivalence':True,'no_real_source_authentication':True,
        'no_independent_malicious_host_custody':True}

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: python -m tools.verify_p1_d24bb_cold PATH.sqlite')
    print(json.dumps(verify(sys.argv[1]),sort_keys=True,indent=2))
