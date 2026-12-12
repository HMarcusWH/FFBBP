"""D24AU independent exact-rational composition / source-kernel reviewer.

Does not import the D24AU producer. Validates frozen law, conditional
survivor-Beta CDF enclosures from a separately written closed-form integral,
source-normalized survival-mask formulas against the original implementation,
all four site-coupled field-pair accumulators, history sums, evidence bounds,
W-free three-category posterior and TV inequalities. The original source
observation factor instructions and prior D24AT intervals remain conditional
premises; the reviewer is NOT a complete instruction-level interval prover.
"""
from __future__ import annotations
from fractions import Fraction as F
from math import factorial, comb, isqrt
from itertools import product
import hashlib,json
from pathlib import Path

from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.d24ar_global_envelope import PROTOCOL_SHA,CASE_SHAS,f,HISTORY_CLASSES

class Reject(ValueError):pass

PARENTS={
 'C06_B1_unavailable_unscheduled':'859426723fb2778ed359fc4cca9915c9faecee4b5e85e40c57d2dd717b5da906',
 'C08_B1_shift_minus025':'ed7e808e53252438ed4abef54b6836a7a6ec2acb31e8ab2572b3d844181ccc21'
}
SURVIVOR={
 '1_births_survive_1_late':(1,1,1),
 '1_births_survive_no_late':(1,1,0),
 '2_births_one_survive_no_late':(2,1,0),
 '2_births_two_survive_no_late':(2,2,0)
}

def demand(test,reason):
 if not test:raise Reject(reason)

def admitted(path,digest):
 p=Path(path)
 demand(p.is_file() and not p.is_symlink(),'missing/nonregular source')
 raw=p.read_bytes();demand(hashlib.sha256(raw).hexdigest()==digest,'frozen SHA mismatch')
 return json.loads(raw)

def beta_midpoint(axis,x):
 """Independent finite-polynomial antiderivative, exact rational or sqrt.

 Beta(a,b) = (b-1)!/[a(a+1)..(a+b-1)] for integer b.  At t=1/2,
 integrate finite expansion t^(a-1)(1-t)^(b-1) term by term. This is
 independent code from the D24AU producer.
 """
 demand(axis in (0,1) and x in (F(0),F(1,2),F(1)),'not a permitted source endpoint')
 a0,b0,k=((F(2),F(2),9) if axis==0 else (F(5,2),F(2),8))
 a,b=a0+k*x,b0+k*(1-x)
 if a==b and axis==0 and x==F(1,2):return F(1,2),F(1,2)
 demand(b.denominator==1 and b>1 and a>1,'unsupported survivor Beta parameters')
 normal=F(1)
 for t in range(int(b)):normal*=a+t
 normal/=factorial(int(b)-1)
 poly=F(0)
 for term in range(int(b)):
  exponent=a+term
  whole=exponent.numerator//exponent.denominator
  demand(exponent.denominator in (1,2),'not a half-integer exponent')
  poly+=F((-1)**term*comb(int(b)-1,term),1)*F(1,2)**whole/exponent
 value=poly*normal
 demand(value>0,'invalid independent Beta primitive')
 if a.denominator==1:return value,value
 scale=10**32
 root=isqrt(scale*scale//2)
 return value*F(root,scale),value*F(root+1,scale)

def conditional_cell(axis,p,c):
 demand(axis in (0,1) and p in (0,1) and c in (0,1),'wrong Beta cell axis/bit')
 left=beta_midpoint(axis,F(p,2))
 right=beta_midpoint(axis,F(p+1,2))
 demand(left[0]>=right[1],'conditional Beta did not stochastically increase')
 return (right[0],left[1]) if c==0 else (1-left[1],1-right[0])

def exact_mask_probability(model,old_sites,together,kept,births=0):
 """Source k1/k2 posterior mask, exact-real exp bracket from inherited primitive.
 This is a mathematical cross-check of the source population_kernel.
 """
 from ffbbp.d24ar_global_envelope import exp_bounds
 b=model.group.base
 n=len(old_sites)
 demand(n in (1,2),'only frozen old population caps')
 lmb=f(b.birth_rate);gamma=f(b.population_coupling)
 surv=[f(b.survival_by_site[z]) for z in old_sites]
 demand(all(0<x<1 for x in surv),'source survival parameter out of range')
 if n==1:
  s=surv[0]
  e0,e1=exp_bounds(gamma)
  dl=1+lmb+s*lmb*(e0-1);du=1+lmb+s*lmb*(e1-1)
  demand(0<dl<=du,'source k1 denominator invalid')
  if kept==(0,) and births==0:return (s/du,s/dl)
  if kept==(0,) and births==1:return (s*lmb*e0/du,s*lmb*e1/dl)
  raise Reject('independent k1 mask/birth selection not admitted')
 u,v=surv
 exp_l,exp_u=exp_bounds(gamma*(1+int(together)))
 dl=1-u*v+u*v*exp_l;du=1-u*v+u*v*exp_u
 demand(0<dl<=du,'source k2 denominator invalid')
 if kept==(0,):z=u*(1-v);return z/du,z/dl
 if kept==(1,):z=(1-u)*v;return z/du,z/dl
 if kept==(0,1):return u*v*exp_l/du,u*v*exp_u/dl
 raise Reject('unsupported mask')

def review(c,protocol,source_dir):
 demand(c.get('schema')=='FFBBP_D24AU_SURVIVOR_BETA_MARKOV_CELL_ENVELOPES_V1','unknown certificate')
 demand(c.get('classification')=='PRIVATE' and c.get('claim')=='SOFT_ONLY','illegal source promotion')
 for name in ('full_source_instruction_exact_real_DAG_certified','continuous_vs_atomic_W_full_TV_bounded_small',
              'one_percent_terminal_count_accuracy_proved','full_HGCO_runtime_qualified',
              'operational_authorization_or_named_actor_inference'):
  demand(c.get(name) is False,'unproven claim promoted '+name)
 demand(c.get('original_B001_B068_full_task_acceptances')==0,'original backlog promotion')
 case=c.get('case_id');demand(case in PARENTS,'case not pinned')
 path=Path(protocol);demand(hashlib.sha256(path.read_bytes()).hexdigest()==PROTOCOL_SHA,'source protocol identity')
 _,model,profile,eps=admitted_case(path,case)
 b=model.group.base
 demand(c['protocol_sha256']==PROTOCOL_SHA and c['case_sha256']==CASE_SHAS[case],'source hashes swapped')
 demand(tuple((f(a),f(bb),f(model.group.persistence[j])) for j,(a,bb) in enumerate(model.group.beta_initial))==
        ((F(2),F(2),F(9)),(F(5,2),F(2),F(8))),'original Beta law changed')
 # Six independently closed-form endpoint CDFs, eight conditional cell bounds.
 endpoint={str((ax,str(t))):[str(z) for z in beta_midpoint(ax,t)] for ax in (0,1) for t in (F(0),F(1,2),F(1))}
 for axis,p,child in product((0,1),repeat=3):
  a,h=conditional_cell(axis,p,child)
  demand(0<a<=h<1,'nonpositive conditional cell')
 for axis,p in product((0,1),repeat=2):
  left,right=(conditional_cell(axis,p,j) for j in (0,1))
  demand(left[0]+right[0]<=1<=left[1]+right[1],'conditional cell partition excludes probability one')
 # Check original normalized old-site and group events against the actual
 # frozen finite population constructor; math here does not import producer.
 finite_events=0
 for sites in ((0,),(1,),(0,0),(0,1),(1,0),(1,1)):
  for together in ((False,True) if len(sites)==2 else (False,)):
   n=len(sites)
   parts=((0,1),) if together else tuple((i,) for i in range(n))
   state=(0,n,tuple((i,site,0) for i,site in enumerate(sites)),parts)
   row={(tuple(survivors),j):prob for survivors,j,prob in b.population_kernel(state)}
   mask_keys=((0,),) if n==1 else ((0,),(1,),(0,1))
   for key in mask_keys:
    for births in ((0,1) if n==1 else (0,)):
     l,u=exact_mask_probability(model,sites,together,key,births)
     actual=F.from_float(row[(key,births)])
     # Exact-real source model vs rounded implementation; not a machine FP proof.
     demand(l-F(1,10**12)<=actual<=u+F(1,10**12),'source population mask discrepancy')
     finite_events+=1
 initial=b.group_kernel(None,(0,1))
 a,bb,d=tuple(f(x) for x in b.group_event_weights)
 demand(abs(F.from_float(next(p for e,g,p in initial if g==((0,),(1,))))-(a+bb))<F(1,10**12),'initial group separation')
 demand(abs(F.from_float(next(p for e,g,p in initial if g==((0,1),)))-d)<F(1,10**12),'initial group merge')
 root=Path(source_dir)
 prev=admitted(root/'evidence/d24at_birth_cells'/(case+'.D24AT_CERT.json'),PARENTS[case])
 demand(c['parent_D24AT_certificate_sha256']==PARENTS[case],'parent certificate swapped')
 demand(c.get('all_four_survivor_histories_bounded')==list(SURVIVOR),'survivor history coverage missing')
 demand(c.get('zero_birth_zero_late_history_retains_D24AT') is True and
        c.get('five_no_survivor_refinements_retained') is True,'non-survivor custody modified')
 extras=c['survivor_envelopes']
 demand(set(extras)==set(SURVIVOR),'invalid survivor history set')
 prev_history={h['history']:h for h in prev['history_intervals']}
 new_history=c.get('history_intervals',[])
 demand(len(new_history)==len(HISTORY_CLASSES)==10,'missing source history')
 demand(set(h['history'] for h in new_history)==set(z[0] for z in HISTORY_CLASSES),'source history keys wrong')
 count_tight=0
 for name,(k,s,j) in SURVIVOR.items():
  row=extras[name]
  demand(tuple(row[z] for z in ('first_births','survivors','late_births'))==(k,s,j),'wrong source survivor branch')
  p=prev_history[name];pl,pu=F(p['lower_exact']),F(p['upper_exact'])
  demand((F(row['D24AT_lower_exact']),F(row['D24AT_upper_exact']))==(pl,pu),'inherited interval altered')
  linked=row['linked_source_field_pair_terms']
  demand(set(linked)=={'0,0','0,1','1,0','1,1'},'source field pair missing')
  sl=sum((F(r['lo']) for r in linked.values()),F(0))
  su=sum((F(r['hi']) for r in linked.values()),F(0))
  demand(0<sl<=su,'negative source field event component')
  demand((sl,su)==(F(row['source_coupled_lower_exact']),F(row['source_coupled_upper_exact'])),'linked source sums forged')
  L,U=max(pl,sl),min(pu,su)
  demand(0<L<=U and (F(row['lower_exact']),F(row['upper_exact']))==(L,U),'source interval intersection invalid')
  demand(row['actually_tightened'] is (L>pl or U<pu),'source refinement flag forged')
  count_tight+=int(L>pl or U<pu)
 demand(c['strictly_tightened_survivor_history_count']==count_tight,'history improvement count wrong')
 rows=[]
 for h in new_history:
  key=h['history'];z=prev_history[key]
  demand(h['terminal_count']==z['terminal_count'],'terminal count mapping changed')
  l,u=(F(extras[key]['lower_exact']),F(extras[key]['upper_exact'])) if key in extras else (F(z['lower_exact']),F(z['upper_exact']))
  demand((F(h['lower_exact']),F(h['upper_exact']))==(l,u),'history mass replaced illegally')
  demand(h['survivor_refined'] is (key in extras),'survivor status forged')
  rows.append((h['terminal_count'],l,u))
 Zl=max(sum((lo for n,lo,hi in rows),F(0)),F(prev['global_source_continuous_evidence_lower_exact']))
 Zu=min(sum((hi for n,lo,hi in rows),F(0)),F(prev['global_source_continuous_evidence_upper_exact']))
 demand(0<Zl<=Zu,'common evidence lower not positive')
 demand((Zl,Zu)==(F(c['continuous_evidence_lower_exact']),F(c['continuous_evidence_upper_exact'])),'forged evidence interval')
 bounds=[]
 for n in range(3):
  a=sum((lo for i,lo,hi in rows if i==n),F(0));b=sum((hi for i,lo,hi in rows if i==n),F(0))
  r=sum((lo for i,lo,hi in rows if i!=n),F(0));s=sum((hi for i,lo,hi in rows if i!=n),F(0))
  bounds.append([max(a/(a+s),a/Zu),min(b/(b+r),b/Zl,F(1))])
 for n in range(3):
  bounds[n][0]=max(bounds[n][0],1-sum((bounds[k][1] for k in range(3) if k!=n),F(0)))
  bounds[n][1]=min(bounds[n][1],1-sum((bounds[k][0] for k in range(3) if k!=n),F(0)))
  demand(0<=bounds[n][0]<=bounds[n][1]<=1,'posterior simplex invalid')
 demand([(h['count'],F(h['lo']),F(h['hi'])) for h in c['count_posterior_intervals']]==
        [(n,x[0],x[1]) for n,x in enumerate(bounds)],'source posterior count enclosures altered')
 q=[F(z) for z in prev['finite_q2_count_posterior_exact']]
 demand([F(z) for z in c['finite_q2_count_posterior_exact']]==q,'q2 source reference altered')
 TV=max(max(abs(q[n]-bounds[n][0]),abs(q[n]-bounds[n][1])) for n in range(3))
 demand(F(c['D24AU_count_TV_upper_exact'])==TV,'new count total variation forged')
 demand(0<TV<=F(c['D24AT_count_TV_upper_exact'])==F(prev['new_D24AT_count_TV_upper_exact']),
        'previous conditional bound weakened')
 demand(F(c['D24AU_TV_outward_12dp'])>=TV,'outward decimal rounded inward')
 demand(c['high_fidelity_status']=='NUMERIC_INCONCLUSIVE','high fidelity status falsely improved')
 return {'schema':'FFBBP_D24AU_INDEPENDENT_REVIEW_V1',
         'case_id':case,'decision':'PASS_SCOPED_RATIONAL_COMPOSITION_AND_SOURCE_KERNEL_AUDIT',
         'Beta_endpoint_CDF_directed_rationals':endpoint,
         'source_population_mask_formula_checks':finite_events,
         'source_survivor_history_classes':len(SURVIVOR),
         'actually_tightened_history_classes':count_tight,
         'all_ten_physical_histories_retained':len(rows),
         'new_W_free_count_TV_upper_exact':str(TV),
         'full_integrand_instruction_DAG_certified':False,
         'field_and_actor_operational_permission':False}
