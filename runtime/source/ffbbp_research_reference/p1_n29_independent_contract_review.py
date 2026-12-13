"""Read-only N29 P1 contract audit, separate from the signed source-writer code.

Reconstructs EVERY source generation using the existing independent N30 journal
replayer, verifies signed binding, checks raw-to-factor uniqueness and physical
clock semantics.  Uses the P1 public projection encoder for byte parity; that
portion is not an independent derivation of the N29 likelihood.

Private local synthetic check only: NOT authenticated remote clocks or custody.
"""
from __future__ import annotations
from hashlib import sha256
import json
import sqlite3
import tempfile
from pathlib import Path
from ffbbp import n29_variable_hgco as n29
from ffbbp import n31_governed_worker as n31
from ffbbp.n34_atomic_commit import N34GovernedJournal
from ffbbp.p1_n29_contract_bridge import ACTIVATION,SCHEMA,REGISTRY_SHA,project_case,_model_profile
from ffbbp_research_reference.n34_independent_commit_review import historical_snapshot,audit as n34_audit
from ffbbp_research_reference.n30_independent_offline import replay as n30_replay

class ReviewFailure(AssertionError):pass

def _assert(ok,msg):
    if not ok:raise ReviewFailure(msg)

def _canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)

def _sha(s):return sha256(s.encode()).hexdigest()


def _independent_semantic_checks(case,proj):
    """Second-pass invariants; no trust in producer factor counters."""
    _assert(case['physical_times']==[100.0,101.0],'unsupported physical-time representation')
    epochs=proj['epochs']
    _assert(len(epochs)==2,'two physical epochs required')
    actual_roots=set();expected_groups={};expected_slots=set()
    for e in (0,1):
        row=epochs[e]
        _assert(row['epoch']['epoch_id']==e and row['epoch']['physical_time_key']==f'N29_EXACT_T{100+e}',
                'physical epoch clock or count changed')
        opportunities=row['opportunities']
        expected_num=4 if e==0 else 6
        _assert(len(opportunities)==expected_num,'missing or invented sensor opportunity')
        for op in opportunities:
            fam=op['channel_id'];sen=op['sensor_id'];slot=f'{fam}:{e}:{sen}'
            _assert(slot==op['opportunity_id'] and slot not in expected_slots,'duplicate/renamed opportunity')
            expected_slots.add(slot)
            native=next((o for o in (case['O'] if fam=='O' else case[fam][e]) if o['sensor']==sen),None)
            _assert(native is not None,'native slot missing')
            root=native['raw_origin_id'];st=native['status'];encoded=op['status']
            _assert(root==op['raw_event_id'],'raw event dependency lost')
            if st=='UNAVAILABLE':_assert(encoded=='UNAVAILABLE','unavailable became evidence')
            elif st=='SCHEDULED_MISSING':
                _assert(encoded=='SCHEDULED_MISSING' and root is not None,'missing reporting factor erased')
            elif fam=='O':_assert(encoded=='ACTIVE_MARKED' and len(op['mark_ids'])==1,'O reading misclassified')
            elif native['event']=='EMPTY':_assert(encoded=='ACTIVE_EMPTY','observed empty misclassified')
            elif native['event']=='SINGLE':_assert(encoded=='ACTIVE_MARKED','single mark misclassified')
            else:_assert(native['event']=='OVERFLOW_2PLUS' and encoded=='ACTIVE_CENSORED' and op['censored_lower_bound']==2,
                         'censored two-plus misclassified')
            if fam=='C':
                num,den=native['exposure'].as_integer_ratio()
                _assert(op['exposure']==f'{num}/{den}','count exposure changed')
            else:_assert(op['exposure'] is None,'extra count exposure')
            if root is not None:
                _assert(root not in actual_roots,'double consumed native source')
                actual_roots.add(root)
                expected_groups.setdefault((fam,e),set()).add(root)
    # Hash the actual native payloads separately: missingness status alone does not
    # cover H mark, C exposure, or O Gaussian reading content.
    expected_hashes={}
    for fam in ('H','C','O'):
        for epoch,row in enumerate(case[fam] if fam!='O' else [case['O']]):
            native_epoch=1 if fam=='O' else epoch
            for native in row:
                slot=f'{fam}:{native_epoch}:{native["sensor"]}'
                expected_hashes[slot]=_sha(_canonical(native))
    _assert(proj['native_op_sha256']==expected_hashes,'native observation payload digests changed')
    used=set();actual_factors=set()
    for f in proj['factors']:
        _assert(type(f['factor_id'])==str and f['factor_id'].startswith('N29:'),'invented factor family')
        _,fam,epochstr=f['factor_id'].split(':');e=int(epochstr)
        _assert((fam,e) not in actual_factors,'duplicate model factor')
        actual_factors.add((fam,e))
        roots=set(f['raw_event_ids'])
        _assert(roots==expected_groups.get((fam,e),set()) and bool(roots),'missing/extra raw factor')
        _assert(not roots.intersection(used),'same evidence was consumed twice')
        used.update(roots)
        _assert(f['joint_dependency_id']==f'N29_ONE_JOINT_EPOCH_{e}' and
                f['shared_nuisance_id']==f'N29_SHARED_FIELD_NUISANCE_EPOCH_{e}',
                'unmodeled same-epoch shared nuisance')
        _assert(f['derived_from']==[],'derived observation multiplied')
    _assert(used==actual_roots and actual_factors==set(expected_groups),'source-to-factor bijection failed')
    _assert(proj['real_world_qualified'] is False and proj['claim']=='SOFT_ONLY', 'claim escalation')
    _assert(proj['source_descriptor']['source_class']=='SYNTHETIC' and
            proj['source_descriptor']['rights_status']=='UNASSESSED','false real source authority')
    for p in proj['derived_proposals_not_evidence']:
        _assert(p['not_evidence'] is True and p['raw_origin_id'] in used,'derived proposal became evidence')
    return len(actual_roots),len(actual_factors)


def audit(db_path,root,external_anchor,external_p1_activation,*,verify_n34=True):
    if not __debug__:raise ReviewFailure('optimized Python assertions forbidden')
    path=Path(db_path).resolve()
    with sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        activation=db.execute('SELECT body_json,signature FROM p1_n29_activation WHERE id=1').fetchone()
        _assert(activation is not None,'missing P1 activation')
        body_str,sig=activation;body=json.loads(body_str)
        _assert(_canonical(body)==body_str,'noncanonical activation')
        n31.verify_signature(root['coordinator_pub'],body,sig)
        _assert(external_p1_activation=={'body':body,'signature':sig},'external activation mismatch')
        _assert(body['schema']==ACTIVATION and body['claim']=='SOFT_ONLY' and
                body['external_independent_custody'] is False,'P1 trust/claim mismatch')
        _assert(body['registry_sha256']==REGISTRY_SHA and
                body['profile_identity']==_model_profile().identity,'profile identity changed')
        _assert(body['root_sha256']==n31.digest(root) and
                body['model_sha256']==n29.model_digest(),'model or trust-root substitution')
        needed={'p1_n29_require_source_contract','p1_n29_no_update_contract','p1_n29_no_delete_contract'}
        triggers={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
        _assert(needed<=triggers,'missing commit guards')
        records=db.execute('SELECT generation,source_head,case_sha,projection_json,projection_sha,signing_body_json,signature FROM p1_n29_contracts ORDER BY generation').fetchall()
        events=db.execute('SELECT gen,event_id,event_sha,after_case_sha FROM journal_events ORDER BY gen').fetchall()
        _assert(len(records)==len(events),'source generations not fully bound')
        final_row=db.execute('SELECT gen,head FROM journal_meta WHERE id=1').fetchone()
        _assert(final_row and final_row[0]==len(events),'generation gap or rollback')
    # This is a separate full N34/N31 independent journal check; expensive only
    # when posteriors are actually committed.
    if verify_n34:
        from ffbbp_research_reference.n34_independent_commit_review import audit as full_audit
        with sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True) as db:
            act=db.execute('SELECT payload_json,signature FROM n34_activation WHERE id=1').fetchone()
        _assert(act is not None,'missing N34 activation')
        ab=json.loads(act[0]); full_audit(path,root,external_anchor,
            {'body':ab,'signature':act[1],'payload_sha256':n31.digest(ab)})
    checked=[]
    for rec,ev in zip(records,events):
        gen,head,case_sha,pjson,p_sha,bjson,signature=rec
        _assert((gen,head,case_sha)==(ev[0],ev[2],ev[3]),'source event or case binding mismatch')
        _assert(_canonical(json.loads(pjson))==pjson and _sha(pjson)==p_sha,
                'canonical source-factor projection digest mismatch')
        signed=json.loads(bjson)
        _assert(_canonical(signed)==bjson,'noncanonical signed P1 envelope')
        n31.verify_signature(root['coordinator_pub'],signed,signature)
        _assert(signed['schema']==SCHEMA and signed['claim']=='SOFT_ONLY' and
                signed['generation']==gen and signed['event_sha256']==head and
                signed['case_sha256']==case_sha and signed['projection_sha256']==p_sha and
                signed['model_sha256']==n29.model_digest() and
                signed['root_sha256']==n31.digest(root) and
                signed['profile_identity']==_model_profile().identity and
                signed['source_event_id']==ev[1] and
                signed['external_independent_custody'] is False,
                'signed source-factor envelope mismatch')
        with tempfile.TemporaryDirectory(prefix='p1_n29_independent_replay_') as td:
            staged=Path(td)/'historical.sqlite'
            known_head=historical_snapshot(path,gen,staged)
            _assert(known_head==head,'historical head shifted')
            case,token=n30_replay(staged,expected_head=head)
            _assert(case['case_sha256']==case_sha,'historical case not recoverable')
            expect=project_case(case,{**token,'model_sha256':n29.model_digest()})
            proj=json.loads(pjson)
            _assert(_canonical(expect)==pjson,'contract does not match independently replayed source')
            roots,factors=_independent_semantic_checks(case,proj)
            # Ensure the P1 digest does not certify a second likelihood or model.
            checked.append({'generation':gen,'source_head':head,'raw_evidence_roots':roots,
                            'factor_groups':factors,'physical_epochs':2,
                            'source_to_factor_review':'PASS','replay':'PASS'})
    return {'schema':'FFBBP_P1_N29_INDEPENDENT_CONTRACT_REPLAY_V1',
            'result':'PASS_SCOPED_ONLY','classification':'PRIVATE','claim':'SOFT_ONLY',
            'profile_id':'N29_TWO_EPOCH','source_generations_checked':len(checked),
            'total_source_factor_records':sum(x['factor_groups'] for x in checked),
            'generations':checked,
            'normalized_new_likelihoods':0,
            'externally_administered_trust':False,'real_source_admitted':False,
            'continuous_clock_qualified':False,'unrestricted_B017_qualified':False}
