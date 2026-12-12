"""Freeze D5 exact-real scoped observation posterior bounds, never numerical q2 error."""
from pathlib import Path
from fractions import Fraction as F
import json
from ffbbp.common import digest
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile, SelectedGaussianEpoch
from ffbbp.e7_e3g_d5_envelopes import sharpened_zero_birth_posterior_envelope

r=Path(__file__).resolve().parents[1]
records={}
for label,pth,report in [
    ('ZERO_RETURN',r/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json',
                   r/'evidence/e7_e3g_d4_research/SOURCE_T2_Q2.json'),
    ('ONE_MARK',r/'evidence/e7_e3g_d4_research/SCENARIO_T2_Q2_ONE_MARK_SYNTHETIC.json',
                 r/'evidence/e7_e3g_d4_research/SOURCE_T2_Q2_MARKED.json'),
]:
    s=json.loads(pth.read_text());m=GaussianGroupBridgeModel.from_dict(s['model'])
    e=tuple(SelectedGaussianEpoch.from_dict(v) for v in s['epochs'])
    p=SelectedGaussianProfile.from_dict(s['profile'])
    v=sharpened_zero_birth_posterior_envelope(m,e,p)
    num=q2=json.loads(report.read_text())['numeric_T2']['joint_T2_event_density_binary64']
    assert F(v['zero_birth_joint_numerator_lower_exact'])<F.from_float(q2)<F(v['all_world_evidence_upper_exact'])
    # Analytic theorem is independent of this float sanity comparison.
    v['comparison_with_frozen_q2_binary64_approximant_only_not_a_proof']=q2
    records[label]=v
out={'schema':'FFBBP_E7_E3G_D5_EXACT_SOURCE_REAL_ZERO_BIRTH_POSTERIOR_FROZEN_V1',
    'claim':'SOFT_ONLY','decision':'ABSTAIN','records':records,
    'source_reference_version':'2.0.0.post2.dev39',
    'parent_D4_research_release_untouched':True,
    'formal_source_float_q2_error_all_arcs':False,
    'formal_continuous_W_vs_q2_conditional_posterior_gap':False,
    'physical_causal_inference':False}
path=r/'evidence/e7_e3g_d5_research/FROZEN_D5_SOURCE_BOUNDS.json'
path.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print('D5 frozen exact-real bounds')
for k,v in records.items(): print(k,'evidence_U',v['all_world_evidence_upper_display'],
    'posterior_zero_birth_L',v['zero_birth_two_epoch_posterior_lower_display'])
