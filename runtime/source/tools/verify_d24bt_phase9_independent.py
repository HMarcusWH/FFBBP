"""Independent D24BT Phase9 exact-rational vertex enumeration reviewer.

Reads SHA-pinned FROZEN original source certificates and D24R preregistration
without importing the Phase9 producer or using its rational-ratio routines.
Exhaustively enumerates all 2^10 history-box endpoints for each case and
checks full three-count total variation = half-L1 on each independent box
vertex. Deliberately DOES NOT assert that these vertices represent actual
joint source-model parameter realizations.
"""
from __future__ import annotations
from fractions import Fraction
from itertools import product
from pathlib import Path
from hashlib import sha256
import json

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
PINS={
 'C06_B1_unavailable_unscheduled':('117e3b616eb78630d151dfc6ccd2114a1ed2e8519960fac634dc60806dc74175',
 '460307b6ebbfb3acd4b83c31e611955c5b91f50c056b8e6a15befdd24eb010d2',
 '8b803465763aca1d3dde2d9cb334df56c423650332307f019b27c4ad3bcd0976'),
 'C08_B1_shift_minus025':('d5bd800d262ae39a806a4769d15a73ed03cac6c0dc8bd7ca35cfd1c61247bda0',
 'fac03509c81065c0e558ca98971d8ceedad79d773446035e055046823fb708cf',
 '8d31e0cf3b2f92d537d66ba2c2da521c1b0ce82f52f318fb6add9a438c520789')}
PLACES=('evidence/d24bq_sixteenth_history/{case}.D24BQ_CERT.json',
 'evidence/d24bt_vertex/{case}.D24BT_PHASE1_CERT.json',
 'evidence/d24bt_phase8/{case}.D24BT_PHASE8_FULL_K2_CERT.json')
P='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
LABELS=('0_births_0_late','0_births_1_late','0_births_2_late',
 '1_births_extinct_1_late','1_births_extinct_no_late',
 '1_births_survive_1_late','1_births_survive_no_late',
 '2_births_extinct_no_late','2_births_one_survive_no_late',
 '2_births_two_survive_no_late')
COUNTS=(0,1,2,1,0,2,1,0,1,2)
class Reject(ValueError):pass

def load(root,case):
    if case not in CASES:raise Reject('wrong source case')
    doc=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if doc.is_symlink() or sha256(doc.read_bytes()).hexdigest()!=P:raise Reject('protocol identity differs')
    protocol=json.loads(doc.read_bytes()); records=[d for d in protocol['cases'] if d['id']==case]
    if len(records)!=1:raise Reject('source observation not uniquely pinned')
    c=records[0];epoch=c['epochs'][1]
    if len(c['epochs'])!=2 or epoch['epoch']['epoch']!=1 or len(epoch['epoch']['opportunities'])!=2:
        raise Reject('wrong original opportunity family')
    sensor={x['sensor_id']:x for x in epoch['epoch']['opportunities']}
    if set(sensor)!=set(('A','B')):raise Reject('wrong sensor names')
    if sensor['A']['status']!='ACTIVE' or sensor['A']['marks']:
        raise Reject('changed original A1')
    if case.startswith('C06'):
        if sensor['B']['status']!='UNAVAILABLE' or sensor['B']['marks'] or epoch['scheduled_missing_sensors']:
            raise Reject('C06 schedule/status changed')
    else:
        if sensor['B']['status']!='ACTIVE' or sensor['B']['marks']!=[[-0.25]] or epoch['scheduled_missing_sensors']:
            raise Reject('C08 original measured mark changed')
    weights=c['model']['group']['base']['group_event_weights']
    raw=sum((Fraction.from_float(float(x)) for x in weights),Fraction(0))
    if raw!=Fraction(2**54+1,2**54):raise Reject('source group normalization illicitly changed')
    artifacts=[]
    for path,h in zip(PLACES,PINS[case]):
        p=root/path.format(case=case)
        if p.is_symlink() or sha256(p.read_bytes()).hexdigest()!=h:raise Reject('parent artifact altered')
        artifacts.append(json.loads(p.read_bytes()))
    return artifacts

def independent_review(root,case,produced):
    root=Path(root); bq,p1,p8=load(root,case)
    rows=bq['ten_history_intervals'];
    if (len(rows)!=10 or tuple(row['history'] for row in rows)!=LABELS or
        tuple(row['terminal_count'] for row in rows)!=COUNTS or rows!=p1['ten_history_intervals']):
        raise Reject('original ten-history law partition not verified')
    floors=[Fraction(row['lower_exact']) for row in rows]
    caps=[Fraction(row['upper_exact']) for row in rows]
    if any(l<=0 or l>u for l,u in zip(floors,caps)):raise Reject('impossible source mass')
    compare=list(map(Fraction,bq['q2_count_comparator_exact']))
    if sum(compare)!=1:raise Reject('q2 source count comparator not a probability')
    exact_floor=sum(floors);exact_cap=sum(caps)
    if (exact_floor!=Fraction(bq['common_evidence_floor_exact']) or
        exact_cap!=Fraction(bq['common_evidence_upper_exact']) or exact_floor<=0):
        raise Reject('source positive denominator not independently reproduced')
    bq_k=(floors[9],caps[9]);p8_k=p8['Phase8_intersection_with_inherited_Phase1']
    if (bq_k!=(Fraction(p8_k['lower_exact']),Fraction(p8_k['upper_exact']))):
        raise Reject('k2 inherited interval mismatch')
    best=Fraction(-1);best_vertex=None;best_probs=None;best_coord=None
    count_limits=[[None,None] for _ in range(3)]
    evaluated=0
    for corner in product((0,1),repeat=10):
        vals=tuple(caps[i] if bit else floors[i] for i,bit in enumerate(corner))
        totals=[sum((x for x,k in zip(vals,COUNTS) if k==s),Fraction(0)) for s in range(3)]
        denom=sum(totals)
        pv=[t/denom for t in totals]
        for s,v in enumerate(pv):
            mn,mx=count_limits[s]
            count_limits[s][0]=v if mn is None or v<mn else mn
            count_limits[s][1]=v if mx is None or v>mx else mx
        # For three terminal counts, TV == 1/2 sum_k |p_k-q_k|.
        deviation=sum((abs(pv[j]-compare[j]) for j in range(3)),Fraction(0))/2
        assert deviation==max(abs(pv[j]-compare[j]) for j in range(3))
        if deviation>best:
            best=deviation;best_vertex=corner;best_probs=tuple(pv)
            best_coord=next(j for j in range(3) if abs(pv[j]-compare[j])==deviation)
        evaluated+=1
    if evaluated!=1024:raise Reject('partial vertex enumeration')
    if best!=Fraction(bq['new_count_TV_upper_exact']):raise Reject('relaxed TV ceiling source mismatch')
    if best!=Fraction(produced['exact_box_relaxation_count_TV_supremum']):raise Reject('producer TV differs')
    if (str(exact_floor)!=produced['common_evidence_lower_exact'] or
        str(exact_cap)!=produced['common_evidence_upper_exact']):raise Reject('producer denominator not reproduced')
    for i,(lo,hi) in enumerate(count_limits):
        o=produced['source_derived_three_count_posterior_intervals'][i]
        if (lo,hi)!=(Fraction(o['lower_exact']),Fraction(o['upper_exact'])):
            raise Reject('producer posterior range differs')
    if best_coord!=2 or best_vertex!=tuple(1 if k==2 else 0 for k in COUNTS):
        raise Reject('original source active full box corner changed')
    outward=produced['corrected_outward_17dp_TV_decimal_upper']
    scale=10**17
    ceil=(best.numerator*scale+best.denominator-1)//best.denominator
    expected=str(ceil//scale)+'.'+str(ceil%scale).zfill(17)
    if outward!=expected or Fraction(outward)<best:
        raise Reject('incorrect outward TV decimal display')
    historical=produced['historical_nominal_TV_decimal_display']
    if Fraction(historical)>=best or produced['historical_nominal_decimal_not_a_rigorous_upper'] is not True:
        raise Reject('historical nearest decimal not correctly flagged as insufficient')
    if produced['source_realizability_of_extremal_box_corner_proved'] is not False:
        raise Reject('unsupported source joint attainability promotion')
    return {
       'schema':'FFBBP_D24BT_PHASE9_INDEPENDENT_EXHAUSTIVE_CORNER_REVIEW_V1',
       'case':case,'claim':'SOFT_ONLY','classification':'PRIVATE','status':'PASS_SCOPED_ONLY',
       'source_conditional_ten_box_inputs_inherited_not_reproved':True,
       'reviewer_uses_producer_code':False,
       'source_case_D24R_prereg_sha256':P,
       'independently_enumerated_history_box_vertices':evaluated,
       'source_history_count':len(rows),'terminal_cardinality_support':3,
       'exact_source_evidence_lower':str(exact_floor),
       'exact_source_evidence_upper':str(exact_cap),
       'direct_half_L1_TV_over_all_vertices_exact':str(best),
       'direct_max_coordinate_TV_agrees_for_all_three_count_vertices':True,
       'sharp_relaxed_vertex_bits':list(best_vertex),
       'sharp_relaxed_vertex_posterior_count_vector':[str(v) for v in best_probs],
       'sharp_vertex_is_not_proved_original_source_realizable':True,
       'all_three_normalized_count_bounds_match_producer':True,
       'historical_nominal_decimal_is_below_exact_bound':True,
       'corrected_outward_17dp_TV_decimal_upper':expected,
       'source_native_IEEE_SciPy_libm_fsum_betaincinv_proved':False,
       'whole_observation_count_TV_improved':False,
       'original_full_native_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
    }
