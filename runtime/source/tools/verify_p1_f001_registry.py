"""Fail-closed source-pinned checker for F001/P1 *synthetic-only* registry.

Not a validator of likelihood normalization or a real source rights decision.
"""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
from ffbbp.p1_f001_contracts import ModelProfile,Refusal

EXPECTED_KEYS={'N29_TWO_EPOCH','D24AY_TINY','D24BA_NATIVE_W3_W4','D24BB_REGISTERED_CLOCK',
               'D24BC_CONTINUOUS_CLOCK','B017_D24BT14'}

def check(file:Path, source:Path):
    data=json.loads(file.read_text('utf8'))
    if data.get('schema')!='FFBBP_F001_P1_REFERENCE_PROFILE_REGISTRY_V1':raise Refusal('REGISTRY_SCHEMA')
    profiles=data.get('profiles')
    if not isinstance(profiles,list) or len(profiles)!=6 or {p.get('profile_key') for p in profiles}!=EXPECTED_KEYS:
        raise Refusal('REGISTRY_COVERAGE')
    digests={}
    for c in profiles:
        rel=Path(c['implementation_file'])
        if rel.is_absolute() or '..' in rel.parts:raise Refusal('SOURCE_PATH_ESCAPE')
        p=source/rel
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=c['implementation_sha256']:
            raise Refusal('SOURCE_SHA_MISMATCH',str(rel))
        if c.get('real_world_admitted') is not False or c['admission_status']=='QUALIFIED_REAL_PROFILE':
            raise Refusal('UNSUPPORTED_CLAIM_PROMOTION',c['profile_key'])
        card=ModelProfile(profile_id=c['profile_key'],family=c['family'],source_model_id=c['source_model_id'],
            model_source_sha256=c['implementation_sha256'],base_measure_id=c['base_measure_id'],
            prior_law_id=c['prior_law_id'],transition_law_id=c['transition_law_id'],
            observation_law_ids=tuple(c['observation_law_ids']),clock_law_id=c['clock_law_id'],
            reporting_law_id=c['reporting_law_id'],acquisition_law_id=c['acquisition_law_id'],
            support_description=c['support_description'],units=tuple(tuple(x) for x in c['units']),
            admission_status=c['admission_status'],target_quantities=tuple(c['target_quantities']))
        try:card.require('REAL_WORLD')
        except Refusal as r:
            if r.code!='PROFILE_NOT_QUALIFIED':raise
        else:raise Refusal('UNSUPPORTED_CLAIM_PROMOTION',c['profile_key'])
        digests[c['profile_key']]=card.identity
    for k,v in data.get('capability_claims',{}).items():
        if ('real' in k or 'operational' in k or 'physical_clock' in k) and v not in ('NOT_ADMITTED','ABSTAIN'):
            raise Refusal('UNSUPPORTED_CLAIM_PROMOTION',k)
    return {'status':'PASS_SCOPED_P1_REFERENCE_REGISTRY_INTEGRITY_ONLY','model_cards':len(profiles),'model_digests':digests,
            'full_release_status':'DENY_FULL_RELEASE','real_world_admission':False}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--registry',type=Path,required=True);parser.add_argument('--source',type=Path,required=True)
    a=parser.parse_args()
    try:print(json.dumps(check(a.registry,a.source),indent=2))
    except Exception as exc:print(json.dumps({'status':'REFUSED','error':str(exc)}));sys.exit(2)
