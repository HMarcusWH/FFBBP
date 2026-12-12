"""D24BT Phase12 independent 144-bit k2/s1 auditor.

Never import the Phase12 producer or Phase11 child-vertex optimizer. Directly
reconstruct the original survival masks, two survivor-identity possibilities,
source field/group/site/extent/Janossy factors and conditional two-axis
Beta half-cell probabilities. Exact independent full 1024-corner count TV.
"""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from functools import lru_cache
from ffbbp.b017_build3_source_bounds import admitted_case,PROTOCOL_SHA
from ffbbp.d24ar_global_envelope import f,exp_bounds,_source_pop_first_bounds
from ffbbp.d24av_survivor_parent_quarter import quarter_parent_cells,quarter_parent_box,parent_joint_birth_mass,survivor_axis0_parent_quarter_cell
from ffbbp.d24au_survivor_beta_cells import conditional_survivor_cell_mass,mixed_site_intervals
from ffbbp.d24at_birth_cell_envelopes import cell_sites,cell_epoch_emission
from ffbbp.d24as_field_site_envelope import extent_weight,bounded_expectation_by_site

S=1<<144
COUNTS=(0,1,2,1,0,2,1,0,1,2)
SCHEMA='FFBBP_D24BT_PHASE12_INDEPENDENT_K2S1_144BIT_REVIEW_V1'
TARGET='2_births_one_survive_no_late'
PRIOR={
 'C06_B1_unavailable_unscheduled':'05a3dd45ec10ea771b078292ad617081ea3de8ca5f7735c371d7a54091b7bcc2',
 'C08_B1_shift_minus025':'5df792dafb650b434230a50b9200e2087d175c019c92de66a35e3bc8c0ecd5fc'}
class Reject(ValueError):pass
class Interval:
 def __init__(self,low:int,high:int):
  if type(low) is not int or type(high) is not int or not 0<=low<=high:raise Reject('bad interval')
  self.low=low;self.high=high
 @staticmethod
 def of(a,b=None):
  a=F(a);b=a if b is None else F(b)
  if not 0<=a<=b:raise Reject('source interval invalid')
  return Interval(a.numerator*S//a.denominator,(b.numerator*S+b.denominator-1)//b.denominator)
 def __add__(self,x):return Interval(self.low+x.low,self.high+x.high)
 def __mul__(self,x):return Interval(self.low*x.low//S,(self.high*x.high+S-1)//S)
 def fraction(self):return F(self.low,S),F(self.high,S)
ZERO=Interval(0,0)

def direct_probability_range(code):
 q,h=code
 x=[tuple(map(F,survivor_axis0_parent_quarter_cell(q,b))) for b in (0,1)]
 y=[tuple(map(F,conditional_survivor_cell_mass(1,h,b))) for b in (0,1)]
 ans=[]
 for l,r in (x,y):
  lo=max(l[0],1-r[1]);hi=min(l[1],1-r[0])
  if not 0<=lo<=hi<=1:raise Reject('conditional normalized Bernoulli complement violated')
  ans.append((lo.numerator*S//lo.denominator,(hi.numerator*S+hi.denominator-1)//hi.denominator))
 return tuple(ans)

def separate_corner(table,range_pair):
 if len(table)!=4 or len(range_pair)!=2:raise Reject('child cardinality')
 ends=[]
 for p in range_pair[0]:
  for q in range_pair[1]:
   weights=(p*q,p*(S-q),(S-p)*q,(S-p)*(S-q))
   ends.append((sum(w*v.low for w,v in zip(weights,table)),sum(w*v.high for w,v in zip(weights,table))))
 d=S*S
 return Interval(min(z[0] for z in ends)//d,(max(z[1] for z in ends)+d-1)//d)

def reference(root:Path,case:str):
 root=Path(root);proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 if case not in PRIOR or proto.is_symlink() or hashlib.sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise Reject('source protocol differs')
 _,model,profile,epochs=admitted_case(proto,case);b=model.group.base
 if (b.max_live,b.max_ever_born,b.max_births_per_epoch,b.site_count)!=(2,2,2,2):raise Reject('population support changed')
 if tuple((f(a),f(c),f(model.group.persistence[i])) for i,(a,c) in enumerate(model.group.beta_initial))!=((F(2),F(2),F(9)),(F(5,2),F(2),F(8))):raise Reject('original Beta shapes changed')
 aa,bb,cc=tuple(f(x) for x in b.group_event_weights);raw=aa+bb+cc
 if raw!=F(2**54+1,2**54):raise Reject('unnormalized group row silently corrected')
 groups=((False,aa+bb),(True,cc));pop0=Interval.of(*_source_pop_first_bounds(b)[2])
 @lru_cache(None)
 def old_site(f0,codes,together):return cell_sites(b,f0,quarter_parent_box(codes),together)
 @lru_cache(None)
 def old_mark(f0,codes,g0,site,ext):return Interval.of(*cell_epoch_emission(model,profile,epochs[0],old_site(f0,codes,g0)[1],site,ext))
 @lru_cache(None)
 def next_mark(f1,oldsite,oldext,a,c):
  box=(((F(a,2),F(a+1,2)),(F(c,2),F(c+1,2))),)
  sp,g=mixed_site_intervals(b,f1,box,1,(oldsite,),False)
  rows={}
  for sites in sp:
   pairs=[(extent_weight(model,sites,(e,),1,(oldext,)),cell_epoch_emission(model,profile,epochs[1],g,sites,(e,))) for e in (0,1)]
   rows[sites]=(sum(weight*x[0] for weight,x in pairs),sum(weight*x[1] for weight,x in pairs))
  return Interval.of(*bounded_expectation_by_site(sp,rows))
 @lru_cache(None)
 def table(f1,oldsite,oldext):return tuple(next_mark(f1,oldsite,oldext,a,c) for a,c in product((0,1),repeat=2))
 @lru_cache(None)
 def child(f1,code,site,ext):return separate_corner(table(f1,site,ext),direct_probability_range(code))
 @lru_cache(None)
 def masks(sites,g0):
  u,v=(f(b.survival_by_site[sites[i]]) for i in (0,1))
  gl,gh=exp_bounds(f(b.population_coupling)*(1+int(g0)))
  zl=1-u*v+u*v*gl;zh=1-u*v+u*v*gh
  if not 0<zl<=zh:raise Reject('wrong source population denominator')
  return ((0,Interval.of(u*(1-v)/zh,u*(1-v)/zl)),
          (1,Interval.of((1-u)*v/zh,(1-u)*v/zl)))
 pairs={};mass=ZERO
 for f0,f1 in product((0,1),repeat=2):
  subtotal=ZERO
  for codes_ in quarter_parent_cells(2):
   codes=tuple(codes_);birth=Interval.of(*parent_joint_birth_mass(codes))
   for g0,weight in groups:
    sitep,_=old_site(f0,codes,g0)
    for sites in product((0,1),repeat=2):
     site=Interval.of(*sitep[sites]);mask=masks(sites,g0)
     for exts in product((0,1),repeat=2):
      ex=Interval.of(f(model.extent_initial_by_site[sites[0]][exts[0]])*f(model.extent_initial_by_site[sites[1]][exts[1]]))
      first=birth*Interval.of(weight)*site*ex*old_mark(f0,codes,g0,sites,exts)
      for old,pmask in mask:
       subtotal=subtotal+first*pmask*child(f1,codes[old],sites[old],exts[old])
  term=pop0*Interval.of(f(b.field_initial[f0])*f(b.field_transition[f0][f1])*raw)*subtotal
  if term.low<=0:raise Reject('invalid original positive field term')
  pairs[f'{f0},{f1}']=term.fraction();mass=mass+term
 if set(pairs)!={'0,0','0,1','1,0','1,1'}:raise Reject('incomplete field pairs')
 return mass.fraction(),pairs

def all_corners(m,q):
 if len(m)!=10 or len(q)!=3 or sum(q)!=1:raise Reject('original 10-history source')
 best=(-F(1),None,None)
 for corner in product((0,1),repeat=10):
  mm=[m[i][corner[i]] for i in range(10)];den=sum(mm,F(0))
  if den<=0:raise Reject('not positive source evidence')
  for k in range(3):
   score=abs(sum((mm[j] for j in range(10) if COUNTS[j]==k),F(0))/den-q[k])
   if score>best[0]:best=(score,k,corner)
 return best

def verify(root:Path,case:str,cert:dict):
 root=Path(root)
 if (cert.get('schema')!='FFBBP_D24BT_PHASE12_K2_ONE_SURVIVOR_SHARED_BETA_V1' or cert.get('case')!=case
     or cert.get('claim')!='SOFT_ONLY' or cert.get('classification')!='PRIVATE' or cert.get('native_full_history_numeric_gate')!='NUMERIC_INCONCLUSIVE'
     or cert.get('native_SciPy_fsum_libm_rounding_proved') is not False
     or cert.get('original_B001_B068_new_full_acceptances')!=0):raise Reject('scientific scope forgery')
 before=root/'evidence/d24bt_phase11'/f'{case}.D24BT_PHASE11_CERT.json'
 if before.is_symlink() or hashlib.sha256(before.read_bytes()).hexdigest()!=PRIOR[case]:raise Reject('frozen Phase11 certificate source mismatch')
 older=json.loads(before.read_bytes());raw,pairs=reference(root,case)
 v=cert['source_conditional_calculation'];lo,hi=map(F,(v['lower_exact'],v['upper_exact']))
 if not lo<=raw[0]<=raw[1]<=hi:raise Reject('independent 144bit history outside producer')
 if set(v['field_pairs'])!=set(pairs):raise Reject('incomplete source field pair')
 for k,p in pairs.items():
  L,U=map(F,v['field_pairs'][k]);
  if not L<=p[0]<=p[1]<=U:raise Reject('independent field term outside producer')
 m=[tuple(map(F,x)) for x in older['ten_history_mass_intervals_exact']]
 m[8]=(max(m[8][0],lo),min(m[8][1],hi))
 if [str(x) for x in m[8]]!=cert['intersected_history_interval_exact']:raise Reject('wrong inherited source intersection')
 if [[str(x) for x in xx] for xx in m]!=cert['ten_history_mass_intervals_exact']:raise Reject('history labels or masses changed')
 q=tuple(map(F,json.loads((root/'evidence/d24bq_sixteenth_history'/f'{case}.D24BQ_CERT.json').read_bytes())['q2_count_comparator_exact']))
 tv,which,_=all_corners(m,q)
 if str(tv)!=cert['new_source_conditional_count_TV_upper_exact'] or not tv<F(older['new_source_conditional_count_TV_upper_exact']):raise Reject('independent ten-history posterior TV wrong')
 scale=10**17;ceil=(tv.numerator*scale+tv.denominator-1)//tv.denominator
 display=f'{ceil//scale}.{ceil%scale:017d}'
 if cert['corrected_outward_17dp_TV_upper']!=display:raise Reject('TV displayed below exact upper')
 return {'schema':SCHEMA,'case':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
  'independent_144bit_history_interval_exact':list(map(str,raw)),
  'independent_144bit_field_pair_intervals_exact':{k:list(map(str,v)) for k,v in pairs.items()},
  'producer_history_and_field_pairs_enclose_independent':True,
  'all_1024_ten_history_box_corners_recomputed':1024,
  'independent_exact_count_TV_upper':str(tv),'active_count':which,
  'correct_outward_17dp':display,'review_status':'PASS_SCOPED_ONLY',
  'original_native_SciPy_libm_error_proved':False,'inherited_source_factor_lemmas_reproved':False,
  'real_world_or_operational_authority':False}
