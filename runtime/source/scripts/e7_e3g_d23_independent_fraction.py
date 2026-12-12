"""Source-free FROM D23: independently recompute ten-class refinement and 32 vertices.

Only stdlib Fraction/json. Never imports D23's implementation or its methods.
Individual class mathematical interval proof remains in frozen D20/D21/D23
certification code; this is an independent composition and vertex audit.
"""
from pathlib import Path
import json,itertools,hashlib
from fractions import Fraction as F

CATEGORIES={
 '0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
 '1_births_extinct_no_late':0,'1_births_survive_no_late':1,
 '1_births_extinct_1_late':1,'1_births_survive_1_late':2,
 '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
 '2_births_two_survive_no_late':2}

def read(p):return json.loads(Path(p).read_text())
def check(root,actual_certificate=None):
 root=Path(root);base=root/'evidence'
 old=read(base/'e7_e3g_d21_research/D21_COMPLETE_PARTITION.json')
 prior=read(base/'e7_e3g_d22_research/D22_GLOBAL_CARDINALITY_Q2_CERTIFICATE.json')
 bd=base/'e7_e3g_d23_research'
 intervals={k:(F(d['lower_exact']),F(d['upper_exact'])) for k,d in old['ten_exhaustive_disjoint_structural_classes'].items()}
 assertions=[]
 for f in ['MIXED_P2_N3_R2_5.json','MIXED_P3_N3_R2_5.json','MIXED_P4_N4_R2_5.json']:
  x=read(bd/f)
  for key,lo,hi in [('1_births_extinct_1_late','replacement_density_lower_exact','replacement_density_upper_exact'),
                    ('1_births_survive_1_late','survive_plus_newborn_density_lower_exact','survive_plus_newborn_density_upper_exact')]:
   a,b=intervals[key];intervals[key]=(max(a,F(x[lo])),min(b,F(x[hi])))
  assertions.append(f)
 pair=read(bd/'PAIR_G3_R2_5.json');k='2_births_two_survive_no_late'
 a,b=intervals[k];intervals[k]=(max(a,F(pair['continuous_density_lower_exact'])),min(b,F(pair['continuous_density_upper_exact'])))
 if any(not (F(0)<a<=b) for a,b in intervals.values()):raise AssertionError('unbounded D23 interval')
 masses={n:(sum((intervals[k][0] for k in CATEGORIES if CATEGORIES[k]==n),F(0)),
            sum((intervals[k][1] for k in CATEGORIES if CATEGORIES[k]==n),F(0))) for n in range(3)}
 a=F(prior['at_least_one_alive']['source_q2_exact'])
 t=F(prior['three_terminal_cardinality_events']['N2_live_2']['source_q2_exact'])
 e=F(prior['D12_source_to_ideal_q2_reported_coordinate_error_exact'])
 q={0:1-a,1:a-t,2:t}
 errors={};posterior={}
 for n in range(3):
  ll,hh=masses[n]
  otherL=sum((masses[x][0] for x in range(3) if x!=n),F(0))
  otherU=sum((masses[x][1] for x in range(3) if x!=n),F(0))
  low=ll/(ll+otherU);high=hh/(hh+otherL)
  d=e*(2 if n==1 else 1)
  posterior[n]=(low,high)
  errors[n]=max(abs(low-q[n]-d),abs(high-q[n]+d))
 # Independent 2^3 Cartesian exact-integral mass endpoints x 2^2 source-ideal
 # posterior coordinate error vertices, 32 rational checks.
 count=0;max_tv=F(0);max_error_by_card={i:F(0) for i in range(3)}
 for xbits in itertools.product((0,1),repeat=3):
  m=[masses[i][bit] for i,bit in enumerate(xbits)]
  z=sum(m,F(0));post=[v/z for v in m]
  for abits in itertools.product((-1,1),repeat=2):
   aa=a+abits[0]*e;tt=t+abits[1]*e
   ideal=[1-aa,aa-tt,tt]
   if not (0<=min(ideal)<=max(ideal)<=1):raise AssertionError('q2 ideal posterior outside simplex')
   d=[abs(post[i]-ideal[i]) for i in range(3)]
   count+=1
   max_tv=max(max_tv,max(d))
   for i in range(3):max_error_by_card[i]=max(max_error_by_card[i],d[i])
 if count!=32 or any(max_error_by_card[i]!=errors[i] for i in range(3)):
  raise AssertionError('32 vertex extrema differ from rectangle analytic envelope')
 overall=max(errors.values())
 if max_tv!=overall or overall>=F(prior['three_category_total_variation_error_upper_exact']):
  raise AssertionError('global TV identity or actual improvement failed')
 if actual_certificate is not None:
  c=read(actual_certificate)
  if c['D23_refined_three_category_TV_upper_exact']!=str(overall):raise AssertionError('D23 TV differs')
  if c['D23_at_least_one_alive_error_upper_exact']!=str(errors[0]):raise AssertionError('D23 alive differs')
  for i in range(3):
   cv=c['refined_cardinality']['N2_live_'+str(i)]
   if any(cv[k]!=str(val) for k,val in [
    ('continuous_posterior_lower_exact',posterior[i][0]),
    ('continuous_posterior_upper_exact',posterior[i][1]),
    ('continuous_vs_ideal_q2_absolute_error_upper_exact',errors[i])]):
     raise AssertionError('D23 categorical bound differs')
 return {'schema':'FFBBP_D23_STDLIB_FRACTION_32_VERTEX_INDEPENDENT_COMPOSITION_V1',
  'claim':'SOFT_ONLY','mandatory_abstention':True,
  'independent_from_D23_composition_implementation':True,
  'frozen_input_stage_files':assertions+['PAIR_G3_R2_5.json'],
  '32_exact_joint_mass_q2_numeric_vertices_checked':count,
  'all_mathematical_compositions_match':True,
  'verified_ternary_total_variation_upper_exact':str(overall),
  'verified_alive_absolute_error_upper_exact':str(errors[0]),
  'previous_D22_ternary_TV_upper_exact':prior['three_category_total_variation_error_upper_exact'],
  'full_joint_or_operational_posterior_certified':False}
