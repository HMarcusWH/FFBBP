"""Independent Fraction-only checker of D22 posterior/evidence bridge.

Does not import the D22 implementation, nor calculate/fit any posterior using
unnormalized source q2 strata. Checks all eight extreme combinations of the
three exact-continuous cardinality mass intervals and four joint source-to-q2
numeric-error endpoints. This confirms the three-category TV identity using
an independent convex-vertex method.
"""
from __future__ import annotations
import argparse
import hashlib
import itertools
import json
from fractions import Fraction as Q
from pathlib import Path

HIST={
 '0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
 '1_births_extinct_no_late':0,'1_births_survive_no_late':1,
 '1_births_extinct_1_late':1,'1_births_survive_1_late':2,
 '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
 '2_births_two_survive_no_late':2}

def _load(r,d,name):
 return json.loads((r/'evidence'/f'e7_e3g_d{d}_research'/name).read_text())

def _exact_float(f):return Q.from_float(f)

def _sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def check(root,certificate_path):
 r=Path(root);cert=json.loads(Path(certificate_path).read_text())
 d21=_load(r,21,'D21_COMPLETE_PARTITION.json');d11=_load(r,11,'D11_REPORTED_CATEGORICAL_FIXED_W_CERTIFICATE.json')
 d12=_load(r,12,'D12_NODE_AND_REPORTED_POSTERIOR_CERTIFICATE.json')
 src=_load(r,11,'D11_UNMODIFIED_SOURCE_D4_SECOND_MARK.json')
 hist=d21['ten_exhaustive_disjoint_structural_classes']
 assert set(hist)==set(HIST)
 boxes=[[Q(0),Q(0)] for i in range(3)]
 for name,cat in HIST.items():
  x=hist[name];assert x['live']==cat
  for axis,key in enumerate(('lower_exact','upper_exact')):
   boxes[cat][axis]+=Q(x[key])
 assert Q(0)<sum(row[0] for row in boxes)<=sum(row[1] for row in boxes)
 psrc_alive=_exact_float(src['posterior_live_binary64'])
 psrc_two=_exact_float(src['posterior_two_binary64'])
 assert psrc_alive==_exact_float(d11['categorical_posterior_coordinates_verified']['alive']['source_D4_posterior'])
 assert psrc_two==_exact_float(d11['categorical_posterior_coordinates_verified']['two']['source_D4_posterior'])
 s=(1-psrc_alive, psrc_alive-psrc_two, psrc_two)
 e=Q(d12['FOUR_reported_source_coordinate_vs_ideal_exact_Gauss_nodes_bound_exact'])
 absmax=[Q(0)]*3;sgn_min=[Q(10)]*3;sgn_max=[Q(-10)]*3
 vertex_count=0
 for mask in itertools.product((0,1),repeat=3):
  den=sum(boxes[i][mask[i]] for i in range(3))
  p=tuple(boxes[i][mask[i]]/den for i in range(3))
  for da,dt in itertools.product((-e,e),repeat=2):
   q=(1-psrc_alive-da,psrc_alive+da-psrc_two-dt,psrc_two+dt)
   assert sum(q)==1 and sum(p)==1
   tv=sum(abs(p[i]-q[i]) for i in range(3))/2
   assert tv==max(abs(p[i]-q[i]) for i in range(3))
   for i in range(3):
    difference=p[i]-q[i]
    sgn_min[i]=min(sgn_min[i],difference)
    sgn_max[i]=max(sgn_max[i],difference)
    absmax[i]=max(absmax[i],abs(difference))
   vertex_count+=1
    # Each coordinate is monotone in own mass and reverse-monotone in
    # all other masses; extrema are at these 8 mass-box vertices.
 assert vertex_count==32
 for n in range(3):
  x=cert['three_terminal_cardinality_events']['N2_live_'+str(n)]
  assert sgn_min[n]==Q(x['true_minus_ideal_q2_signed_lower_exact'])
  assert sgn_max[n]==Q(x['true_minus_ideal_q2_signed_upper_exact'])
  assert absmax[n]==Q(x['continuous_vs_ideal_q2_absolute_error_upper_exact'])
 assert max(absmax)==Q(cert['three_category_total_variation_error_upper_exact'])
 assert Q(cert['at_least_one_alive']['continuous_minus_ideal_q2_error_upper_exact'])==absmax[0]
 # Independently reconstruct evidence error from D11 and D12 source budgets.
 z_src=_exact_float(src['joint_T2_event_density_binary64'])
 ze=Q(d11['source_actual_binary64_evidence_vs_ideal_fixed_W_absolute_error_upper_exact'])+Q(d12['two_epoch_W_node_evidence_and_terminal_event_numerator_absolute_error_upper_exact'])
 z_lower=sum(row[0] for row in boxes)
 z_upper=sum(row[1] for row in boxes)
 zmax=max(abs(z_lower-z_src-ze),abs(z_upper-z_src+ze))
 assert zmax==Q(cert['continuous_vs_ideal_q2_evidence_density_absolute_error_upper_exact'])
 assert cert['mandatory_abstention'] is True and cert['general_continuous_W_to_finite_q2_nonlinear_or_trajectory_posterior_certified'] is False
 return {'schema':'FFBBP_D22_INDEPENDENT_FRACTION_VERTEX_PROOF_V1',
   'claim':'SOFT_ONLY','decision':'ABSTAIN','mandatory_abstention':True,
   'history_classes_recounted':len(HIST),'grouped_mass_box_vertices':8,
   'joint_error_endpoint_combinations':4,'total_checked_vertices':vertex_count,
   'exact_q2_source_values_as_binary_rationals':[str(t) for t in s],
   'exact_continuous_minus_q2_signed_lower_by_count':[str(t) for t in sgn_min],
   'exact_continuous_minus_q2_signed_upper_by_count':[str(t) for t in sgn_max],
   'exact_vertex_max_abs_by_count':[str(t) for t in absmax],
   'exact_cardinality_tv_upper':str(max(absmax)),
   'exact_evidence_density_error_upper':str(zmax),
   'mathematical_certificate_sha256':_sha(certificate_path),
   'source_free_from_D22_implementation':True,
   'continuous_vs_q2_generic_field_group_trajectory_error_certified':False}

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--certificate',required=True);ap.add_argument('--out',required=True)
 a=ap.parse_args();r=check(a.root,a.certificate)
 p=Path(a.out);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 print('D22 independent 32-vertex exact Fraction PASS; cardinality TV upper',float(Q(r['exact_cardinality_tv_upper'])))
