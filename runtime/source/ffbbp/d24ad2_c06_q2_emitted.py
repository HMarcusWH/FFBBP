"""D24AD-2 / C06 complete finite-q2 source-emitted factor arithmetic.

Follows a distinct finite support enumeration (1058 q2 initial worlds and all
1,153,156 successor arcs) instead of importing D24Y continuous-history
integration. Exact dyadic integer products audit the factors emitted by the
source's binary64 routines only. It expressly does NOT certify the source's
real-valued mathematical factors or beta-quantile generation accuracy.
SOFT_ONLY; no C05/C07 numbers, priors, tolerances or posterior ported.
"""
from __future__ import annotations
import json,math,sys,hashlib
from fractions import Fraction as Q
from pathlib import Path
from .common import Refusal,digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import SelectedGaussianEpoch, SelectedGaussianProfile, selected_epoch_likelihood
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_d11_mark_catalog import world_emission_signature,recursive_tuple

SCHEMA='FFBBP_D24AD2_C06_Q2_COMPLETE_EMITTED_FACTOR_REFERENCE_V1'
C06='C06_B1_unavailable_unscheduled'
MODEL='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PROFILE='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
OBS='af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a'
ORIGINAL='23fdc4240640fc8d626ee1533a9d7e0bf42d5c809f5993f80586e00ed66365e6'
SOURCE_INDEX_INITIAL=1058
SOURCE_INDEX_ARCS=1153156
INTEGER_BITS=1200


def binary_float_product_as_fixed_int(xs):
    numerator=1;expo=0
    for x in xs:
        if type(x) is not float or not math.isfinite(x) or not 0<=x<=2:
            raise Refusal('C06 dyadic product requires finite supported float')
        n,d=x.as_integer_ratio()
        if d & (d-1):raise Refusal('non power-of-two float denominator')
        e=d.bit_length()-1
        if e>INTEGER_BITS//4:raise Refusal('unsupported tiny binary64 factor')
        numerator*=n;expo+=e
    if expo>INTEGER_BITS:raise Refusal('C06 factor exact dyadic exponent budget exceeded')
    return numerator<<(INTEGER_BITS-expo)


def load(root):
    root=Path(root)
    raw_protocol=(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_bytes()
    if hashlib.sha256(raw_protocol).hexdigest()!='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0':
        raise Refusal('C06 original preregistration bytes changed')
    protocol=json.loads(raw_protocol)
    if protocol.get('pre_execution_digest')!='5a2058d33630e36eaf334c17d44f4e7b08eff5ac3f0f1fe48c2c316829a53dd8':
        raise Refusal('C06 original preregistration changed')
    selected=next((x for x in protocol['cases'] if x['id']==C06),None)
    if selected is None or selected['change']!='mask' or selected['change_value']!=[1,'B','unscheduled']:
        raise Refusal('missing exact C06 original observation')
    m=GaussianGroupBridgeModel.from_dict(selected['model'])
    p=SelectedGaussianProfile.from_dict(selected['profile'])
    eps=tuple(SelectedGaussianEpoch.from_dict(v) for v in selected['epochs'])
    if (m.model_digest,digest(p.to_dict()),digest([x.to_dict() for x in eps]))!=(MODEL,PROFILE,OBS):
        raise Refusal('C06 model/profile/observation SHA mismatch')
    if len(eps)!=2 or [x.status('A') for x in eps]!=['SCHEDULED_MISSING','ACTIVE'] or [x.status('B') for x in eps]!=['ACTIVE','UNAVAILABLE']:
        raise Refusal('C06 physical opportunity nonalias violated')
    if eps[1].scheduled_missing_sensors or any(op.marks for op in eps[1].epoch.opportunities):
        raise Refusal('C06 unavailable sensor must not report or contain marks')
    i_file=root/'evidence/e7_e3g_d11_research/D11_ALL_EMISSIONS_INDEX.json'
    index=json.loads(i_file.read_text());known=index.pop('index_content_sha256',None)
    content=json.dumps(index,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()
    if known!=hashlib.sha256(content).hexdigest() or index['observations_sha256']!=ORIGINAL or index['model_sha256']!=MODEL or index['profile_sha256']!=PROFILE:
        raise Refusal('source-independent q2 transition/world signature index altered')
    if index['parents']!=SOURCE_INDEX_INITIAL or index['arcs']!=SOURCE_INDEX_ARCS or index['source_order_counts']!=[546,10914]:
        raise Refusal('unexpected source finite q2 support')
    return m,p,eps,index,known,hashlib.sha256(i_file.read_bytes()).hexdigest()


def emission_caches(model,profile,epochs,index):
    caches=[]
    for epoch_i,records in enumerate(index['entries']):
        row={}
        for rec in records:
            for raw in rec['source_order_representative_worlds']:
                w=recursive_tuple(raw)
                key=world_emission_signature(w,False)
                l=selected_epoch_likelihood(model,w,epochs[epoch_i],profile,'A')
                if not math.isfinite(l) or not l>0:raise Refusal('C06 complete support requires positive conditional likelihood')
                if key in row and row[key]!=l:raise Refusal('duplicate q2 emission with contradictory likelihood')
                row[key]=l
        if len(row)!=index['source_order_counts'][epoch_i]:
            raise Refusal('C06 missing source emitted-world observation support')
        caches.append(row)
    return caches


def compute(root, progress=False):
    if not (sys.float_info.radix==2 and sys.float_info.mant_dig==53 and sys.float_info.rounds==1):
        raise Refusal('C06 q2 dyadic audit requires binary64 round-to-nearest')
    m,p,epochs,index,index_content_hash,index_file_hash=load(root)
    c0,c1=emission_caches(m,p,epochs,index)
    first=transition_row(m,None,2)
    if len(first)!=SOURCE_INDEX_INITIAL:raise Refusal('C06 first-world support mismatch')
    integers=[0,0,0];prob0=[];prob1=[];prob2=[];total_n=0
    max_row=0
    for k,(w0,p0) in enumerate(first):
        l0=c0[world_emission_signature(w0,False)]
        row=transition_row(m,w0,2)
        total_n+=len(row);max_row=max(max_row,len(row))
        if total_n>SOURCE_INDEX_ARCS:raise Refusal('C06 excess q2 arc count')
        suball=[];one=[];two=[]
        for w1,tr in row:
            l1=c1[world_emission_signature(w1,False)]
            n=len(w1[0][2])
            integers[n]+=binary_float_product_as_fixed_int((p0,l0,tr,l1))
            v=tr*l1
            suball.append(v)
            one.append(v if n>0 else 0.0)
            two.append(v if n==2 else 0.0)
        first_mass=p0*l0
        prob0.append(first_mass*math.fsum(suball))
        prob1.append(first_mass*math.fsum(one))
        prob2.append(first_mass*math.fsum(two))
        if progress and (k+1)%100==0:print('C06 q2 world',k+1,'/',SOURCE_INDEX_INITIAL,'arcs',total_n,flush=True)
    if total_n!=SOURCE_INDEX_ARCS or min(integers)<=0:raise Refusal('C06 finite q2 missing/zero count support')
    Z=sum(integers)
    src_evidence=math.fsum(prob0)
    if not src_evidence>0:raise Refusal('C06 source reported denominator zero')
    alive=math.fsum(prob1)/src_evidence
    two=math.fsum(prob2)/src_evidence
    binary_probs=[1-alive,alive-two,two]
    if any(not math.isfinite(x) or x<0 or x>1 for x in binary_probs):raise Refusal('C06 binary ratio invalid')
    exact=[Q(n,Z) for n in integers]
    report=[Q.from_float(float(x)) for x in binary_probs]
    errors=[abs(x-y) for x,y in zip(exact,report)]
    return {
      'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'NUMERIC_INCONCLUSIVE_FOR_COMPLETE_SOURCE_TO_IDEAL_Q2_AND_ABSTAIN_OPERATIONAL',
      'source_model_sha256':MODEL,'source_profile_sha256':PROFILE,'source_observation_sha256':OBS,
      'not_c05_or_c07':True,'source_structural_index_content_sha256':index_content_hash,'source_index_file_sha256':index_file_hash,
      'exactly_two_physical_epochs_one_transition':True,'original_world_count':SOURCE_INDEX_INITIAL,'transition_arcs':total_n,
      'max_arcs_in_row':max_row,'unique_emission_signatures':[len(c0),len(c1)],'finite_q2_rule':'SOURCE_TWO_NODE_BETA_QUANTILE_QUADRATURE',
      'binary64_source_evidence':src_evidence,'emitted_binary64_integer_denominator_bits':INTEGER_BITS,
      'emitted_factor_int_masses':[str(x) for x in integers], 'emitted_factor_total_int':str(Z),
      'emitted_factor_ideal_categorical_exact':{str(i):str(x) for i,x in enumerate(exact)},
      'emitted_factor_ideal_categorical_display':{str(i):float(x) for i,x in enumerate(exact)},
      'source_float_report_categorical_exact':{str(i):str(x) for i,x in enumerate(report)},
      'source_float_report_categorical_display':{str(i):float(x) for i,x in enumerate(report)},
      'emitted_factor_source_report_TV_upper_exact':str(max(errors)),
      'emitted_factor_source_report_TV_upper_display':float(max(errors)),
      'included_numeric_error_components':['exact dyadic products of source-emitted binary64 factors','unrounded integer mass and posterior normalization','nested original binary64 multiplication and fsum comparison'],
      'missing_numeric_error_components':['source binary64 finite-q2 transition-vs-exact-real values','source binary64 shared nuisance Janossy-vs-exact-real values','SciPy inverse-Beta q2 node-vs-exact-quantile error'],
      'complete_finite_q2_numerical_allowance_derived':False,
      'any_C05_C07_allowance_transferred':False,'full_joint_posterior_or_operational_permission':False}
