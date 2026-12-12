"""Freeze a source-anchored, nonintegral original-B017 D24AQ pointwise audit."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
from dataclasses import replace
from mpmath import mp
from ffbbp.b017_build3_source_bounds import admitted_case, PROTOCOL_SHA, CASE_SHAS
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from ffbbp.d24aq_pointwise_integrand import independent_transition,independent_epoch_likelihood,exact
from ffbbp.e7_e3g_d4_two_epoch_reference import exact_real_evidence_density_floor, fixed_world_any_epoch_binary64_subcertificate

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
HISTORIES={
 '0_births_0_late':(0,0,0),'0_births_1_late':(0,0,1),
 '0_births_2_late':(0,0,2),'1_births_extinct_1_late':(1,0,1),
 '1_births_extinct_no_late':(1,0,0),'1_births_survive_1_late':(1,1,1),
 '1_births_survive_no_late':(1,1,0),'2_births_extinct_no_late':(2,0,0),
 '2_births_one_survive_no_late':(2,1,0),'2_births_two_survive_no_late':(2,2,0)}
LIMIT=mp.mpf('1e-12')
ROOT=Path('evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json')
SOURCE_FILES=('ffbbp/continuous_influence.py','ffbbp/variable_group.py',
              'ffbbp/gaussian_group_bridge.py','ffbbp/e7_e3g_selected_gaussian.py',
              'ffbbp/e7_e3g_population_quadrature.py','ffbbp/b017_build3_source_bounds.py',
              'ffbbp/d24aq_pointwise_integrand.py')


def _group_events(model,old,new):
    ids=tuple(i for i,s,w in new[0][2])
    old_stub=None if old is None else (old[0][0],old[0][1],tuple((i,s,0) for i,s,w in old[0][2]),old[0][3])
    return [ev for ev,parts,p in model.group.base.group_kernel(old_stub,ids) if parts==new[0][3] and p>0]


def _mutate_w(world,case_idx):
    f,nxt,ents,grp=world[0]
    values=(((.23,.69),(.41,.54)),((.38,.72),(.31,.63)))
    modified=tuple((i,s,values[case_idx%2][i%2]) for i,s,w in ents)
    return ((f,nxt,modified,grp),world[1])


def _select_path(model,key,idx):
    n0,survive,born=HISTORIES[key]
    initial=[world for world,p in transition_row(model,None,1) if len(world[0][2])==n0]
    if n0==2:
        grouped=[w for w in initial if len(w[0][3])==1]
        if grouped:initial=grouped
    by_field=[w for w in initial if w[0][0]==idx%2]
    first=(by_field or initial)[0]
    cand=[]
    for world,p in transition_row(model,first,1):
        n1=len(world[0][2]);late=world[0][1]-first[0][1]
        kept=len(set(i for i,s,w in world[0][2]) & set(i for i,s,w in first[0][2]))
        if late==born and kept==survive and n1==survive+born:cand.append(world)
    if not cand:raise RuntimeError('frozen structural class not enumerated '+key)
    if key=='2_births_two_survive_no_late':
        s=[w for w in cand if len(w[0][3])==2]
        if s:cand=s
    if key in ('0_births_2_late','1_births_survive_1_late'):
        s=[w for w in cand if len(w[0][3])==1]
        if s:cand=s
    by_field=[w for w in cand if w[0][0]==(idx//2)%2]
    second=(by_field or cand)[0]
    e0=_group_events(model,None,first)
    e1=_group_events(model,first,second)
    if not e0 or not e1:raise RuntimeError('group source event absent')
    return first,second,e0[0],e1[0]


def serialize_world(world):
    core,ext=world
    f,nxt,ents,groups=core
    return {'field':f,'next_birth_ordinal':nxt,'entities':[
      {'id':i,'site':site,'weights_binary64_hex':[float(x).hex() for x in weights]}
      for i,site,weights in ents],'partition':[list(part) for part in groups],
      'extents':[[i,z] for i,z in ext]}

def relative(a,b):
    return abs(a-b)/max(abs(a),abs(b),mp.mpf('1e-180'))


def compute(protocol=ROOT):
    mp.dps=85
    protocol=Path(protocol)
    if hashlib.sha256(protocol.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise ValueError('frozen D24R protocol changed')
    anchors={s:hashlib.sha256(Path(s).read_bytes()).hexdigest() for s in SOURCE_FILES}
    data={'schema':'FFBBP_D24AQ_POINTWISE_ORIGINAL_B017_INTEGRAND_AUDIT_V1',
        'classification':'PRIVATE','claim':'SOFT_ONLY','decision':'NUMERIC_INCONCLUSIVE_GLOBAL_CONTINUOUS_BETA',
        'source_protocol_sha256':PROTOCOL_SHA,'source_anchors_sha256':anchors,
        'independent_formula_primitives':'MPMATH_85_DPS_BINARY64_AS_EXACT_DYADICS',
        'comparison_tolerance_relative':str(LIMIT),'source_continuous_integration_certified':False,
        'source_to_global_interval_inclusion_proved':False,
        'continuous_q2_full_posterior_accurate':False,'no_source_model_or_observation_mutation':True,
        'full_backlog_task_acceptances':0,'cases':[]}
    maxdiff=mp.zero;maxdiff_fields={}
    for case_id in CASES:
        c,m,p,ep=admitted_case(protocol,case_id)
        records=[];emissions=[];eventseen=set();shape_survivor=False
        floor=exact_real_evidence_density_floor(m,ep,p)
        if not floor['strict_positive'] or not mp.mpf(floor['lower_display'])>0:raise ArithmeticError('inherited denominator floor missing')
        for idx,key in enumerate(HISTORIES):
            for variant in ('q1_source_support','off_quadrature_continuous_W'):
                a,b,e0,e1=_select_path(m,key,idx)
                if variant=='off_quadrature_continuous_W':
                    a=_mutate_w(a,idx);b=_mutate_w(b,idx+1)
                t0,d0=independent_transition(m,None,a,e0)
                t1,d1=independent_transition(m,a,b,e1)
                y0,z0=independent_epoch_likelihood(m,a,ep[0],p)
                y1,z1=independent_epoch_likelihood(m,b,ep[1],p)
                src_t0=m.transition_density(None,a,e0)
                src_t1=m.transition_density(a,b,e1)
                source_y0_A=selected_epoch_likelihood(m,a,ep[0],p,'A')
                source_y1_A=selected_epoch_likelihood(m,b,ep[1],p,'A')
                source_y0_B=selected_epoch_likelihood(m,a,ep[0],p,'B')
                source_y1_B=selected_epoch_likelihood(m,b,ep[1],p,'B')
                factors={'T0':(t0,src_t0),'T1':(t1,src_t1),
                         'Y0_A':(y0,source_y0_A),'Y1_A':(y1,source_y1_A),
                         'Y0_B':(y0,source_y0_B),'Y1_B':(y1,source_y1_B)}
                discrepancies={k:relative(v,exact(f)) for k,(v,f) in factors.items()}
                worst=max(discrepancies.values())
                maxdiff=max(maxdiff,worst)
                if worst>LIMIT:
                    raise ArithmeticError(f'{case_id} {key} {variant} source integrand discrepancy={mp.nstr(worst,20)}')
                if (surv:=HISTORIES[key][1]):
                    shape_survivor|=any(row[4]=='SURVIVOR' for row in d1['beta_shapes'])
                eventseen.update((e0,e1))
                interval0=fixed_world_any_epoch_binary64_subcertificate(m,ep[0],p,a)
                interval1=fixed_world_any_epoch_binary64_subcertificate(m,ep[1],p,b)
                if not (interval0['source_absolute_error_upper_display']>=0 and interval1['source_absolute_error_upper_display']>=0):
                    raise ArithmeticError('invalid inherited fixed-W interval')
                r={'history':key,'variant':variant,'event0':e0,'event1':e1,
                   'initial_live':HISTORIES[key][0],
                   'survivor_live':HISTORIES[key][1],
                   'second_births':HISTORIES[key][2],
                   'first_field':a[0][0],'second_field':b[0][0],
                   'world0':serialize_world(a),'world1':serialize_world(b),
                   'source_factors_binary64_hex':{k:float(f).hex() for k,(v,f) in factors.items()},
                   'factor_differences_relative':{k:mp.nstr(v,30) for k,v in discrepancies.items()},
                   'max_relative_difference':mp.nstr(worst,30),
                   'mp_pointwise_path_density':mp.nstr(t0*y0*t1*y1,75),
                   'source_pointwise_path_density':float(src_t0*source_y0_A*src_t1*source_y1_A),
                   'epoch0':d0,'epoch1':d1,
                   'epoch0_inherited_fixedW_Janossy_interval':interval0,
                   'epoch1_inherited_fixedW_Janossy_interval':interval1,
                   'epoch0_nuisance':z0,'epoch1_nuisance':z1}
                records.append(r)
                emissions.append(mp.nstr(y1,35))
        if not shape_survivor:raise ArithmeticError('no parent-conditioned survivor Beta tested')
        if not set(['STAY','MERGE','SPLIT']).issubset(eventseen):
            raise ArithmeticError(f'group event test coverage insufficient {eventseen}')
        data['cases'].append({'case_id':case_id,'observation_sha256':CASE_SHAS[case_id],
              'source_model_sha256':m.model_digest,'profile_sha256':hashlib.sha256(json.dumps(p.to_dict(),sort_keys=True,separators=(',',':')).encode()).hexdigest(),
              'inherited_exact_real_evidence_floor_fraction':floor['lower_exact'],
              'inherited_evidence_floor_previously_proved':True,
              'history_classes_tested':len(HISTORIES),'pointwise_scenarios':len(records),
              'source_selected_sensor_states':[[e.status(op.sensor_id) for op in e.epoch.opportunities] for e in ep],
              'event_classes_seen':sorted(eventseen),'survivor_beta_shapes_checked':shape_survivor,
              'max_relative_difference':mp.nstr(max(mp.mpf(x['max_relative_difference']) for x in records),35),
              'all_factor_rows_positive':all(float(v['source_pointwise_path_density'])>0 for v in records),
              'samples':records})
    data['max_relative_difference_all_cases']=mp.nstr(maxdiff,35)
    data['original_model_factorization_tested_on_legal_point_samples']=True
    data['global_original_integrand_inclusion_needs_cellwise_interval_proofs']=True
    return data


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--protocol',default=str(ROOT));ap.add_argument('--output',required=True);args=ap.parse_args()
    rec=compute(args.protocol)
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
    print('D24AQ POINTWISE DIFFERENTIAL PASS',len(rec['cases']),'cases',sum(len(x['samples']) for x in rec['cases']),'samples max',rec['max_relative_difference_all_cases'])

if __name__=='__main__':main()
