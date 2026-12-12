"""Read-only D24BC event audit; independent interpretation of stored journal events.

Verifies Ed25519 bytes against externally passed synthetic trust pins,
replays active factors, and invokes a second mathematical reviewer. Does NOT
protect against an attacker with control over both DB and public trust roots.
"""
from __future__ import annotations
import hashlib,json,sqlite3,urllib.parse
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from ffbbp import d24bc_source_authority as auth,d24bc_signed_journal as journal
from ffbbp import d24bc_continuous_clock as clock,d24ba_native_joint as base
from tools.verify_d24bc_independent import review

class Refusal(ValueError):pass

def _sha(s):return hashlib.sha256(s.encode()).hexdigest()
def verify(path,kind,trust):
    file=Path(path)
    if not file.exists() or file.is_symlink():raise Refusal('read-only input missing or symlink')
    uri='file:'+urllib.parse.quote(str(file.resolve()))+'?mode=ro&immutable=1'
    with sqlite3.connect(uri,uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        meta=dict(db.execute('SELECT key,value FROM meta'))
        expect={'schema':journal.SCHEMA,'kind':kind,'model_sha':clock.MODEL_SHA[kind],
              'trusted_pubkeys_digest':auth.digest(trust),'lag':meta.get('lag'),'claim':journal.CLAIM,
              'inherited_W3_W4_model_sha':base.MODEL_DIGEST}
        if meta!=expect:raise Refusal('read-only metadata mismatch')
        events=db.execute('SELECT generation,body,body_sha,prev_sha,tip_sha FROM events ORDER BY generation').fetchall()
        cps=db.execute('SELECT generation,snapshot,snapshot_sha FROM checkpoints ORDER BY generation').fetchall()
    if len(cps)!=len(events)+1:raise Refusal('checkpoint completeness failure')
    for gen,s,hs in cps:
        if _sha(s)!=hs:raise Refusal('stored snapshot sha mismatch')
    tip='GENESIS';active={};checked=0
    if cps[0][0]!=0 or json.loads(cps[0][1]).get('status')!='PARTIAL_SOFT_ONLY':
        raise Refusal('genesis was not empty')
    for step,(gen,body,hs,prev,end) in enumerate(events,1):
        if gen!=step or _sha(body)!=hs or prev!=tip or end!=journal.tip_hash(gen,tip,body):
            raise Refusal('read-only journal chain broken')
        try:record=json.loads(body)
        except json.JSONDecodeError as exc:raise Refusal('invalid stored JSON') from exc
        evt=journal.Revision.parse(record,trust)
        if evt.kind!=kind or evt.family not in journal.FAMILIES:raise Refusal('wrong model/family')
        old=active.get(evt.family)
        if evt.revision!=(old.revision+1 if old else 1) or evt.supersedes!=(old.revision if old else None):
            raise Refusal('revision sequence invalid')
        if evt.family=='CC':
            att=evt.case['attestation'];unsigned=evt.case['unsigned_source']
            pub=Ed25519PublicKey.from_public_bytes(bytes.fromhex(trust[att['key_id']]))
            try:pub.verify(bytes.fromhex(att['signature_hex']),auth.stable(unsigned).encode())
            except Exception as exc:raise Refusal('cryptographic signature not accepted') from exc
        active[evt.family]=evt
        if cps[step][0]!=step:raise Refusal('checkpoint generation mismatch')
        saved=json.loads(cps[step][1]);expected_revisions={f:r.revision for f,r in sorted(active.items())}
        if saved.get('source_revisions')!=expected_revisions or saved.get('claim')!=journal.CLAIM:
            raise Refusal('checkpoint revision/claim mismatch')
        if len(active)==4:
            src={k:active[k].case for k in base.FAMILIES}
            result=saved.get('result')
            if saved.get('status')!='JOINT_SYNTHETIC_SOFT_ONLY':raise Refusal('missing full posterior')
            review(src,active['CC'].case,kind,result,trust)
            checked+=1
        elif saved.get('status')!='PARTIAL_SOFT_ONLY':raise Refusal('partial checkpoint falsely qualified')
        tip=end
    return {'status':'PASS_SCOPED_INDEPENDENT_READ_ONLY_SIGNED_SOURCE_REPLAY',
            'generations':len(events),'full_joint_reviews':checked,'tip_hash':tip,
            'source_roles_are_synthetic_only':True,
            'historical_native_reference_not_reproved':True}
