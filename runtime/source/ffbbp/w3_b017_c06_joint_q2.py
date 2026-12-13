"""W3-NATIVE-Q2 research bridge for *exact frozen* D24R C06/B017 finite-q2.

The normalized target is the full finite-q2 source-emitted-factor path law
P(X0,X1,U0,U1|Y), with interacting entity, field, group, influence and extent
histories X, one shared nuisance U per co-timed physical epoch, and the
Janossy origin outcome. This is an executable implicit posterior, not a
certification of the original continuous-Beta posterior, true model factors,
external physical truth, or operational inference.

This program consumes the original B017 transition_row, source likelihood,
D11 finite-q2 world index and source-typed W2W3 ancestry graph *without*
mutating them. Its independent consistency check is the separately enumerated
D24AD2 source-emitted-factor terminal-cardinality reference. An independent
exact native B017 tiny-world oracle is STILL REQUIRED for W3 closure.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import hashlib,json,math
from .common import Refusal
from .d24ad2_c06_q2_emitted import load,emission_caches,SOURCE_INDEX_INITIAL,SOURCE_INDEX_ARCS
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_d11_mark_catalog import world_emission_signature,recursive_tuple
from .e7_e3g_selected_gaussian import _sensor_density
from .w2w3_selected_case_pilot import joint_factor_graph

CLAIM='SOFT_ONLY'

def _float_json(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()

def nuisance_distribution(model,profile,epoch,world,source_likelihood):
    """Posterior P(U_t | X_t,Y_t) under source nuisance-marginalized law."""
    rho=profile.shared_state_probability
    rows=[]
    for u, prior in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if prior==0:continue
        conditional=prior
        for op in epoch.epoch.opportunities:
            conditional*=_sensor_density(model,world,op,epoch.status(op.sensor_id),
                                         profile.sensors[op.sensor_id],u,'A')
        rows.append((u,conditional))
    z=math.fsum(r for _,r in rows)
    if not (math.isfinite(z) and z>0 and math.isclose(z,source_likelihood,rel_tol=1e-12,abs_tol=1e-14)):
        raise Refusal('C06 sensor nuisance joint factor does not equal source likelihood')
    return {u:v/z for u,v in rows}

def _view(w):
    core,extent=w
    field,everborn,entities,groups=core
    return (len(entities),field,any(len(g)>=2 for g in groups),
            tuple(i for i,site,response in entities),
            tuple(float(v) for i,s,w in entities for v in w))

def compute(root, expected_json, *, max_arcs=1153156):
    if max_arcs!=SOURCE_INDEX_ARCS:raise Refusal('unapproved finite-q2 support/resource bound')
    root=Path(root)
    model,profile,epochs,index,index_sha,index_file_sha=load(root)
    if len(epochs)!=2 or [epochs[1].status(s) for s in ('A','B')]!=['ACTIVE','UNAVAILABLE']:
        raise Refusal('C06 opportunity law not admitted')
    graph,source_summary=joint_factor_graph(model,profile,epochs)
    if len(graph.factors)!=2 or source_summary[0]['model_transition_count_increment']!=0 or source_summary[1]['model_transition_count_increment']!=1:
        raise Refusal('one physical transition/one joint factor per epoch invariant failed')
    source_caches=emission_caches(model,profile,epochs,index)
    sign_caches=[]
    for t,records in enumerate(index['entries']):
        cache={}
        for item in records:
            for raw in item['source_order_representative_worlds']:
                w=recursive_tuple(raw);key=world_emission_signature(w,False)
                if key not in cache:
                    cache[key]=nuisance_distribution(model,profile,epochs[t],w,source_caches[t][key])
        if len(cache)!=len(source_caches[t]):raise Refusal('incomplete source nuisance support')
        sign_caches.append(cache)
    first=transition_row(model,None,2)
    if len(first)!=SOURCE_INDEX_INITIAL:raise Refusal('native initial support mismatch')
    contributions=[]; groupfield=defaultdict(float);fields=defaultdict(float)
    nus0=defaultdict(float);nus1=defaultdict(float);nun=defaultdict(float)
    groups=defaultdict(float);history=defaultdict(float)
    weights={'w0_sum':0.,'w1_sum':0.,'live_count':0.}
    totals=[0.,0.,0.];arc_count=0
    for old,p0 in first:
        k0=world_emission_signature(old,False)
        obs0=source_caches[0][k0];u0=sign_caches[0][k0]
        o=_view(old)
        for child,ptrans in transition_row(model,old,2):
            arc_count+=1
            if arc_count>max_arcs:raise Refusal('arc cap exceeded')
            k1=world_emission_signature(child,False)
            m=p0*obs0*ptrans*source_caches[1][k1]
            if not m or not math.isfinite(m) or m<0:raise Refusal('unsupported negative/nonfinite physical path mass')
            c=_view(child);u1=sign_caches[1][k1]
            contributions.append(m)
            totals[c[0]]+=m
            fields[('t0',o[1])]+=m;fields[('t1',c[1])]+=m
            groups[('t0',o[2])]+=m;groups[('t1',c[2])]+=m
            groupfield[(c[2],c[1])]+=m
            history[(o[0],c[0])]+=m
            nun[(o[0],c[0])]+=m
            for sign,prob in u0.items():nus0[sign]+=m*prob
            for sign,prob in u1.items():nus1[sign]+=m*prob
            for i,site,w in child[0][2]:
                weights['w0_sum']+=m*w[0];weights['w1_sum']+=m*w[1];weights['live_count']+=m
    if arc_count!=max_arcs:raise Refusal('source prior incomplete arc count')
    evidence=math.fsum(contributions)
    if not evidence>0 or not math.isfinite(evidence):raise Refusal('nonpositive native evidence')
    q2=json.loads(Path(expected_json).read_text())
    if q2['source_observation_sha256']!='af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a':
        raise Refusal('reference source observation mismatch')
    expected=[q2['emitted_factor_ideal_categorical_display'][str(i)] for i in range(3)]
    num_p=[x/evidence for x in totals]
    error=max(abs(a-b) for a,b in zip(num_p,expected))
    # The independent dyadic and current float paths share source factor values;
    # agreement checks accumulation only, not scientific model correctness.
    if error>3e-12:raise Refusal('native joint marginal fails dyadic q2 reference')
    def row(d):return {str(k):v/evidence for k,v in sorted(d.items(),key=lambda a:repr(a[0]))}
    return {'schema':'FFBBP_W3_B017_C06_FINITE_Q2_NATIVE_JOINT_PATH_POSTERIOR_V1',
      'claim':'SOFT_ONLY','decision':'NUMERIC_INCONCLUSIVE_CONTINUOUS_BETA_AND_ABSTAIN_OPERATIONAL',
      'model_hash':model.model_digest,'profile_index_hash':index_file_sha,
      'source_case_id':'C06_B1_unavailable_unscheduled','case_observation_digest':q2['source_observation_sha256'],
      'two_epochs_one_physical_transition':True,'physical_path_support':arc_count,
      'epoch0_source_worlds':len(first),'posterior_event_density':evidence,
      'factor_dag_sha256':graph.graph_digest,'factor_dag_summary':source_summary,
      'raw_dependency_no_reuse':True,'derived_evidence_used_as_independent_likelihood':False,
      'shared_epoch_nuisance_integrated_in_observation_then_recovered_conditionally':True,
      'joint_posterior_implicit_path_Law':'p0(X0)*L0(Y0|X0)*K(X1|X0)*L1(Y1|X1) / Z; U_t conditionals reinserted per epoch',
      'mark_origin_posterior':'TRIVIAL_NO_OBSERVED_MARKS_IN_SELECTED_C06; source status outcomes only',
      'terminal_count':{str(i):num_p[i] for i in range(3)},
      'joint_posterior_group_field_t1':row(groupfield),
      'marginal_fields':row(fields),'marginal_groups':row(groups),
      'marginal_U0':row(nus0),'marginal_U1':row(nus1),
      'count_transition_joint':row(history),
      'mean_W_coordinates_given_an_entity_live_t1':[weights['w0_sum']/weights['live_count'],weights['w1_sum']/weights['live_count']],
      'max_absolute_difference_vs_independently_recomposed_q2_count':error,
      'independent_tiny_world_oracle_applies_to_this_B017_model':False,
      'full_joint_source_B017_finite_q2_only':True,
      'complete_continuous_Beta_and_factor_generator_error_certified':False,
      'independent_full_B017_tiny_world_oracle_available':False,
      'physical_sensor_authenticity_calibrated':False,'real_world_mechanism_attribution_permitted':False}
