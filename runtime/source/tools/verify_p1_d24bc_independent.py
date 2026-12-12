"""Read-only P1/D24BC independent retrospective full-W3-path audit.

The added 10,000 coordinate values are reconstructed using separate direct
mpmath quadrature, a reversed W3-path iteration and independently assembled
W4 likelihood factors, not D24BC's closed-form erfc/Gaussian-product code.
W3/W4 inherited conditional likelihood is pinned, not re-proved. Source signing
key is an explicitly PUBLIC synthetic fixture, not a real identity trust root.
"""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import json,math,sqlite3,urllib.parse
from ffbbp import d24ba_native_joint as base, d24bc_signed_journal as journal
from ffbbp import d24bc_continuous_clock as clock,d24bc_source_authority as auth
from ffbbp.p1_d24bc_continuous_owner import (SCHEMA,PROFILE_ID,KIND,model_profile,project,canonical)
from ffbbp_research_reference import w4_count_family as count
from tools.verify_d24bc_independent import clock_table_direct,review as independent_report_review

class Refusal(ValueError):pass

def digest_text(s):return sha256(s.encode()).hexdigest()

def independent_full(native,envelope,kind):
    if kind!=KIND:raise Refusal('WRONG_INDEPENDENT_CLOCK_LAW')
    src=envelope['unsigned_source']
    ops={x['sensor']:x for x in src['opportunities']}
    weight=clock_table_direct(src,kind)   # high-precision *direct integration* rather than erfc
    reference=base.calculate(native,return_joint=True) # source-pinned W3/W4 baseline only
    raw={};clock_marg={key:0.0 for key in weight}
    for (s0,s1),mass in reversed(tuple(reference.joint.items())):
        aa=(count.factor(int(s0[1]==1),s0[5],ops['A']),
            count.factor(int(s1[1]==1),s1[5],ops['A']))
        bb=(count.factor(int(s0[1]==1),s0[5],ops['B']),
            count.factor(int(s1[1]==1),s1[5],ops['B']))
        parts={str(k):weight[str(k)]*bb[k]*aa[k] for k in (1,0)}
        raw[(s0,s1)]=mass*math.fsum(parts.values())
        for k,value in parts.items():clock_marg[k]+=mass*value
    Z=math.fsum(raw.values())
    if not math.isfinite(Z) or Z<=0:raise Refusal('INDEPENDENT_NORMALIZER_FAILURE')
    result={k:v/Z for k,v in raw.items()}
    if len(result)!=10000 or not math.isclose(math.fsum(result.values()),1,abs_tol=1e-11):
        raise Refusal('INCOMPLETE_INDEPENDENT_COORDINATES')
    return result,reference.report['evidence_density']*Z,{k:v/Z for k,v in clock_marg.items()}

def verify(path,kind,trust):
    if kind!=KIND:raise Refusal('UNREGISTERED_CONTINUOUS_CLOCK')
    model=model_profile()
    path=Path(path)
    if not path.exists() or path.is_symlink():raise Refusal('MISSING_OR_LINKED_DATABASE')
    uri='file:'+urllib.parse.quote(str(path.resolve()))+'?mode=ro&immutable=1'
    try:
        with sqlite3.connect(uri,uri=True) as db:
            db.execute('PRAGMA query_only=ON')
            meta=dict(db.execute('SELECT key,value FROM meta'))
            events=db.execute('SELECT generation,body,body_sha,prev_sha,tip_sha FROM events ORDER BY generation').fetchall()
            checkpoints=db.execute('SELECT generation,snapshot,snapshot_sha FROM checkpoints ORDER BY generation').fetchall()
            bindings=db.execute('''SELECT generation,event_body_sha,projection_json,projection_sha,
                    full_joint_json,full_joint_sha,profile_digest
                    FROM p1_d24bc_binding ORDER BY generation''').fetchall()
    except (sqlite3.Error,ValueError) as exc:raise Refusal('CANNOT_READ_COMPLETE_SCHEMA') from exc
    expected={'schema':journal.SCHEMA,'kind':kind,'model_sha':clock.MODEL_SHA[kind],
         'trusted_pubkeys_digest':auth.digest(trust),'lag':meta.get('lag'),
         'claim':journal.CLAIM,'inherited_W3_W4_model_sha':base.MODEL_DIGEST}
    if meta!=expected:raise Refusal('WRONG_OR_CHANGED_SOURCE_AUTHORITY')
    if len(checkpoints)!=len(events)+1 or len(bindings)!=len(events):
        raise Refusal('INCOMPLETE_EVENT_CHECKPOINT_BINDING')
    g0=journal.canonical(journal.snapshot({},kind,trust))
    if checkpoints[0]!=(0,g0,digest_text(g0)):
        raise Refusal('INVALID_GENESIS')
    active={};tip='GENESIS';complete=0;count_coords=0;maxdiff=0.0
    for index,((gen,body,bsha,prev,chain),stored,checkpoint) in enumerate(zip(events,bindings,checkpoints[1:]),1):
        if gen!=index or bsha!=digest_text(body) or prev!=tip or chain!=journal.tip_hash(gen,prev,body):
            raise Refusal('EVENT_HASH_CHAIN_CORRUPTED')
        try:r=journal.Revision.parse(json.loads(body),trust)
        except (ValueError,KeyError,TypeError,json.JSONDecodeError) as exc:
            raise Refusal('UNTRUSTED_SOURCE_REVISION') from exc
        previous=active.get(r.family)
        if (r.revision!=(previous.revision+1 if previous else 1) or
           r.supersedes!=(previous.revision if previous else None)):
            raise Refusal('SOURCE_REVISION_ROLLBACK_OR_GAP')
        if r.kind!=kind:raise Refusal('CROSS_MODEL_SOURCE')
        active[r.family]=r
        # Source cards/factor roots are reproduced from signed or native source data.
        expected_projection=canonical(project(active,gen,chain,trust))
        gp,jp=stored[2],stored[4]
        if stored[0]!=gen or stored[1]!=bsha or stored[3]!=digest_text(gp) or gp!=expected_projection:
            raise Refusal('FACTOR_OR_SOURCE_COMMITMENT_MISMATCH')
        if stored[6]!=model.identity:raise Refusal('MODEL_PROFILE_COMMITMENT_MISMATCH')
        proj=json.loads(gp)
        if (proj['factor_commitment']!=
            __import__('ffbbp.p1_f001_contracts',fromlist=['digest']).digest(proj['factor_ledger'])):
            raise Refusal('FACTOR_DIGEST_INVALID')
        if proj['physical_transition_epoch_ids']!=[0,1] or not proj['continuous_T_is_not_a_physical_transition']:
            raise Refusal('PHYSICAL_EPOCH_CONTAMINATION')
        if checkpoint[0]!=gen or digest_text(checkpoint[1])!=checkpoint[2]:
            raise Refusal('CHECKPOINT_HASH_FAILURE')
        saved=json.loads(checkpoint[1])
        if saved.get('source_revisions')!={f:v.revision for f,v in sorted(active.items())}:
            raise Refusal('CHECKPOINT_REVISION_MISMATCH')
        if set(active)==set(journal.FAMILIES):
            if jp is None or stored[5]!=digest_text(jp):raise Refusal('MISSING_FULL_POSTERIOR_CONTENT')
            full=json.loads(jp);coords=full.get('coordinates')
            if (type(coords)!=list or len(coords)!=10000 or full.get('coordinate_count')!=10000
                or full.get('profile_id')!=PROFILE_ID or not full.get('continuous_T_has_been_marginalized')
                or full.get('not_full_continuous_T_posterior') is not True):
                raise Refusal('FULL_JOINT_SCHEMA_OR_SUPPORT_WRONG')
            cases={f:active[f].case for f in base.FAMILIES}
            src=active['CC'].case
            if (full.get('clock_source_sha256')!=src['unsigned_source']['source_sha256'] or
                full.get('clock_law_card_sha256')!=clock.MODEL_SHA[kind] or
                full.get('calibration_sha256')!=auth.digest(src['unsigned_source']['calibration'])):
                raise Refusal('CLOCK_SOURCE_CALIBRATION_MISMATCH')
            independent_report_review(cases,src,kind,saved['result'],trust)
            indep,evidence,postbins=independent_full(cases,src,kind)
            if not math.isclose(float.fromhex(full['evidence_density_float64_hex']),evidence,
                                abs_tol=1e-12,rel_tol=3e-10):
                raise Refusal('EVIDENCE_MISMATCH')
            if set(postbins)!=set(full['clock_bin_posterior_float64_hex']):
                raise Refusal('CLOCK_MARGINAL_SUPPORT_MISMATCH')
            for k,v in postbins.items():
                if not math.isclose(float.fromhex(full['clock_bin_posterior_float64_hex'][k]),v,
                                    rel_tol=1e-10,abs_tol=3e-12):
                    raise Refusal('CLOCK_MARGINAL_MISMATCH')
            if len(set((tuple(row['s0']),tuple(row['s1'])) for row in coords))!=10000:
                raise Refusal('DUPLICATED_COORDINATE')
            for row,(pair,p) in zip(coords,sorted(indep.items())):
                if (tuple(row['s0']),tuple(row['s1']))!=pair:
                    raise Refusal('REORDERED_OR_MISSING_COORDINATE')
                try:got=float.fromhex(row['probability_binary64_hex'])
                except (TypeError,ValueError) as exc:raise Refusal('INVALID_COORDINATE_FLOAT') from exc
                if not math.isfinite(got) or got<0 or abs(got-p)>max(3e-14,3e-10*p):
                    raise Refusal('INDEPENDENT_POSTERIOR_COORDINATE_MISMATCH')
                maxdiff=max(maxdiff,abs(got-p))
            complete+=1;count_coords+=10000
        elif jp is not None or stored[5] is not None:
            raise Refusal('PARTIAL_SOURCE_HAS_FABRICATED_POSTERIOR')
        elif saved.get('status')!='PARTIAL_SOFT_ONLY':
            raise Refusal('PARTIAL_SOURCE_FALSLY_QUALIFIED')
        tip=chain
    return {'status':'PASS_SCOPED_INDEPENDENT_CONTINUOUS_CLOCK_FULL_POSTERIOR',
        'claim':'PRIVATE_SYNTHETIC_SOFT_ONLY','model_profile_id':PROFILE_ID,
        'generations':len(events),'complete_generations':complete,
        'full_joint_coordinates_recomputed':count_coords,
        'max_abs_coordinate_difference':maxdiff,'tip_sha256':tip,
        'no_real_clock_or_source_admission':True,
        'not_independently_administered_trust':True,
        'base_W3_W4_reference_is_pinned_not_newly_proved':True}
