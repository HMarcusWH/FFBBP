#!/usr/bin/env python3
"""Independent of new E3G-C module: literal rational bounding calculation and
alternate original Phase-A Gaussian mark-origin sum on inherited B017 q rows.
This independently checks the *new bound algebra*, not source B017 physics.
No IEEE-754/betaincinv error certificate or physical-source attestation.
"""
from __future__ import annotations
import argparse,json,math,sys
from fractions import Fraction
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch,SelectedGaussianProfile,selected_epoch_likelihood
from ffbbp.e7_e3g_population_quadrature import transition_row


def V(x):return Fraction.from_float(float(x))
def sqrt_up(q):
 n=math.isqrt((q.numerator*10**18)//q.denominator)
 if n*n*q.denominator<q.numerator*10**18:n+=1
 assert (n*n)*q.denominator>=q.numerator*10**18
 return Fraction(n,10**9)

def algebra(s):
 mm=s['model'];g=mm['group']['base'];q=s['quadrature_order'];ep=s['epoch'];profile=s['profile']
 assert q in (1,2,3)
 wt={1:Fraction(1),2:Fraction(1,2),3:Fraction(4,9)}[q]
 fv=sum(max(abs(V(row[j])) for row in g['field_values']) for j in (0,1))
 sensors=sorted(profile['sensors']);cd=[]
 for src in sensors:
  sensor=mm['observation']['sensors'][src]
  op=next(a for a in ep['epoch']['opportunities'] if a['sensor_id']==src)
  if src in ep['scheduled_missing_sensors']:
   assert op['status']=='UNAVAILABLE'
   cd.append((Fraction(1),Fraction(3,8)));continue
  if op['status']=='UNAVAILABLE':cd.append((Fraction(1),Fraction(0)));continue
  assert op['status']=='ACTIVE';n=len(op['marks'])
  if not n:cd.append((Fraction(1),Fraction(3,8)));continue
  # Frozen RAW E3 sensor variance is measurement + latent target extent,
  # independent of W; clutter variance belongs to the observed sensor too.
  covs=[V(sensor['clutter_covariance'][0][0])]
  sensor_cov=V(sensor['measurement_covariance'][0][0])
  covs.extend(sensor_cov+V(ext[0][0]) for ext in mm['observation']['extent_covariances'])
  if min(covs)<=0:raise AssertionError('Gaussian covariance not positive')
  H=sqrt_up(Fraction(1)/(6*min(covs)))
  C=H**n * Fraction(3*n,8)**n
  D=H**n *(Fraction(3*(n+1),8)**(n+1)+n*Fraction(3*n,8)**n)
  cd.append((C,D))
 (ca,da),(cb,db)=cd
 upper=wt*g['max_live']*fv*(abs(V(g['field_motion_gain']))*ca*cb+abs(V(mm['field_return_gain']))*(da*cb+db*ca))
 return upper,cd

def verify(scenario,claimed):
 if claimed['claim']!='SOFT_ONLY' or claimed['epochs']!=1:raise AssertionError('research scope')
 bound,cd=algebra(scenario)
 assert bound==Fraction(claimed['absolute_error_upper_ideal_real_exact_fraction'])
 assert [[str(c),str(d)] for c,d in cd]==claimed['source_sensor_uniform_density_C_D_rational']
 model=GaussianGroupBridgeModel.from_dict(scenario['model'])
 ep=SelectedGaussianEpoch.from_dict(scenario['epoch']);prof=SelectedGaussianProfile.from_dict(scenario['profile'])
 row=transition_row(model,None,scenario['quadrature_order'])
 # Alternative exact (clutter/target explicit-origin) Phase-A Janossy
 # implementation, not the new C direct Poisson-superposition evaluator.
 terms=[p*selected_epoch_likelihood(model,z,ep,prof,'B') for z,p in row]
 evidence=math.fsum(terms)
 mismatch=abs(evidence-claimed['source_janossy_evidence_density_NUMERIC_NO_ROUNDOFF_CERTIFICATE'])
 assert mismatch<=2e-12,(mismatch,evidence)
 return dict(schema='FFBBP_E7_E3G_C_SEPARATE_JANOSSY_SOURCE_ALGEBRA_V1',claim='SOFT_ONLY',
             proof='RATIONAL_SQRT_OUTWARD_PI_GT_3_AND_E_GT_8_OVER_3_PLUS_TV_SOFTMAX_COUPLING',
             proof_uses_simple_classical_pi_gt_3_not_machine_pi=True,
             gaussian_count_origin_check='INHERITED_PHASE_A_ALGORITHM_B',
             inherited_B017_and_E3G_physics_not_independently_reproved=True,
             ideal_real_one_epoch_absolute_error_upper=str(bound),
             beta_inverse_and_source_float_error_certified=False,
             multi_epoch_exact_integral_or_realworld_mechanism_qualified=False,
             source_janossy_alternate_numeric=evidence,
             alternate_origin_max_abs_difference=mismatch,
             worlds=len(row))

def main():
 p=argparse.ArgumentParser();p.add_argument('--scenario',required=True);p.add_argument('--report',required=True);p.add_argument('--out',required=True)
 a=p.parse_args();r=verify(json.loads(Path(a.scenario).read_text()),json.loads(Path(a.report).read_text()))
 Path(a.out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 print('PASS',r['worlds'],'interacting worlds, independent upper',r['ideal_real_one_epoch_absolute_error_upper'])
if __name__=='__main__':main()
