#!/usr/bin/env python3
"""Source-independent real-math full hidden-history check of S8-G.

Does not import FFBBP. Fixed original seven S5 physical laws, 18-state gain/
integrity chain, and S8-E correlated/MNAR standard law are reconstructed using
literal nominal mathematical coefficients, Python/mpmath, and full 2-epoch sums.
Only an independent NUMERIC check. Rigorous enclosure is in the separate
outward fixed-point + proven Taylor arithmetic of the S8-G certificate.
"""
import argparse,json
from itertools import product
from pathlib import Path
import mpmath as mp
mp.mp.dps=65
M=mp.mpf
FAMILIES=('independent','physical_field','interaction_only','sensor_nuisance','field_plus_interaction','equiv_field','equiv_sensor')
PG=list(map(M,('0.15','1.10','2.65')))
EG=list(map(M,('0.12','0.65','1.80')))
P=(M('0.25'),M('0.40'),M('0.35'))
GAINS=tuple(product(range(3),range(3),(0,1)))
ZERO=M(0);ONE=M(1)

def sig(x):return ONE/(ONE+mp.exp(-x))
def bern(y,p):return ONE if y is None else p if y==1 else ONE-p

def states(family):
 us=(-1,1) if family in ('physical_field','sensor_nuisance','field_plus_interaction','equiv_field','equiv_sensor') else (0,)
 return tuple((None,None,u) for u in us) if family.startswith('equiv_') else tuple(product((0,1),(0,1),us))

def gibbs(family,old,u,current):
 if current[0] is None:return ONE
 weights=[]
 for a,b in product((0,1),repeat=2):
  p=ONE
  for k,x in enumerate((a,b)):
   z=ZERO if old is None else M(2*old[k]-1)
   if family in ('physical_field','field_plus_interaction'):z+=M('2.3')*u
   p*=bern(x,sig(z))
  if family in ('interaction_only','field_plus_interaction'):p*=mp.exp(M('1.35')*(2*a-1)*(2*b-1))
  weights.append(p)
 return weights[current[0]*2+current[1]]/sum(weights)

def phys_prior(family,current):
 us=states(family)
 return (M('0.5') if len(set(s[2] for s in us))==2 else ONE)*gibbs(family,None,current[2],current)

def phys_transition(family,prev,new):
 v=M('0.84') if prev[2]==new[2] else M('0.16')
 if prev[2]==new[2]==0:v=ONE
 return v*gibbs(family,prev,new[2],new)

def gain_prior(g):return P[g[0]]*P[g[1]]*(M('0.90') if g[2]==0 else M('0.10'))
def gain_transition(g,h):
 def axis(i,j):return M('0.80') if i==j else M('0.10')
 tr=((M('0.96'),M('0.04')),(M('0.25'),M('0.75')))
 return axis(g[0],h[0])*axis(g[1],h[1])*tr[g[2]][h[2]]

def correlated_mass(r,w,rho,cr,cw):
 ind=(r if cr else ONE-r)*(w if cw else ONE-w)
 common={(True,True):min(r,w),(True,False):max(ZERO,r-w),(False,True):max(ZERO,w-r),(False,False):ONE-max(r,w)}[cr,cw]
 return (ONE-rho)*ind+rho*common

def paired_factor(nominal,reference,witness,gain,trust,prof):
 if reference is None and witness is None:return ONE
 r=sig(gain);w=M('0.94');rho=prof['rho']
 flip=ZERO if trust==0 else M('0.40')
 p=ZERO
 for actual in (0,1):
  pa=flip if actual!=nominal else ONE-flip
  for cr,cw in product((False,True),repeat=2):
   weight=correlated_mass(r,w,rho,cr,cw)
   def observed(mark,correct,who):
    if mark is None:return ONE
    rate=prof[f'{who}_report_if_correct'] if correct else prof[f'{who}_report_if_wrong']
    if mark=='M':return ONE-rate
    return rate if mark==(actual if correct else 1-actual) else ZERO
   p+=pa*weight*observed(reference,cr,'reference')*observed(witness,cw,'witness')
 return p

def emission(family,state,g,record,prof):
 a,b,u=state;val=ONE
 for k,y in enumerate(record['channels']):
  if y is None:continue
  logit=M('1.8')*u if a is None else M('1.35')*(2*state[k]-1)+(M('1.8')*u if family=='sensor_nuisance' else ZERO)
  val*=bern(y,sig(logit))
 for k,y in enumerate(record['physical_probes']):
  if y is not None:val*=bern(y,M('0.5') if a is None else sig(PG[g[0]]*(2*state[k]-1)))
 y=record['environment_probe']
 if y is not None:
  val*=bern(y,sig(EG[g[1]]*u) if family in ('physical_field','sensor_nuisance','field_plus_interaction','equiv_field','equiv_sensor') else M('0.5'))
 for role,gain in (('physical_probe',PG[g[0]]),('environment_probe',EG[g[1]])):
  for nominal in (0,1):
   r=record['calibration_checks'][role][nominal];w=record['reference_audits'][role][nominal]
   val*=paired_factor(nominal,r,w,gain,g[2],prof)
 return val

def full_history(family,records,prof):
 """Enumerate BOTH epochs, no production HMM forward reuse."""
 st=states(family)
 if len(records)==1:
  return mp.fsum(phys_prior(family,s)*gain_prior(g)*emission(family,s,g,records[0],prof) for s in st for g in GAINS)
 if len(records)!=2:raise ValueError('independent complete history only T<=2')
 out=ZERO
 e0={(i,j):emission(family,s,g,records[0],prof) for i,s in enumerate(st) for j,g in enumerate(GAINS)}
 e1={(i,j):emission(family,s,g,records[1],prof) for i,s in enumerate(st) for j,g in enumerate(GAINS)}
 for i,s in enumerate(st):
  for j,ss in enumerate(st):
   tphy=phys_transition(family,s,ss)
   for gi,g in enumerate(GAINS):
    base=phys_prior(family,s)*gain_prior(g)*e0[i,gi]*tphy
    for hj,h in enumerate(GAINS):
     out+=base*gain_transition(g,h)*e1[j,hj]
 return out

def compare(scenario,certificate_json):
 source=scenario['records']; bounds=certificate_json['family_evidence_intervals']
 samples=[]
 # A sample is an implementation check, not the proof of parameter continuum.
 box=scenario['parameter_box']
 for type_ in ('mid','lower','upper'):
  profile={}
  for k,v in box.items():
   a,b=map(lambda q:M(q.split('/')[0])/M(q.split('/')[1]) if '/' in q else M(q),v)
   profile[k]={'mid':(a+b)/2,'lower':a,'upper':b}[type_]
  evidences={}
  for name in FAMILIES:
   v=full_history(name,source,profile)
   low=M(bounds[name]['low_fraction'].split('/')[0])/M(bounds[name]['low_fraction'].split('/')[1])
   high=M(bounds[name]['high_fraction'].split('/')[0])/M(bounds[name]['high_fraction'].split('/')[1])
   if not low<=v<=high:raise AssertionError(f'{name} {type_} value {v} outside {low,high}')
   evidences[name]=v
  f=evidences['physical_field']+evidences['field_plus_interaction']
  theta=f/sum(evidences.values())
  pb=certificate_json['field_class_posterior_enclosure']
  plo=M(pb['low_fraction'].split('/')[0])/M(pb['low_fraction'].split('/')[1]);phi=M(pb['high_fraction'].split('/')[0])/M(pb['high_fraction'].split('/')[1])
  if not plo<=theta<=phi:raise AssertionError('posterior sample outside certificate')
  samples.append({'profile_point':type_,'theta_field_mp65':mp.nstr(theta,35), 'all_seven_evidence_contained':True})
 return {'schema':'FFBBP_E7_S8_G_INDEPENDENT_HIGH_PRECISION_V1','claim':'SOFT_ONLY','method':'NO_FFBBP_IMPORT_FULL_TWO_EPOCH_HISTORY','precision_digits':65,
         'families_verified':list(FAMILIES),'profiles_checked':3,'evidence_containments_checked':21,'posterior_containments_checked':3,
         'samples':samples,'not_a_rigorous_binary64_or_continuum_certificate':True,'external_sensor_authenticity':False}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--scenario',required=True);p.add_argument('--certificate',required=True);p.add_argument('--out',required=True)
 args=p.parse_args();result=compare(json.loads(Path(args.scenario).read_text()),json.loads(Path(args.certificate).read_text()))
 Path(args.out).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print('PASS',result['evidence_containments_checked'],'source-independent ideal-real evidence containments')
