"""N19 separately authored rational reviewer. No N19 producer import; no MPFR.

The original frozen source defines the finite q2 state/event support. This
reviewer independently constructs group exact weights, continuous spatial
score exponents, geometric Taylor tails, tensor-error transport and source
completeness. The certified model target is the *explicitly normalized*
exact-real interpretation of dyadic source parameters, not the raw float row.
"""
from __future__ import annotations
import hashlib,json,math
from fractions import Fraction as F
from itertools import product
from functools import lru_cache
from pathlib import Path
from ffbbp.common import Refusal
from ffbbp.b017_build3_source_bounds import MODEL,PROFILE,PROTOCOL_SHA,CASE_SHAS
from ffbbp.b017_native_population_n18 import source_preflight
from ffbbp.e7_e3g_population_quadrature import transition_row,beta_quantiles,unit_gauss
from ffbbp.continuous_influence import _base_stub

PARENT='f8d1ccb6fdbb0baeb1a118ee84a51384c0e8a51d85750942d4d3cfd9c5badda1'
PREV_CERT='a5714e9face8e2e5bc7ca6ad60d2cbe52f21cb6a6156b2694b0b4f6dc2f19efb'
SOURCE={
 'ffbbp/variable_group.py':'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c',
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
 'ffbbp/interacting_group.py':'7bed1b8f14691b26a703143fb548aa2c08b7228d8f6cf4b3c3de54955819c91a',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'ffbbp/b017_native_population_n18.py':'be20b8d801486a5776040227cff5ea13206266fb240def208c2971ee84b6f9b4',
 'evidence/b017_n18/N18_GIBBS_POPULATION_FINITE_ROW_CERTIFICATE.json':PREV_CERT,
}
GRID=10**24
LIMIT=F(1,10**11)

@lru_cache(maxsize=3000)
def exp_ref(t:F):
 """Certified exp via independent outward integer fixed-point series.

 At 10**40 scale, each Taylor term for nonnegative t<=1 is rounded
 down/up separately, bounding the positive sum k=0..50. The analytic
 remaining tail <= 2/51! < 1/10**40 is added upward by one grid tick.
 For t<0 use the reciprocal identity (endpoints exchange).
 """
 if not isinstance(t,F) or not -1<t<1:raise Refusal('N19 reviewer exponent outside [-1,1]')
 if t==0:return F(1),F(1)
 if t<0:
  l,h=exp_ref(-t)
  return F(1,h),F(1,l)
 scale=10**40
 z=t*scale
 xl=z.numerator//z.denominator
 xu=-(-z.numerator//z.denominator)
 lo=hi=scale
 L=U=scale
 for k in range(1,51):
  lo=(lo*xl)//(scale*k)
  hi=-(-(hi*xu)//(scale*k))
  L+=lo;U+=hi
 # From first omitted term t^51/51!, later term ratios <=1/52;
 # geometric bound <= 2/51!, strictly less than 1/10**40.
 assert 2*scale < math.factorial(51)
 U+=1
 return F(L,scale),F(U,scale)

def read_json(path):
 raw=Path(path).read_bytes()
 def nodups(seq):
  x={}
  for k,v in seq:
   if k in x:raise Refusal('N19 duplicate JSON key')
   x[k]=v
  return x
 try:j=json.loads(raw,object_pairs_hook=nodups,parse_constant=lambda x:(_ for _ in ()).throw(Refusal('N19 nonfinite JSON')))
 except (ValueError,UnicodeError) as e:raise Refusal('N19 unreadable certificate') from e
 if raw!=(json.dumps(j,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii'):
  raise Refusal('N19 noncanonical JSON')
 return j

def qfloat(x):return F.from_float(x)
def ceil_grid(x):return -( (-x).numerator*GRID//(-x).denominator )

def reconstruct_support(model):
 f=transition_row(model,None,2)
 if len(f)!=1058:raise Refusal('N19 reviewer mismatched first support')
 b=model.group.base
 group={};spatial={};total=0;calls=0;maxrow=0
 for old in [None]+[x for x,p in f]:
  state=None if old is None else old[0]
  stub=_base_stub(model.group,state)
  nxt=0 if state is None else state[1]
  prev=() if state is None else tuple((i,s) for i,s,w in state[2])
  frow=b.field_initial if state is None else b.field_transition[state[0]]
  row_terms=0
  for field,fp in enumerate(frow):
   if fp<=0:continue
   for surv,n,pop in b.population_kernel(stub):
    ids=tuple(sorted(surv+tuple(range(nxt,nxt+n))))
    group[(repr(stub),ids)]=(stub,ids)
    options=[beta_quantiles(model,old,i,2) for i in ids]
    for event,part,pgroup in b.group_kernel(stub,ids):
     for drawn in product(*options):
      if any(q !=F(1,4) for w,q in drawn):raise Refusal('N19 reviewer changed q2 probabilities')
      ws=tuple(w for w,q in drawn)
      key=(prev,ids,part,field,ws)
      spatial[key]=(state,ids,part,field,ws)
      calls+=1;row_terms+=4**len(ids)
  maxrow=max(maxrow,row_terms);total+=row_terms
 if (len(group),len(spatial),calls,total,maxrow)!=(89,5030,86814,1154214,1090):
  raise Refusal(f'N19 independent source-support census mismatch {(len(group),len(spatial),calls,total,maxrow)}')
 return group,spatial

def review(root,cert_path):
 root=Path(root);data=read_json(cert_path)
 if data.get('schema')!='FFBBP_B017_N19_FINITE_Q2_FULL_TRANSITION_ROW_A_POSTERIORI_V1' or data.get('classification')!='PRIVATE' or data.get('claim')!='SOFT_ONLY' or data.get('status')!='PASS_SCOPED_ONLY':
  raise Refusal('N19 unsupported or falsely promoted evidence type')
 if data.get('parent_N18_zip_sha256')!=PARENT or data.get('parent_N18_certificate_sha256')!=PREV_CERT or data.get('source_sha256')!=SOURCE:
  raise Refusal('N19 false parent/source identity')
 for n,h in SOURCE.items():
  if not (root/n).is_file() or hashlib.sha256((root/n).read_bytes()).hexdigest()!=h:
   raise Refusal('N19 independent frozen source identity failed '+n)
 for n in ('native_gaussian_janossy_fsum_and_posteriors_certified','native_global_posterior_TV_certified','real_world_field_or_operational_qualification'):
  if data.get(n) is not False:raise Refusal('N19 forbidden global scientific claim')
 if data.get('complete_native_transition_l1_strict_uniform_upper')!=str(LIMIT) or data.get('exact_real_comparator_normalizes_source_dyadic_field_group_extent_and_gibbs_weights') is not True:
  raise Refusal('N19 false comparator or proof ceiling')
 model=source_preflight(root);b=model.group.base
 if (data.get('model_sha256')!=model.model_digest or data.get('model_sha256')!=MODEL or
     data.get('profile_sha256')!=PROFILE or data.get('protocol_sha256')!=PROTOCOL_SHA or
     data.get('original_case_observation_sha256')!=CASE_SHAS):
  raise Refusal('N19 wrong frozen model/protocol/observation identity')
 group_calls,spatial_calls=reconstruct_support(model)
 # Check original field and extent inputs, exact normalization and row errors.
 fld=[('initial',b.field_initial)]+[('transition'+str(i),r) for i,r in enumerate(b.field_transition)]
 eps=F(0)
 if len(data['field_rows'])!=len(fld):raise Refusal('N19 dropped field rows')
 for row,(name,inputs) in zip(data['field_rows'],fld):
  xs=tuple(map(qfloat,inputs));den=sum(xs,F())
  if not den>0 or row['name']!=name or row['native_hex']!=[x.hex() for x in inputs] or row['row_sum_exact']!=str(den) or row['normalized_exact']!=[str(x/den) for x in xs]:
   raise Refusal('N19 field comparator wrong')
  eps=max(eps,sum((abs(x-x/den) for x in xs),F()))
 if str(eps)!=data['max_source_field_raw_vs_normalized_l1_exact']:raise Refusal('N19 field bound wrong')
 ext=[('newborn_site_'+str(s),model.extent_initial_by_site[s]) for s in range(2)]
 ext.extend(('survivor_site_'+str(s)+'_old_'+str(old),model.extent_transition_by_site[s][old]) for s in range(2) for old in range(2))
 if len(data['extent_component_rows'])!=len(ext):raise Refusal('N19 missing extent factor')
 for rec,(name,inputs) in zip(data['extent_component_rows'],ext):
  den=sum(map(qfloat,inputs),F())
  if rec['name']!=name or rec['native_hex']!=[x.hex() for x in inputs] or rec['row_sum_exact']!=str(den) or rec['normalized_exact']!=[str(qfloat(x)/den) for x in inputs]:
   raise Refusal('N19 extent source row replaced')
 ex_err=F()
 for a in ext:
  for e in ext:
   aa=tuple(map(qfloat,a[1]));ee=tuple(map(qfloat,e[1]));az=sum(aa,F());ez=sum(ee,F())
   ex_err=max(ex_err,sum((abs(x*y-(x/az)*(y/ez)) for x,y in product(aa,ee)),F()))
 if str(ex_err)!=data['max_source_extent_raw_vs_normalized_l1_exact']:
  raise Refusal('N19 extent tensor bound incorrect')
 # No import of group-event builder: calculate STAY/SPLIT/MERGE mass from
 # source event labels and exact dyadic weights. Check all reachable group rows.
 expect=[];eg=F();defect=F();a,beta,c=map(qfloat,b.group_event_weights);scale=a+beta+c
 if len(data['group_rows'])!=len(group_calls):raise Refusal('N19 group support incomplete')
 for k,(old,ids) in sorted(group_calls.items(),key=lambda p:repr(p[0])):
  src=b.group_kernel(old,ids)
  if len(src)==1:must={'STAY':scale}
  elif {evt for evt,part,p in src}=={'STAY','SPLIT'}:must={'STAY':a+c,'SPLIT':beta}
  elif {evt for evt,part,p in src}=={'STAY','MERGE'}:must={'STAY':a+beta,'MERGE':c}
  else:raise Refusal('N19 unsupported group event')
  rec=data['group_rows'][len(expect)];expect.append(k)
  ideals=[must[ev]/scale for ev,part,p in src]
  obs=[qfloat(p) for ev,part,p in src];rerr=sum((abs(p-x) for p,x in zip(obs,ideals)),F())
  d=sum(obs,F())-1
  if rec['old_stub_repr']!=repr(old) or rec['ids']!=list(ids) or rec['raw_sum_exact']!=str(sum(obs,F())) or rec['raw_l1_error_exact']!=str(rerr):
   raise Refusal('N19 group source row mismatched')
  if rec['branches']!=[{'event':ev,'partition':[list(blk) for blk in part],
       'native_hex':p.hex(),'ideal_exact':str(ex)} for (ev,part,p),ex in zip(src,ideals)]:
   raise Refusal('N19 group events/weights inaccurate')
  eg=max(eg,rerr);defect=max(defect,abs(d))
 if str(eg)!=data['max_source_group_raw_vs_normalized_l1_exact'] or str(defect)!=data['source_group_max_raw_row_mass_defect_exact'] or defect!=F(1,2**54):
  raise Refusal('N19 group row defect concealed')
 # Independent spatial law: original base-site product times exp of exact
 # field response and pair coupling, NOT a copy of producer's MPFR route.
 if len(data['spatial_rows'])!=len(spatial_calls):raise Refusal('N19 dropped reachable spatial call')
 max_sp=F(0);checked=0;exponents=set()
 for record,(key,(old,ids,part,field,ws)) in zip(data['spatial_rows'],sorted(spatial_calls.items(),key=lambda x:repr(x[0]))):
  prior,_,_,_,_=key
  spec={'prior_sites':[list(pair) for pair in prior],'ids':list(ids),
        'partition':[list(p) for p in part],'field':field,'weights_hex':[[w.hex() for w in pair] for pair in ws]}
  if record['configuration']!=spec:raise Refusal('N19 spatial case omitted/reordered')
  native=model.group.spatial_kernel(old,ids,part,field,ws)
  if len(native)!=len(record['branches']):raise Refusal('N19 spatial native branch missing')
  prev=dict(prior)
  ref=[]
  for sites in product((0,1),repeat=len(ids)):
   bprob=F(1);z=F(0)
   for i,s,w in zip(ids,sites,ws):
    bprob*=qfloat(b.motion_transition[prev[i]][s] if i in prev else b.birth_site[s])
    for fval,wval in zip(b.field_values[field],w):
     z+=qfloat(b.field_motion_gain)*qfloat(fval)*qfloat(wval)*(1 if s else -1)
   if len(ids)==2 and sites[0]==sites[1]:
    together=any(set(ids).issubset(set(grp)) for grp in part)
    z+=qfloat(b.group_motion_coupling if together else b.nongroup_motion_coupling)
   lo,hi=exp_ref(z);ref.append((sites,bprob*lo,bprob*hi));exponents.add(z)
  bottom=sum((x[1] for x in ref),F());top=sum((x[2] for x in ref),F())
  if bottom<=0:raise Refusal('N19 source-normalizer lower unavailable')
  err=F()
  for (sites,p),(sites2,left,right),reported in zip(native,ref,record['branches']):
   if sites!=sites2 or reported.get('site')!=list(sites) or reported.get('native_hex')!=p.hex():
    raise Refusal('N19 wrong native softmax output')
   lower=F(reported['lower_grid'],GRID);upper=F(reported['upper_grid'],GRID)
   if lower>left/top or upper<right/bottom or not 0<=lower<=upper<=1:
    raise Refusal(f'N19 spatial interval conflict key={spec} sites={sites} lowgap={float(lower-left/top):.3g} highgap={float(upper-right/bottom):.3g} native={p.hex()}')
   pv=qfloat(p);err+=max(abs(pv-lower),abs(pv-upper));checked+=1
  if F(record['row_l1_error_bound_grid'],GRID)<err:raise Refusal('N19 forged per-spatial-row error bound')
  max_sp=max(max_sp,err)
 if len(exponents)!=2059:raise Refusal('N19 exact exponent support mismatch')
 if F(data['max_source_spatial_raw_vs_real_l1_upper_exact'])<max_sp:
  raise Refusal('N19 false uniform spatial error')
 # Independent error transport including multiplication and state coalescing.
 prior=read_json(root/'evidence/b017_n18/N18_GIBBS_POPULATION_FINITE_ROW_CERTIFICATE.json')
 ep=F(prior['max_source_raw_l1_error_upper_exact'])
 # A full q2 native branch includes 5 left-associated binary64 products,
 # at most one extra extent product and up to 1,090 nonnegative additions.
 # Prove all intermediate products stay normal by a uniform source-factor
 # lower bound, which also checks absence of zero/negative source branches.
 fmin=min(qfloat(v) for row in fld for v in row[1])
 pmin=min(qfloat(float.fromhex(br['source_probability_hex'])) for rr in prior['rows'] for br in rr['branches'])
 gmin=min(qfloat(float.fromhex(br['native_hex'])) for rr in data['group_rows'] for br in rr['branches'])
 emin=min(qfloat(v) for _,vals in ext for v in vals)
 smin=min(qfloat(float.fromhex(br['native_hex'])) for rr in data['spatial_rows'] for br in rr['branches'])
 if not fmin*pmin*gmin*F(1,16)*smin*emin**2>F(1,2**1022):
  raise Refusal('N19 IEEE subnormal/underflow premise not established')
 if unit_gauss(2)[1]!=(.5,.5):raise Refusal('N19 exact scalar q2 weights invalid')
 if data['max_source_population_raw_vs_real_l1_exact']!=str(ep):raise Refusal('N19 population error not inherited accurately')
 ef,ee,eg2,es=eps,ex_err,eg,F(data['max_source_spatial_raw_vs_real_l1_upper_exact'])
 productnorm=(1+ef)*(1+ep)*(1+eg2)*(1+es)*(1+ee)
 u=F(1,2**53);mul=6*u/(1-6*u);acc=1090*u/(1-1090*u)
 bound=(productnorm-1)+((1+mul)*(1+acc)-1)*productnorm
 if str(bound)!=data['conservative_complete_native_transition_l1_upper_exact'] or not 0<bound<LIMIT:
  raise Refusal('N19 global IEEE transition bound invalid')
 if data['max_conservative_factorwise_kernel_l1_upper_exact']!=str(productnorm-1):raise Refusal('N19 wrong tensor error decomposition')
 if (data.get('source_unique_spatial_configs'),data.get('source_spatial_invocations'),data.get('group_row_calls'),data.get('first_world_count'),data.get('second_epoch_native_arcs'),data.get('maximum_native_branch_terms_per_transition_row')) !=(5030,86814,89,1058,1153156,1090):
  raise Refusal('N19 source counts altered')
 return {'schema':'FFBBP_B017_N19_INDEPENDENT_RATIONAL_REVIEW_V1',
  'status':'PASS_SCOPED_ONLY','claim':'SOFT_ONLY',
  'certificate_sha256':hashlib.sha256(Path(cert_path).read_bytes()).hexdigest(),
  'first_worlds':1058,'group_rows':len(group_calls),'spatial_configurations':len(spatial_calls),
  'spatial_probabilities_reviewed':checked,'independent_exponential_arguments':len(exponents),
  'group_raw_mass_defect_exact':str(defect),
  'independent_max_spatial_l1_checked':str(max_sp),
  'joint_transition_l1_upper_exact':str(bound),
  'independent_rational_exp_60_term_and_geometric_tail':True,
  'finite_q2_only':True,'native_janossy_and_posterior_certified':False}
