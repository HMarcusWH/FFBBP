"""FFBBP R93: offline, source-bound two-signer custody-witness *verification* only.

No signing keys, issuer, trusted clock, external storage, network access, source
promotion, or real-world data are supplied. External pin and two genuinely
independent public keys MUST be supplied by an independent administrator to
claim actual custody; local demonstration proves only verifier behavior.
"""
from __future__ import annotations
import base64, hashlib, json, re, sqlite3, stat
from pathlib import Path
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

SCHEMA = 'FFBBP_R93_CUSTODY_WITNESS_V1'
ROSTER = 'FFBBP_R93_PUBLIC_ROSTER_V1'
ENVELOPE = 'FFBBP_R93_SIGNED_WITNESS_V1'
PROFILE = 'R90_THREE_EPOCH_MARKED_OPPORTUNITY_SYNTHETIC_V1'
MODEL_CONTRACT = '7d8ea20dc7364658f65f332fb008d5e7fa2711bf3a9370ed382a6d3fbdaab26a'
PARENT_MAP_SHA = '34fc7cf99594ccca5a45d32f8ad51690d813d4db47f15f1292249bcaa2eb14b3'
POLICY_SHA = '724397a7c138d814c45f2556f1d69458d8137b6b358f63ece9ceb6e82c5e7553'
GENESIS = '0'*64
HEX = re.compile(r'[0-9a-f]{64}\Z')
KEY_ID = re.compile(r'[A-Za-z0-9_.-]{3,50}\Z')
RELEASE = 'PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE'
FIELDS = {'schema','chain_id','checkpoint_index','journal_head','journal_length',
          'previous_envelope_sha256','source_tree_sha256','profile_id',
          'model_contract_sha256','fixture_sha256','source_protocol_sha256',
          'synthetic_only','full_release_authorized'}
SIGNATURE_FIELDS = {'key_id','signature_b64'}

class Refusal(ValueError): pass

def require(condition, reason):
    if not condition:raise Refusal('R93_'+reason)

def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',',':'), ensure_ascii=False, allow_nan=False)+'\n').encode()

def sha(raw):return hashlib.sha256(raw).hexdigest()
def hash_object(o):return sha(canonical(o))

def strict_pairs(pairs):
    result={}
    for k,v in pairs:
        require(k not in result,'DUPLICATE_KEY')
        result[k]=v
    return result

def strict_file(p, cap=65536):
    p=Path(p)
    require(p.is_absolute() and p.is_file() and not p.is_symlink(), 'ABSOLUTE_REGULAR_FILE_REQUIRED')
    require(p.stat().st_size<=cap,'FILE_SIZE_LIMIT')
    raw=p.read_bytes()
    try:
        return json.loads(raw.decode('utf-8'),object_pairs_hook=strict_pairs,
                          parse_constant=lambda s: (_ for _ in ()).throw(Refusal('R93_NONFINITE_JSON')))
    except (UnicodeError, json.JSONDecodeError) as exc:raise Refusal('R93_INVALID_JSON') from exc

def policy(policy_path):
    p=Path(policy_path)
    require(p.is_absolute() and not p.is_symlink() and p.is_file() and sha(p.read_bytes())==POLICY_SHA,
            'FROZEN_POLICY_MISMATCH')
    o=strict_file(p)
    require(o['schema']=='FFBBP_R93_EXTERNAL_CUSTODY_WITNESS_POLICY_V1' and
            o['parent_r92_source_map_sha256']==PARENT_MAP_SHA and
            o['signer_threshold']==2 and o['full_release_authorized'] is False,
            'POLICY_CONTRACT_CHANGED')
    return o

def roster(data, out_of_band_sha):
    require(type(out_of_band_sha) is str and HEX.fullmatch(out_of_band_sha) is not None,
            'OUT_OF_BAND_ROSTER_HASH_REQUIRED')
    require(hash_object(data)==out_of_band_sha,'ROSTER_HASH_NOT_EXTERNALLY_PINNED')
    require(type(data) is dict and set(data)=={'schema','chain_id','keys','synthetic_only'} and
            data['schema']==ROSTER and data['synthetic_only'] is True,'ROSTER_SCHEMA')
    require(type(data['chain_id']) is str and 4<=len(data['chain_id'])<=80 and
            re.fullmatch('[A-Za-z0-9_-]+',data['chain_id']) is not None,'CHAIN_ID')
    keys=data['keys'];require(type(keys) is list and len(keys)==2,'TWO_KEYS_REQUIRED')
    table={};domains=set();public_bytes=set()
    for row in keys:
        require(type(row) is dict and set(row)=={'key_id','domain','public_key_hex'},'ROSTER_KEY_SCHEMA')
        key_id=row['key_id'];domain=row['domain'];key_hex=row['public_key_hex']
        require(type(key_id) is str and KEY_ID.fullmatch(key_id) is not None and key_id not in table,
                'DISTINCT_KEY_ID')
        require(type(domain) is str and KEY_ID.fullmatch(domain) is not None and domain not in domains,
                'DISTINCT_DECLARED_DOMAIN')
        require(type(key_hex) is str and re.fullmatch('[0-9a-f]{64}',key_hex) is not None and key_hex not in public_bytes,
                'DISTINCT_ED25519_KEY')
        table[key_id]=Ed25519PublicKey.from_public_bytes(bytes.fromhex(key_hex))
        domains.add(domain);public_bytes.add(key_hex)
    return table

def signed(envelope, table, pol, chain_id):
    require(type(envelope) is dict and set(envelope)=={'schema','payload','signatures'} and envelope['schema']==ENVELOPE,
            'ENVELOPE_SCHEMA')
    payload=envelope['payload'];require(type(payload) is dict and set(payload)==FIELDS and payload['schema']==SCHEMA,
                'PAYLOAD_SCHEMA')
    require(payload['chain_id']==chain_id and payload['source_tree_sha256']==PARENT_MAP_SHA and
            payload['profile_id']==PROFILE and payload['model_contract_sha256']==MODEL_CONTRACT and
            payload['fixture_sha256']==pol['fixture_sha256'] and
            payload['source_protocol_sha256']==pol['source_protocol_sha256'] and
            payload['synthetic_only'] is True and payload['full_release_authorized'] is False,
            'SOURCE_SCOPE_PIN')
    for name in ('journal_head','previous_envelope_sha256'):
        require(type(payload[name]) is str and HEX.fullmatch(payload[name]) is not None,'HASH_SHAPE')
    for name in ('checkpoint_index','journal_length'):
        require(type(payload[name]) is int and payload[name]>=0,'INDEX_SHAPE')
    signatures=envelope['signatures']
    require(type(signatures) is list and len(signatures)==2,'SIGNER_QUORUM')
    used=set()
    for sig in signatures:
        require(type(sig) is dict and set(sig)==SIGNATURE_FIELDS,'SIGNATURE_SCHEMA')
        key_id=sig['key_id'];data=sig['signature_b64']
        require(type(key_id) is str and key_id in table and key_id not in used,'UNKNOWN_OR_REPEATED_SIGNER')
        require(type(data) is str and 86<=len(data)<=88,'SIGNATURE_ENCODING')
        try:signature=base64.b64decode(data,validate=True)
        except (ValueError,base64.binascii.Error) as exc:raise Refusal('R93_SIGNATURE_ENCODING') from exc
        require(len(signature)==64,'ED25519_SIGNATURE_LENGTH')
        try:table[key_id].verify(signature,canonical(payload))
        except InvalidSignature as exc:raise Refusal('R93_SIGNATURE_INVALID') from exc
        used.add(key_id)
    require(used==set(table),'FULL_SIGNER_QUORUM')
    return payload

def snapshot_db(path, expected_fixture_sha, expected_protocol_sha, protocol_path):
    p=Path(path)
    require(p.is_absolute() and p.is_file() and not p.is_symlink() and
            stat.S_IMODE(p.stat().st_mode)&0o077==0,'PRIVATE_JOURNAL_REQUIRED')
    require(p.parent.is_dir() and stat.S_IMODE(p.parent.stat().st_mode)&0o077==0,'PRIVATE_PARENT_REQUIRED')
    protocol_file=Path(protocol_path)
    require(protocol_file.is_absolute() and protocol_file.is_file() and not protocol_file.is_symlink() and
            sha(protocol_file.read_bytes())==expected_protocol_sha,'FROZEN_SOURCE_PROTOCOL_REQUIRED')
    proto=strict_file(protocol_file)
    require(proto.get('schema')=='FFBBP_R88_SYNTHETIC_FACTOR_PROTOCOL_V1' and
            proto.get('synthetic_only') is True and proto.get('source_id')=='R88_ABSTRACT_SYNTHETIC_SOURCE',
            'SOURCE_PROTOCOL_SCOPE')
    # Read-only single consistent SQLite snapshot. This is not external administration.
    try:
        with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=4) as db:
            db.execute('BEGIN')
            ids=db.execute('SELECT schema,profile,contract_sha,fixture_sha,source_sha,mode,head,count FROM identity').fetchall()
            rows=db.execute('SELECT seq,epoch,rev,event_json,prev_head,head FROM revisions ORDER BY seq').fetchall()
            triggers={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
            db.execute('ROLLBACK')
    except sqlite3.Error as exc:raise Refusal('R93_JOURNAL_READ_REFUSED') from exc
    require(len(ids)==1,'JOURNAL_IDENTITY_COUNT')
    ident=ids[0]
    require(ident[0]=='FFBBP_R90_NATIVE_THREE_EPOCH_OWNER_V1' and ident[1]==PROFILE and
            ident[2]==MODEL_CONTRACT and ident[3]==expected_fixture_sha and
            ident[4]==expected_protocol_sha and ident[5] in ('all_scores','high_only'),
            'JOURNAL_PROFILE_CHANGED')
    require({'r90_no_update','r90_no_delete'}.issubset(triggers),'JOURNAL_TRIGGERS_MISSING')
    prior=GENESIS;prefix={0:GENESIS};revs={}
    for seq,epoch,rev,raw,previous,head in rows:
        require(type(seq) is int and seq==len(prefix),'JOURNAL_SEQUENCE')
        require(type(epoch) is int and 0<=epoch<3 and type(rev) is int and rev>0,'JOURNAL_REVISION_SHAPE')
        require(previous==prior,'JOURNAL_LINK')
        try:event=json.loads(raw,object_pairs_hook=strict_pairs)
        except (json.JSONDecodeError,TypeError) as exc:raise Refusal('R93_BAD_JOURNAL_EVENT') from exc
        require(type(event) is dict and canonical(event).decode()==raw,'JOURNAL_EVENT_NOT_CANONICAL')
        require(set(event)=={'schema','study','synthetic_only','source_id','source_provenance_sha256',
                'model_fixture_sha256','epoch','event_time_tick','clock_semantics','event_id','revision',
                'score_mode','kind','high','low','partition','factor_digest'},'EVENT_FIELDS')
        require(event.get('schema')=='FFBBP_R88_OBSERVATION_OPPORTUNITY_V1' and event.get('study')=='R88' and
                event.get('epoch')==epoch and event.get('revision')==rev and
                event.get('partition')=='SYNTHETIC_ONLY' and event.get('synthetic_only') is True and
                event.get('score_mode')==ident[5] and
                event.get('model_fixture_sha256')==expected_fixture_sha and
                event.get('source_id')==proto['source_id'] and
                event.get('source_provenance_sha256')==proto['source_provenance_sha256'] and
                event.get('event_id')==proto['event_ids'][epoch] and
                event.get('event_time_tick')==proto['event_time_ticks'][epoch] and
                event.get('clock_semantics')=='EXACT_DISCRETE_ONLY' and
                event.get('factor_digest')==hash_object({k:v for k,v in event.items() if k!='factor_digest'}),
                'JOURNAL_EVENT_INCONSISTENT')
        high,low=event['high'],event['low'];kind=event['kind']
        if kind in ('UNAVAILABLE','RETRACT'):
            require(high is None and low is None,'ABSENT_FACTOR_MARKS')
        elif kind=='AVAILABLE_EMPTY':
            require(ident[5]=='all_scores' and type(high) is int and high==0 and
                    type(low) is int and low==0,'AVAILABLE_EMPTY_SEMANTICS')
        elif kind=='FULL_MARKS':
            require(ident[5]=='all_scores' and type(high) is int and type(low) is int and
                    high>=0 and low>=0 and 1<=high+low<=3,'FULL_MARKS_SEMANTICS')
        elif kind=='CENSORED_HIGH_ONLY':
            require(ident[5]=='high_only' and type(high) is int and 0<=high<=3 and low is None,
                    'CENSORED_MARKS_SEMANTICS')
        else:raise Refusal('R93_UNKNOWN_OBSERVATION_STATUS')
        require(rev==revs.get(epoch,0)+1,'JOURNAL_REVISION_ORDER')
        require(revs.get(epoch,0)>0 or event.get('kind')!='RETRACT','INITIAL_RETRACT')
        calc=hash_object({'seq':seq,'epoch':epoch,'revision':rev,'previous_head':prior,
                          'event_sha256':event['factor_digest'],'model_id':PROFILE})
        require(calc==head,'JOURNAL_HASH_CHAIN')
        prior=head;revs[epoch]=rev;prefix[seq]=head
    require(ident[6]==prior and ident[7]==len(rows),'JOURNAL_HEAD_MISMATCH')
    return {'head':prior,'length':len(rows),'prefix':prefix,'mode':ident[5]}

def verify_chain(*,policy_path,roster_path,roster_sha256,previous_path,
                 expected_previous_sha256,current_path,journal_path,source_protocol_path):
    pol=policy(policy_path)
    trust=strict_file(roster_path);table=roster(trust,roster_sha256)
    prior=strict_file(previous_path);current=strict_file(current_path)
    require(type(expected_previous_sha256) is str and HEX.fullmatch(expected_previous_sha256) is not None,
            'EXTERNAL_PREVIOUS_PIN_REQUIRED')
    require(hash_object(prior)==expected_previous_sha256,'PREVIOUS_CHECKPOINT_NOT_EXTERNALLY_PINNED')
    before=signed(prior,table,pol,trust['chain_id'])
    after=signed(current,table,pol,trust['chain_id'])
    require(after['previous_envelope_sha256']==hash_object(prior),'BROKEN_ATTESTATION_CHAIN')
    require(after['checkpoint_index']==before['checkpoint_index']+1,'WITNESS_SEQUENCE')
    require(after['journal_length']>before['journal_length'],'NONADVANCING_JOURNAL')
    if before['checkpoint_index']==0:
        require(before['journal_length']==0 and before['journal_head']==GENESIS and
                before['previous_envelope_sha256']==GENESIS,'GENESIS_CONTRACT')
    state=snapshot_db(journal_path,pol['fixture_sha256'],pol['source_protocol_sha256'],source_protocol_path)
    require(after['journal_length']==state['length'] and after['journal_head']==state['head'],
            'CURRENT_JOURNAL_ROLLBACK_OR_FORK')
    require(before['journal_length'] in state['prefix'] and
            before['journal_head']==state['prefix'][before['journal_length']],
            'PREVIOUS_HEAD_NOT_ANCESTOR')
    return {'schema':'FFBBP_R93_SOURCE_BOUND_OFFLINE_CUSTODY_GATE_V1',
            'status':'PASS_OFFLINE_SIGNED_SYNTHETIC_CHECKPOINT_ONLY',
            'verified_signatures':2,'distinct_declared_signer_domains':2,
            'roster_sha256':roster_sha256,'previous_sha256':expected_previous_sha256,
            'current_sha256':hash_object(current),'current_head':state['head'],
            'current_journal_length':state['length'],
            'signed_external_admin_proven':False,'off_host_custody_proven':False,
            'clock_authenticity_proven':False,'production_qualified':False,
            'synthetic_only':True,'full_release_authorized':False,'programme':RELEASE}

def detect_equivocation(left,right,*,roster_path,roster_sha256,policy_path):
    pol=policy(policy_path);trust=strict_file(roster_path)
    table=roster(trust,roster_sha256)
    a=signed(strict_file(left),table,pol,trust['chain_id'])
    b=signed(strict_file(right),table,pol,trust['chain_id'])
    require(a['checkpoint_index']==b['checkpoint_index'],'NOT_COMPARABLE_SEQUENCE')
    require(a['previous_envelope_sha256']==b['previous_envelope_sha256'],'NOT_COMPARABLE_BRANCH_PARENT')
    if a==b:return {'status':'SAME_ATTESTATION','equivocation_observed':False,'full_release_authorized':False}
    return {'status':'REFUSE_SIGNED_EQUIVOCATION_OBSERVED','equivocation_observed':True,
            'full_release_authorized':False,'production_qualified':False}
