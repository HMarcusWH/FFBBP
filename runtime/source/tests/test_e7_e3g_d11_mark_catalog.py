"""D11 scoped complete Gaussian/Poisson likelihood error certificates."""
import json, copy
from pathlib import Path
from fractions import Fraction as F
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d11_mark_catalog import (_validate_index,world_emission_signature,
    recursive_tuple,merge_shards,SCHEMA_MERGED,ARCS)
from ffbbp.e7_e3g_d11_mark_posterior_composition import compose
from ffbbp.e7_e3g_d4_two_epoch_reference import fixed_world_any_epoch_binary64_subcertificate
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch,SelectedGaussianProfile,selected_epoch_likelihood

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence/e7_e3g_d11_research'
D10=ROOT/'evidence/e7_e3g_d10_research'

def _r(name):return json.loads((E/name).read_text())

def _source():
 s=json.loads((ROOT/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
 return (GaussianGroupBridgeModel.from_dict(s['model']),
         SelectedGaussianProfile.from_dict(s['profile']),
         tuple(SelectedGaussianEpoch.from_dict(x) for x in s['epochs']))

def _parts():return [_r(p.name) for p in sorted(E.glob('D11_MARK_E*.json'))]

@pytest.fixture(scope='module')
def i():return _r('D11_ALL_EMISSIONS_INDEX.json')

@pytest.fixture(scope='module')
def merged(i):return merge_shards(i,_parts())


def test_source_index_complete(i):
 _validate_index(i)
 assert i['parents']==1058 and i['arcs']==ARCS
 assert i['signature_counts']==[306,6642]
 assert i['source_order_counts']==[546,10914]
 assert i['complete_all_emission_support'] is True


def test_all_likelihoods_finite_certified(merged):
 assert merged['all_source_emission_signatures_covered'] is True
 assert merged['canonical_count_per_epoch']==[306,6642]
 assert merged['binary64_order_signature_count_per_epoch']==[546,10914]
 assert all(0<=F(v)<F(1,10**12) for v in merged['maximum_source_likelihood_absolute_error_exact_per_epoch'])
 assert merged['full_source_posterior_certified'] is False


def test_ordered_aliases_checked(i):
 m,p,epochs=_source()
 for epoch in (0,1):
  item=next(rec for rec in i['entries'][epoch] if len(rec['source_order_representative_worlds'])>1)
  w0,w1=(recursive_tuple(w) for w in item['source_order_representative_worlds'][:2])
  assert world_emission_signature(w0,True)==world_emission_signature(w1,True)
  assert world_emission_signature(w0,False)!=world_emission_signature(w1,False)
  reference=fixed_world_any_epoch_binary64_subcertificate(m,epochs[epoch],p,w0)
  lo,hi=F(reference['true_fixed_binary_W_density_lower_exact']),F(reference['true_fixed_binary_W_density_upper_exact'])
  for w in (w0,w1):
   v=F.from_float(selected_epoch_likelihood(m,w,epochs[epoch],p,'A'))
   assert max(abs(v-lo),abs(v-hi))<F(1,10**11)


def test_rejects_index_mutation(i):
 q=copy.deepcopy(i);q['arcs']-=1
 with pytest.raises(Refusal):_validate_index(q)
 q=copy.deepcopy(i);q['entries'][1][1]['source_order_representative_worlds'][0][0][0]=999
 with pytest.raises(Refusal):_validate_index(q)


def test_missing_or_overlapping_shard_refused(i):
 q=_parts(); assert len(q)>=8
 with pytest.raises(Refusal):merge_shards(i,q[1:])
 with pytest.raises(Refusal):merge_shards(i,q+[q[0]])


def test_invalid_claim_promotions_refused(i):
 q=_parts();x=copy.deepcopy(q[0]);x['continuous_W_bias_certified']=True;q[0]=x
 with pytest.raises(Refusal):merge_shards(i,q)


def test_d11_composes_but_does_not_certify_actual_source(merged):
 first=json.loads((D10/'D10_FIRST_EPOCH_ALL_1058_CERTIFICATE.json').read_text())
 d10=json.loads((D10/'D10_TRANSITION_ONLY_SECOND_MARK.json').read_text())
 c=compose(merged,first,d10)
 assert c['complete_q2_T2_mark_signature_coverage'] is True
 assert 0<F(c['combined_terminal_event_posterior_difference_upper_exact'])<F(1,10**8)
 assert c['actual_source_math_fsum_and_multiply_accumulation_certified'] is False
 assert c['full_source_numeric_posterior_certified'] is False


def test_d11_rejects_cropped_emissions(merged):
 first=json.loads((D10/'D10_FIRST_EPOCH_ALL_1058_CERTIFICATE.json').read_text())
 d10=json.loads((D10/'D10_TRANSITION_ONLY_SECOND_MARK.json').read_text())
 q=dict(merged);q['binary64_order_signature_count_per_epoch']=[546,10913]
 with pytest.raises(Refusal):compose(q,first,d10)


def test_d11_rejects_wrong_observation(merged):
 first=json.loads((D10/'D10_FIRST_EPOCH_ALL_1058_CERTIFICATE.json').read_text())
 d10=json.loads((D10/'D10_TRANSITION_ONLY_SECOND_MARK.json').read_text())
 q=dict(d10);q['observations_sha256']='0'*64
 with pytest.raises(Refusal):compose(merged,first,q)


def test_frozen_artifact_hashes_complete():
 import hashlib
 r=_r('D11_FROZEN_CONTENT_HASHES.json')
 for name,info in r['files'].items():
  raw=(E/name).read_bytes()
  assert len(raw)==info['bytes']
  assert hashlib.sha256(raw).hexdigest()==info['sha256']
 assert 'D11_UNMODIFIED_SOURCE_D4_SECOND_MARK.json' in r['files']
 assert 'D11_REPORTED_CATEGORICAL_FIXED_W_CERTIFICATE.json' in r['files']


def test_source_free_witness_scope_and_count():
 r=_r('D11_INDEPENDENT_105DIGIT_WITNESSES.json')
 assert r['ffbbp_runtime_imported'] is False
 assert r['witnesses_checked']==14
 assert r['all_witnesses_inside_mathematical_intervals'] is True
 assert r['physical_source_authenticity_or_full_q2_reference_proved'] is False
