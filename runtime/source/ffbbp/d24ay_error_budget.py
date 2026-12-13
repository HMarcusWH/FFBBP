"""D24AY: exact endpoint-activity analysis of immutable D24AX history boxes.

No new integration theorem is asserted. The extremal count-TV result is a
logical consequence of existing history rectangles, conditional on their
source-factor provenance. Counterfactual endpoint flips are PRIORITIES ONLY.
"""
from __future__ import annotations
from fractions import Fraction as F
from decimal import Decimal, localcontext
import hashlib
import json
from pathlib import Path

class Refusal(ValueError):
    pass

CASES = {
    "C06_B1_unavailable_unscheduled": "9f8ccc1d5d2f5a7b4ff8d3e5ef35859b1f7a77210bbc413d7c46cec356ea21d6",
    "C08_B1_shift_minus025": "b2264184c99f19b3496afcc7188a63a11f3ad2b2883fd7df2a8fa3c6cbc569d5",
}
HISTORY_COUNTS = {
 "0_births_0_late":0, "0_births_1_late":1, "0_births_2_late":2,
 "1_births_extinct_1_late":1, "1_births_extinct_no_late":0,
 "1_births_survive_1_late":2, "1_births_survive_no_late":1,
 "2_births_extinct_no_late":0, "2_births_one_survive_no_late":1,
 "2_births_two_survive_no_late":2,
}
PARENT_ARCHIVE_SHA256="764706f2ba59c46b641ac18cf711349e646b62cedae168984015f5cbfbf2f86b"

def frac(text: str) -> F:
    if not isinstance(text,str) or len(text)>4000 or not text:
        raise Refusal("invalid rational encoding")
    parts=text.split("/")
    if len(parts)>2 or any(not s.isdigit() or (len(s)>1 and s[0]=='0') for s in parts):
        raise Refusal("noncanonical unsigned rational")
    if len(parts)==2 and int(parts[1])==0:
        raise Refusal("zero denominator")
    return F(int(parts[0]),int(parts[1])) if len(parts)==2 else F(int(parts[0]))

def enc(x: F) -> str:
    return str(x.numerator)+('/'+str(x.denominator) if x.denominator!=1 else '')

def dec(x: F, digits=19) -> str:
    with localcontext() as ctx:
        ctx.prec=digits
        return str(Decimal(x.numerator)/Decimal(x.denominator))

def load_parent(source: Path, case: str):
    if case not in CASES: raise Refusal("unrecognized frozen source case")
    path=Path(source)/'evidence'/'d24ax_two_survivor_tensor'/(case+'.D24AX_CERT.json')
    b=path.read_bytes()
    if hashlib.sha256(b).hexdigest()!=CASES[case]:raise Refusal('parent mathematical certificate bytes not pinned')
    doc=json.loads(b)
    if doc.get('schema')!='FFBBP_D24AX_FACTORED_TWO_SURVIVOR_BETA_HISTORY_SCOPED_V1' or doc.get('case_id')!=case:
        raise Refusal('parent schema/model/case mismatch')
    if (doc.get('claim'), doc.get('classification'), doc.get('high_fidelity_status')) != ('SOFT_ONLY','PRIVATE','NUMERIC_INCONCLUSIVE'):
        raise Refusal('forged source claim boundary')
    for field in ('one_percent_accuracy_proved','continuous_atomic_full_W_TV_small_proved',
                  'full_source_instruction_exact_real_DAG_proved','real_world_operational_permission',
                  'github_or_lean_used'):
        if doc.get(field) is not False: raise Refusal('forged source capability '+field)
    if doc.get('new_original_backlog_task_acceptances')!=0 or doc.get('original_ten_histories_retained') is not True:
        raise Refusal('forged source admission/coverage')
    return doc

def source_rectangles(doc):
    hist=doc['history_intervals']
    if type(hist)!=list or len(hist)!=10:raise Refusal('not ten histories')
    result={}
    for item in hist:
        if type(item)!=dict or set(item)!={'history','terminal_count','lower_exact','upper_exact'}:
            raise Refusal('wrong history schema')
        name=item['history']
        if name not in HISTORY_COUNTS or name in result or type(item['terminal_count'])!=int or item['terminal_count']!=HISTORY_COUNTS[name]:
            raise Refusal('invalid or duplicate history/count')
        lo=frac(item['lower_exact']);hi=frac(item['upper_exact'])
        if not (F(0)<=lo<=hi):raise Refusal('invalid positive interval')
        result[name]=(item['terminal_count'],lo,hi)
    if set(result)!=set(HISTORY_COUNTS):raise Refusal('missing history')
    return result

def analyze_doc(doc):
    hist=source_rectangles(doc)
    p=tuple(map(frac,doc['finite_q2_count_posterior_exact']))
    if len(p)!=3 or any(x<=0 for x in p) or sum(p)!=1:
        raise Refusal('finite q2 count law must be normalized and strictly positive')
    lo=[sum(v[1] for v in hist.values() if v[0]==k) for k in range(3)]
    hi=[sum(v[2] for v in hist.values() if v[0]==k) for k in range(3)]
    if min(lo)<=0:raise Refusal('strictly positive evidence lower floor required')
    # The extrema for a given count event are at the vertices because its
    # posterior is coordinatewise monotone in own/complement mass.
    extrema=[]
    for k in range(3):
        low=lo[k]/(lo[k]+sum(hi[t] for t in range(3) if t!=k))
        high=hi[k]/(hi[k]+sum(lo[t] for t in range(3) if t!=k))
        extrema += [(p[k]-low,k,'LOWER'),(high-p[k],k,'UPPER')]
    winner=max(extrema, key=lambda x:x[0])
    certified=frac(doc['D24AX_count_TV_upper_exact'])
    if winner[0]!=certified or certified!=frac(doc['D24AW_count_TV_upper_exact']):
        raise Refusal('box vertex worst-case TV does not exactly reproduce D24AX')
    upper=winner[2]=='UPPER'; event=winner[1]
    def vertex_values():
        return {name:(r[2] if ((r[0]==event)==upper) else r[1]) for name,r in hist.items()}
    chosen=vertex_values();objective=lambda vals:sum(v for name,v in vals.items() if hist[name][0]==event)/sum(vals.values())
    active_p=objective(chosen)
    if abs(active_p-p[event])!=certified:
        raise Refusal('winning endpoint does not attain bound')
    flips=[]
    for name,(count,l,u) in hist.items():
        c=chosen.copy();c[name]=l if chosen[name]==u else u
        change=abs(active_p-objective(c))
        flips.append({'history':name,'count':count,'active_endpoint':('UPPER' if chosen[name]==u else 'LOWER'),
                      'interval_width_exact':enc(u-l),'endpoint_flip_effect_exact':enc(change),
                      'endpoint_flip_effect_decimal':dec(change)})
    flips.sort(key=lambda r:(-frac(r['endpoint_flip_effect_exact']),r['history']))
    return {'schema':'FFBBP_D24AY_D24AX_RECTANGLE_ENDPOINT_ERROR_BUDGET_V1',
            'case_id':doc['case_id'],'claim':'SOFT_ONLY','classification':'PRIVATE',
            'source_parent_archive_sha256':PARENT_ARCHIVE_SHA256,
            'source_parent_D24AX_cert_sha256':CASES[doc['case_id']],
            'theorem':'EXACT_WORST_CASE_OVER_EXISTING_TEN_INDEPENDENT_HISTORY_MASS_RECTANGLES_ONLY',
            'not_new_global_integration_proof':True,
            'evidence_lower_exact':enc(sum(lo)),'evidence_upper_exact':enc(sum(hi)),
            'finite_q2_count_posterior_exact':[enc(x) for x in p],
            'per_count_masses':[{'count':i,'lower_exact':enc(lo[i]),'upper_exact':enc(hi[i]),
                                 'posterior_lower_exact':enc(lo[i]/(lo[i]+sum(hi[t] for t in range(3) if t!=i))),
                                 'posterior_upper_exact':enc(hi[i]/(hi[i]+sum(lo[t] for t in range(3) if t!=i)))} for i in range(3)],
            'active_extremum':{'terminal_count':event,'event_probability_endpoint':winner[2],
                               'continuous_endpoint_probability_exact':enc(active_p),
                               'finite_q2_event_probability_exact':enc(p[event])},
            'TV_upper_exact':enc(certified),'TV_upper_decimal':dec(certified),
            'prior_D24AX_TV_upper_exact':doc['D24AX_count_TV_upper_exact'],
            'ranked_endpoint_flip_diagnostics':flips,
            'scope_restrictions':{'underlying_history_intervals_not_newly_proved':True,
                'endpoint_flip_is_hypothetical_not_certified_error_reduction':True,
                'joint_HGCO_production_integration_qualified':False,'full_W_continuous_to_atomic_TV':False,
                'source_factor_instruction_DAG_proved':False,'high_fidelity_or_one_percent':False,
                'external_calibration_or_actor_identification':False,'original_B_tasks_newly_accepted':0,
                'github_or_lean_used':False}}

def run(source:Path,case:str):
    return analyze_doc(load_parent(source,case))
