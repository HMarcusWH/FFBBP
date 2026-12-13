"""Independent exact-rational exhaustive-vertex reviewer for D24AY boxes.

No import of the D24AY producer. Enumerates all 2^10 endpoint vertices.
Reviews only the algebra conditional on signed source-certificate bytes.
"""
import hashlib
import itertools
import json
import sys
from fractions import Fraction as Q
from pathlib import Path

PINS={
 'C06_B1_unavailable_unscheduled':'9f8ccc1d5d2f5a7b4ff8d3e5ef35859b1f7a77210bbc413d7c46cec356ea21d6',
 'C08_B1_shift_minus025':'b2264184c99f19b3496afcc7188a63a11f3ad2b2883fd7df2a8fa3c6cbc569d5',
}
SHA_RELEASE='764706f2ba59c46b641ac18cf711349e646b62cedae168984015f5cbfbf2f86b'
COUNTS={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
 '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,'1_births_survive_1_late':2,
 '1_births_survive_no_late':1,'2_births_extinct_no_late':0,
 '2_births_one_survive_no_late':1,'2_births_two_survive_no_late':2}

class ReviewRefusal(ValueError):pass

def check(source:Path,certificate:Path):
    certificate=Path(certificate);v=json.loads(certificate.read_bytes());case=v.get('case_id')
    EXPECTED={'schema','case_id','claim','classification','source_parent_archive_sha256',
      'source_parent_D24AX_cert_sha256','theorem','not_new_global_integration_proof',
      'evidence_lower_exact','evidence_upper_exact','finite_q2_count_posterior_exact',
      'per_count_masses','active_extremum','TV_upper_exact','TV_upper_decimal',
      'prior_D24AX_TV_upper_exact','ranked_endpoint_flip_diagnostics','scope_restrictions'}
    if set(v)!=EXPECTED or v.get('schema')!='FFBBP_D24AY_D24AX_RECTANGLE_ENDPOINT_ERROR_BUDGET_V1':
        raise ReviewRefusal('extra/missing/forged certificate claims')
    if case not in PINS or v.get('source_parent_archive_sha256')!=SHA_RELEASE or v.get('source_parent_D24AX_cert_sha256')!=PINS[case]:
        raise ReviewRefusal('source provenance mismatch')
    path=Path(source)/'evidence/d24ax_two_survivor_tensor'/(case+'.D24AX_CERT.json')
    b=path.read_bytes()
    if hashlib.sha256(b).hexdigest()!=PINS[case]:raise ReviewRefusal('parent bytes changed')
    doc=json.loads(b)
    if (doc.get('claim'),doc.get('classification'),doc.get('high_fidelity_status'))!=('SOFT_ONLY','PRIVATE','NUMERIC_INCONCLUSIVE') or doc.get('case_id')!=case:
        raise ReviewRefusal('parent not a research-only input')
    if doc.get('one_percent_accuracy_proved') is not False or doc.get('original_ten_histories_retained') is not True:
        raise ReviewRefusal('parent claim changed')
    hist=doc['history_intervals'];ids=[h['history'] for h in hist]
    if len(hist)!=10 or set(ids)!=set(COUNTS) or len(set(ids))!=10 or any(COUNTS[h['history']]!=h['terminal_count'] for h in hist):
        raise ReviewRefusal('not exact ten frozen count classes')
    lo=[Q(h['lower_exact']) for h in hist];hi=[Q(h['upper_exact']) for h in hist];n=len(hist)
    if any(l<0 or l>u for l,u in zip(lo,hi)) or sum(lo)<=0:raise ReviewRefusal('bad evidence floor')
    q=tuple(Q(s) for s in doc['finite_q2_count_posterior_exact'])
    if len(q)!=3 or sum(q)!=1:raise ReviewRefusal('not normalized q2 count law')
    maxima=Q(-1)
    # Enumerate every box vertex and compute FULL count TV, rather than the
    # producer's event-wise linear-fractional monotonicity derivation.
    for mask in range(1<<n):
        vtx=[hi[i] if (mask>>i)&1 else lo[i] for i in range(n)]
        z=sum(vtx)
        masses=[sum(vtx[i] for i,h in enumerate(hist) if h['terminal_count']==k) for k in range(3)]
        cur=sum(abs(masses[k]/z-q[k]) for k in range(3))/2
        if cur>maxima:maxima=cur
    if maxima!=Q(v['TV_upper_exact']) or maxima!=Q(v['prior_D24AX_TV_upper_exact']):
        raise ReviewRefusal('TV does not match exhaustive independent vertex maximum')
    if v.get('theorem')!='EXACT_WORST_CASE_OVER_EXISTING_TEN_INDEPENDENT_HISTORY_MASS_RECTANGLES_ONLY' or v.get('not_new_global_integration_proof') is not True:
        raise ReviewRefusal('scope promote or unsupported theorem')
    x=v['active_extremum'];target=x['terminal_count'];direction=x['event_probability_endpoint']
    if type(target)!=int or target not in range(3) or direction not in ('UPPER','LOWER'):
        raise ReviewRefusal('bad active event')
    selected=[hi[i] if (hist[i]['terminal_count']==target)==(direction=='UPPER') else lo[i] for i in range(n)]
    at=sum(selected[i] for i,h in enumerate(hist) if h['terminal_count']==target)/sum(selected)
    if at!=Q(x['continuous_endpoint_probability_exact']) or q[target]!=Q(x['finite_q2_event_probability_exact']) or abs(at-q[target])!=maxima:
        raise ReviewRefusal('bad active endpoint witness')
    p=[sum(lo[i] for i,h in enumerate(hist) if h['terminal_count']==k) for k in range(3)]
    u=[sum(hi[i] for i,h in enumerate(hist) if h['terminal_count']==k) for k in range(3)]
    if Q(v['evidence_lower_exact'])!=sum(p) or Q(v['evidence_upper_exact'])!=sum(u) or [Q(x) for x in v['finite_q2_count_posterior_exact']]!=list(q):
        raise ReviewRefusal('incorrect exact source totals')
    for row in v['per_count_masses']:
        k=row['count']
        if type(k)!=int or k not in range(3) or Q(row['lower_exact'])!=p[k] or Q(row['upper_exact'])!=u[k]:
            raise ReviewRefusal('incorrect per-count mass')
        if Q(row['posterior_lower_exact'])!=p[k]/(p[k]+sum(u[j] for j in range(3) if j!=k)) or Q(row['posterior_upper_exact'])!=u[k]/(u[k]+sum(p[j] for j in range(3) if j!=k)):
            raise ReviewRefusal('incorrect per-count posterior')
    if len(v['per_count_masses'])!=3 or len(v['ranked_endpoint_flip_diagnostics'])!=10:
        raise ReviewRefusal('omitted rows')
    seen=set();effects=[]
    for t in v['ranked_endpoint_flip_diagnostics']:
        name=t['history'];i=ids.index(name)
        if name in seen or t['count']!=hist[i]['terminal_count']:raise ReviewRefusal('duplicate diagnostic')
        seen.add(name)
        orig=selected[i];val=lo[i] if orig==hi[i] else hi[i]
        one=selected.copy();one[i]=val
        at2=sum(one[j] for j,h in enumerate(hist) if h['terminal_count']==target)/sum(one)
        delta=abs(at-at2)
        if Q(t['endpoint_flip_effect_exact'])!=delta or Q(t['interval_width_exact'])!=hi[i]-lo[i]:
            raise ReviewRefusal('counterfactual rank forged')
        if t['active_endpoint']!=('UPPER' if orig==hi[i] else 'LOWER'):
            raise ReviewRefusal('active endpoint forged')
        effects.append(delta)
    if set(seen)!=set(COUNTS) or effects!=sorted(effects,reverse=True):raise ReviewRefusal('ranking incomplete/out of order')
    restrictions=v.get('scope_restrictions')
    if not isinstance(restrictions,dict) or restrictions!={
        'underlying_history_intervals_not_newly_proved':True,
        'endpoint_flip_is_hypothetical_not_certified_error_reduction':True,
        'joint_HGCO_production_integration_qualified':False,
        'full_W_continuous_to_atomic_TV':False,
        'source_factor_instruction_DAG_proved':False,
        'high_fidelity_or_one_percent':False,
        'external_calibration_or_actor_identification':False,
        'original_B_tasks_newly_accepted':0,
        'github_or_lean_used':False} or v.get('classification')!='PRIVATE' or v.get('claim')!='SOFT_ONLY':
        raise ReviewRefusal('scope/acceptance forgery')
    return {'case_id':case,'decision':'PASS_EXHAUSTIVE_VERTEX_REVIEW_SOURCE_CONDITIONAL_ONLY',
            'verified_box_vertices':1<<n,'max_tv_exact':str(maxima),'active_count':target,
            'limitations':'DOES_NOT_INDEPENDENTLY_CERTIFY_UPSTREAM_HISTORY_ENCLOSURES_OR_REAL_WORLD_MODEL'}

if __name__=='__main__':
    root=Path(sys.argv[1]);path=Path(sys.argv[2]);print(json.dumps(check(root,path),sort_keys=True))
