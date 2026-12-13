"""D21 pinned mixed-birth history math, disjoint-exhaustive partition and refusal."""
from pathlib import Path
import copy,json
from itertools import product
from fractions import Fraction as Q
import pytest
from ffbbp.common import Refusal
from ffbbp.continuous_influence import _base_stub
from ffbbp.e7_e3g_d21_mixed_births import (_mixed_population,_mixed_group_row,
 _mixed_pair_spatial,_replacement_second_mixture,certify_mixed_births,SCHEMA)
from ffbbp.e7_e3g_d14_adaptive_stratum import _w_response
from scripts.e7_e3g_d16_freeze import load
from scripts.e7_e3g_d21_partition import compute as partition,SCHEMA as PARTITION_SCHEMA
from scripts.e7_e3g_d21_source_q2 import compute as source_diag
from scripts.e7_e3g_d21_independent_witnesses import compute as witnesses

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'evidence/e7_e3g_d21_research'
def read(name):return json.loads((DIR/name).read_text())

@pytest.mark.parametrize('grid,radius,name',[(1,None,'D21_MIXED_G1.json'),
  (2,None,'D21_MIXED_G2.json'),(2,Q(2,5),'D21_MIXED_G2_MOMENTS.json')])
def test_complete_stage_frozen(grid,radius,name):
 d=read(name)
 assert d['schema']==SCHEMA and d['claim']=='SOFT_ONLY' and d['mandatory_abstention']
 assert d['replacement_complete'] and d['survive_plus_newborn_complete']
 assert d['initial_parent_Beta_cells']==grid**2 and d['initial_newborn_Beta_cells']==grid**2
 assert d['exact_Beta_parent_mass']=='1' and d['exact_Beta_newborn_mass']=='1'
 assert d['conditional_moment_radius_exact']==(str(radius) if radius is not None else None)
 assert Q(d['replacement_density_lower_exact'])>0 and Q(d['survive_plus_newborn_density_lower_exact'])>0
 assert not d['full_continuous_W_posterior_error_certified']


def test_recompute_q1_birth_grids_deterministically():
 m,p,e=load(ROOT)
 assert certify_mixed_births(m,p,e)==read('D21_MIXED_G1.json')

@pytest.mark.parametrize('site',(0,1))
def test_complete_joint_population_gibbs_normalization_source_parity(site):
 m,p,e=load(ROOT);b=m.group.base;weight=Q.from_float(b.survival_by_site[site]);lam=Q.from_float(b.birth_rate)
 z=_mixed_population(weight,lam,Q.from_float(b.population_coupling))
 assert sum(v[0] for v in z.values())<=1<=sum(v[1] for v in z.values())
 old=(0,1,((0,site,(.35,.55)),),((0,),))
 src={('survive' if s else 'die')+('_newborn' if k else '_no_birth'):v
      for s,k,v in b.population_kernel(_base_stub(m.group,old))}
 assert len(src)==4
 for k,interval in z.items():
  assert abs(Q.from_float(src[k])-(interval[0]+interval[1])/2)<Q(1,10**12)


def test_source_group_event_full_support_and_mass():
 m,p,e=load(ROOT);d=_mixed_group_row(m)
 assert sum(d.values(),Q(0))==1
 assert set(d)=={('STAY',((0,),(1,))),('MERGE',((0,1),))}

@pytest.mark.parametrize('site,field,together',list(product((0,1),repeat=3)))
def test_second_mixed_spatial_row_source_parity(site,field,together):
 m,p,e=load(ROOT)
 old=(Q(2,7),Q(4,9));new=(Q(3,5),Q(7,8))
 r0=_w_response(m,field,old[0],old[0],old[1],old[1])
 r1=_w_response(m,field,new[0],new[0],new[1],new[1])
 z=_mixed_pair_spatial(m,site,field,together,r0,r1)
 assert sum(t[0] for t in z)<=1<=sum(t[1] for t in z)
 core=(0,1,((0,site,(float(old[0]),float(old[1]))),),((0,),))
 groups=((0,1),) if together else ((0,),(1,))
 src=dict(m.group.spatial_kernel(core,(0,1),groups,field,((float(old[0]),float(old[1])),(float(new[0]),float(new[1])))))
 for idx,coords in enumerate(product((0,1),repeat=2)):
  assert abs(Q.from_float(src[coords])-(z[idx][0]+z[idx][1])/2)<Q(1,10**12)


def test_source_q2_frozen_and_enclosed_only_as_diagnostic():
 d=read('D21_SOURCE_Q2.json');stage=read('D21_MIXED_G2_MOMENTS.json')
 assert d['first_singleton_q2_states']==32
 assert d['complete_mixed_source_paths']=={'replacement':1024,'survive_newborn':32768}
 assert Q(stage['replacement_density_lower_exact'])<Q.from_float(d['replacement_q2_source_binary64'])<Q(stage['replacement_density_upper_exact'])
 assert Q(stage['survive_plus_newborn_density_lower_exact'])<Q.from_float(d['survive_newborn_q2_source_binary64'])<Q(stage['survive_plus_newborn_density_upper_exact'])
 assert d['not_a_continuous_W_quadrature_or_posterior_certificate'] is True


def test_independent_source_free_witnesses():
 d=read('D21_INDEPENDENT_110DIGIT_WITNESSES.json')
 assert len(d['witnesses'])==4 and len(d['population_witnesses'])==4
 assert all(x['contained'] for x in d['witnesses']+d['population_witnesses'])
 assert d['not_an_independent_proof_of_the_full_interval_or_posterior'] is True


def test_exhaustive_partition_exact_fraction_and_terminal_probs():
 d=partition(ROOT);f=read('D21_COMPLETE_PARTITION.json')
 assert d==f and d['schema']==PARTITION_SCHEMA
 assert d['complete_structural_history_partition_proven'] is True
 tab=d['ten_exhaustive_disjoint_structural_classes']
 assert len(tab)==10 and sorted(x['live'] for x in tab.values())==[0,0,0,1,1,1,1,2,2,2]
 lo=sum(Q(x['lower_exact']) for x in tab.values())
 hi=sum(Q(x['upper_exact']) for x in tab.values())
 assert (lo,hi)==(Q(d['full_evidence_density_lower_exact']),Q(d['full_evidence_density_upper_exact']))
 for n in (0,1,2):
  numlo=sum(Q(x['lower_exact']) for x in tab.values() if x['live']==n)
  numhi=sum(Q(x['upper_exact']) for x in tab.values() if x['live']==n)
  otherlo=sum(Q(x['lower_exact']) for x in tab.values() if x['live']!=n)
  otherhi=sum(Q(x['upper_exact']) for x in tab.values() if x['live']!=n)
  ans=d['event_posteriors_conditional_on_exact_continuous_W_model'][f'N2_live_{n}']
  assert Q(ans['lower_exact'])==numlo/(numlo+otherhi)
  assert Q(ans['upper_exact'])==numhi/(numhi+otherlo)
 assert d['finite_q2_source_output_error_from_continuous_W_certified'] is False
 assert d['full_posterior_distribution_or_q2_bias_certified'] is False


def test_d11_finite_q2_posterior_sits_inside_not_certified():
 d=read('D21_COMPLETE_PARTITION.json')
 source=json.loads((ROOT/'evidence/e7_e3g_d11_research/D11_UNMODIFIED_SOURCE_D4_SECOND_MARK.json').read_text())
 for n,value in [(0,1-source['posterior_live_binary64']),
                 (2,source['posterior_two_binary64'])]:
  x=d['event_posteriors_conditional_on_exact_continuous_W_model'][f'N2_live_{n}']
  assert x['lower_display']<value<x['upper_display']
 assert d['full_posterior_distribution_or_q2_bias_certified'] is False


def test_source_mutation_and_bad_contract_refused():
 m,p,e=load(ROOT)
 x=m.to_dict();x['group']['base']['birth_rate']=0.4
 from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
 changed=GaussianGroupBridgeModel.from_dict(x)
 with pytest.raises(Refusal):certify_mixed_births(changed,p,e)
 with pytest.raises(Refusal):certify_mixed_births(m,p,e,parent_grid=100)
 with pytest.raises(Refusal):certify_mixed_births(m,p,e,moment_radius=Q(2,7))
 with pytest.raises(Refusal):certify_mixed_births(m,p,e,certify_replacement=False,certify_survive_newborn=False)


def test_certified_partial_coverage_remains_explicitly_partial():
 d=read('D21_COMPLETE_PARTITION.json')
 assert d['complete_structural_history_partition_proven']
 assert d['decision']=='ABSTAIN_GLOBAL_Q2_BIAS_AND_NUMERIC_POSTERIOR_QUALIFICATION_OPEN'
 assert not d['external_physical_or_operational_claim_allowed']
 assert d['mandatory_abstention']


def test_source_q2_ten_class_evidence_identity_independently_recomputed():
 from scripts.e7_e3g_d21_independent_q2_partition import compute
 z=compute(ROOT)
 assert z==read('D21_SOURCE_Q2_STRUCTURAL_SUM.json')
 assert z['whole_frozen_q2_source_inference_structural_paths_accounted_for'] is True
 assert z['absolute_binary64_sum_difference']==0.0
 assert z['original_q2_transition_arcs']==1153156
 assert z['does_not_certify_continuous_W_vs_q2_error']
