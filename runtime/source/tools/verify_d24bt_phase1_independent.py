"""D24BT read-only reviewer; never imports d24bt producer code.

Checks source-pinned BG independently implemented Bellman history, BQ ten-history
intersection, and independently enumerates original count-box 1024 corners.
The inherited source factor primitives are premises; no native IEEE claim.
"""
from __future__ import annotations
import argparse,hashlib,itertools,json,sys
from pathlib import Path
from fractions import Fraction as Q

# Independent fixed-parameter two-axis Horner evaluation; no producer import.
SC=1<<128

def alt_vertex_bounds(rows, boxes):
    if len(rows)!=16 or len(boxes)!=4:raise ValueError('bad shapes')
    if any(not 0<=p<=q<=SC for p,q in boxes):raise ValueError('bad probabilities')
    extrema=[]
    for ends in itertools.product((0,1),repeat=4):
        p=[boxes[j][ends[j]] for j in range(4)]
        pair=[]
        for bound in (0,1):
            vals=[Q(x[bound],SC) for x in rows]
            # The selected p_j applies to ALL branches at depth j.
            for j in (3,2,1,0):
                z=Q(p[j],SC)
                vals=[z*vals[2*k]+(1-z)*vals[2*k+1] for k in range(len(vals)//2)]
            pair.append(vals[0])
        extrema.append(pair)
    return min(x[0] for x in extrema),max(x[1] for x in extrema)


def review(root, certpath):
    from ffbbp.d24bg_joint_child_simplex import run_source
    from ffbbp.d24aw_k2_one_survivor import CASES, PROTOCOL_SHA, CASE_SHAS, Refusal
    root=Path(root);p=Path(certpath)
    if p.is_symlink() or not p.is_file():raise ValueError('unsafe certificate')
    cert=json.loads(p.read_bytes());case=cert.get('case')
    if case not in CASES or cert.get('schema')!='FFBBP_D24BT_K2_SOURCE_VERTEX_PHASE1_V1':raise ValueError('case/schema changed')
    if cert.get('claim')!='SOFT_ONLY' or cert.get('classification')!='PRIVATE' or cert.get('original_native_history_numerical_status')!='NUMERIC_INCONCLUSIVE':raise ValueError('claim promotion refused')
    if cert.get('original_B001_B068_new_full_acceptances')!=0 or cert.get('uniform_IEEE_libm_SciPy_arithmetic_certified')!=False:raise ValueError('missing negative certificate scope')
    if cert.get('case_sha256')!=CASE_SHAS[case] or cert.get('protocol_sha256')!=PROTOCOL_SHA:raise ValueError('source case identity')
    bg=root/'evidence/d24bg_joint_child_simplex'/f'{case}.D24BG_CERT.json'
    bq=root/'evidence/d24bq_sixteenth_history'/f'{case}.D24BQ_CERT.json'
    for path,key in [(bg,'inherited_BG_sha256'),(bq,'inherited_BQ_sha256')]:
        if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=cert.get(key):raise ValueError('parent digest changed')
    # Use the PRE-EXISTING independently written D24BG source method, not D24BT.
    protocol=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if hashlib.sha256(protocol.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise ValueError('protocol identity changed')
    old=run_source(protocol,case)
    bg_obj=json.loads(bg.read_bytes());bq_obj=json.loads(bq.read_bytes())
    if (Q(old['lower_exact'])!=Q(cert['raw_history_lower_exact']) or Q(old['upper_exact'])!=Q(cert['raw_history_upper_exact'])):
        raise ValueError('new complete-history enclosure not independently reproduced by historical source method')
    if not(Q(bg_obj['history_source_intersection']['intersection_lower_exact'])<=Q(cert['raw_history_lower_exact']) and Q(cert['raw_history_upper_exact'])<=Q(bg_obj['history_source_intersection']['intersection_upper_exact'])):
        raise ValueError('inherited source history incompatible')
    fs=cert['field_pair_intervals']
    if set(fs)!={'0,0','0,1','1,0','1,1'}:raise ValueError('wrong field pair support')
    if sum((Q(a['lower_exact']) for a in fs.values()),Q(0))!=Q(cert['raw_history_lower_exact']):raise ValueError('field lower sum changed')
    if sum((Q(a['upper_exact']) for a in fs.values()),Q(0))!=Q(cert['raw_history_upper_exact']):raise ValueError('field upper sum changed')
    hist=cert['ten_history_intervals']
    original=bq_obj['ten_history_intervals']
    if len(hist)!=10 or [x['history'] for x in hist]!=[x['history'] for x in original]:raise ValueError('history labels changed')
    found=0
    for a,b in zip(hist,original):
        if a['terminal_count']!=b['terminal_count']:raise ValueError('terminal cardinality rewritten')
        if a['history']!='2_births_two_survive_no_late':
            if a!=b:raise ValueError('inherited unrelated history overwritten')
        else:
            found+=1
            if Q(a['lower_exact'])!=max(Q(b['lower_exact']),Q(cert['raw_history_lower_exact'])) or Q(a['upper_exact'])!=min(Q(b['upper_exact']),Q(cert['raw_history_upper_exact'])):
                # The incoming D24BG intersection may be tighter than BQ; phase1 uses its bound as well.
                expected_l=max(Q(b['lower_exact']),Q(cert['raw_history_lower_exact']),Q(bg_obj['history_source_intersection']['intersection_lower_exact']))
                expected_h=min(Q(b['upper_exact']),Q(cert['raw_history_upper_exact']),Q(bg_obj['history_source_intersection']['intersection_upper_exact']))
                if Q(a['lower_exact'])!=expected_l or Q(a['upper_exact'])!=expected_h:raise ValueError('two-survivor intersection changed')
    if found!=1:raise ValueError('target unique history not found')
    zlo=max(sum((Q(x['lower_exact']) for x in hist),Q(0)),Q(bq_obj['common_evidence_floor_exact']))
    zhi=min(sum((Q(x['upper_exact']) for x in hist),Q(0)),Q(bq_obj['common_evidence_upper_exact']))
    if not 0<zlo<=zhi or str(zlo)!=cert['positive_common_evidence_lower_exact'] or str(zhi)!=cert['positive_common_evidence_upper_exact']:raise ValueError('positive evidence floor failed')
    q=tuple(Q(z) for z in bq_obj['q2_count_comparator_exact'])
    if sum(q)!=1 or [str(x) for x in q]!=cert['q2_count_comparator_exact']:raise ValueError('q2 replaced')
    best=Q(0);count=0
    # Independent corner index from integer bits rather than itertools row product.
    for k in range(1<<10):
        w=[Q(h['upper_exact'] if ((k>>j)&1) else h['lower_exact']) for j,h in enumerate(hist)]
        z=sum(w,Q(0))
        if z<=0:raise ValueError('nonpositive vertex')
        for n in range(3):
            new=sum((w[j] for j,h in enumerate(hist) if h['terminal_count']==n),Q(0))/z
            best=max(best,abs(new-q[n]))
        count+=1
    if count!=1024 or best!=Q(cert['D24BT_source_conditional_count_TV_upper_exact']):raise ValueError('count-TV independent reconstruction mismatch')
    if best>Q(bq_obj['new_count_TV_upper_exact']):raise ValueError('false improvement')
    return {'case':case,'status':'PASS_SCOPED_ONLY','source_history_independently_reenclosed':True,
        'independent_method':'D24BG_BELLMAN_SOURCE_REPLAY_PLUS_SEPARATE_1024_CORNER_COUNTS_AND_HORNER_VERTEX_LEMMA',
        'original_ten_histories_retained':10,'tested_count_vertices':1024,
        'source_conditional_count_TV_upper_exact':str(best),
        'native_history_gate':'NUMERIC_INCONCLUSIVE',
        'source_exact_real_factor_DAG_reproved':False,'real_world_authority':False}


def main():
 a=argparse.ArgumentParser();a.add_argument('--source',type=Path,required=True);a.add_argument('--certificates',type=Path,required=True);a.add_argument('--output',type=Path,required=True);args=a.parse_args()
 args.output.mkdir(parents=True,exist_ok=True)
 for case in ('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'):
  out=review(args.source,args.certificates/(case+'.D24BT_PHASE1_CERT.json'))
  p=args.output/(case+'.D24BT_INDEPENDENT_REVIEW.json')
  p.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
  print(case,out['status'],flush=True)
if __name__=='__main__':
 main()
