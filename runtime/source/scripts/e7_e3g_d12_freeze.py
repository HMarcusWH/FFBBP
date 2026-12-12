"""Freeze/replay D12 result, independent algebra and 108-digit Beta witnesses.

Every file is deterministically serialized; no wall clock or generated random seeds.
"""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from fractions import Fraction as F
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d12_w_node_posterior import compute_node_posterior_bound

SCHEMA='FFBBP_D12_LOCAL_FROZEN_SOURCE_SPEC_V1'
OUTFILES=('D12_NODE_AND_REPORTED_POSTERIOR_CERTIFICATE.json','D12_INDEPENDENT_SOURCE_FREE_ALGEBRA.json','D12_SOURCE_FREE_108DIGIT_BETA_WITNESSES.json','D12_EXACT_COMPARISON.json','D12_FROZEN_PROTOCOL.json')

def data(path):return json.loads(path.read_text())
def put(path,obj):path.write_text(json.dumps(obj,sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+'\n')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def execute(root,out):
    ev=root/'evidence';s=data(ev/'e7_e3g_d11_research/D11_105DIGIT_WITNESS_INPUT.json')
    d3=data(ev/'e7_e3g_d3_research/SOURCE_SURVIVOR_Q2.json')
    d11=data(ev/'e7_e3g_d11_research/D11_REPORTED_CATEGORICAL_FIXED_W_CERTIFICATE.json')
    m=GaussianGroupBridgeModel.from_dict(s['model']);p=SelectedGaussianProfile.from_dict(s['profile'])
    epochs=tuple(SelectedGaussianEpoch.from_dict(v) for v in s['epochs'])
    result=compute_node_posterior_bound(m,p,epochs,d3,d11)
    out.mkdir(parents=True,exist_ok=True)
    put(out/OUTFILES[0],result)
    scripts=root/'scripts'
    subprocess.run([sys.executable,str(scripts/'e7_e3g_d12_independent_algebra.py'),'--root',str(root),'--out',str(out/OUTFILES[1])],check=True)
    subprocess.run([sys.executable,str(scripts/'e7_e3g_d12_independent_100digit_beta.py'),'--root',str(root),'--out',str(out/OUTFILES[2])],check=True)
    independent=data(out/OUTFILES[1]);beta=data(out/OUTFILES[2]);proof=F(result['FOUR_reported_source_coordinate_vs_ideal_exact_Gauss_nodes_bound_exact'])
    comparisons={
      'delta':(result['two_epoch_W_node_evidence_and_terminal_event_numerator_absolute_error_upper_exact'],independent['delta_exact']),
      'ratio':(result['conditional_posterior_W_node_perturbation_error_upper_exact'],independent['ratio_exact']),
      'final':(result['FOUR_reported_source_coordinate_vs_ideal_exact_Gauss_nodes_bound_exact'],independent['final_exact']),
      'denominator':(result['unchanged_exact_real_zero_birth_evidence_lower_exact'],independent['floor_exact']),
      'C0':(result['per_epoch_Janossy_C_D'][0]['C_exact'],independent['stage_C_exact'][0]),
      'C1':(result['per_epoch_Janossy_C_D'][1]['C_exact'],independent['stage_C_exact'][1]),
      'D0':(result['per_epoch_Janossy_C_D'][0]['D_exact'],independent['stage_D_exact'][0]),
      'D1':(result['per_epoch_Janossy_C_D'][1]['D_exact'],independent['stage_D_exact'][1]),
    }
    if any(F(a)!=F(b) for a,b in comparisons.values()):
        raise Refusal('D12 independent exact Fraction composition disagreement')
    if beta['witnesses_passed']!=8 or beta['witnesses_total']!=8 or proof>=F(1,10**10):
        raise Refusal('D12 missing high precision Beta audit or a useful four-coordinate bound')
    put(out/OUTFILES[3],{'schema':'FFBBP_D12_INDEPENDENT_FRACTION_PARITY_V1',
      'claim':'SOFT_ONLY','all_eight_Fraction_quantities_equal':True,
      'source_free_108_digit_Beta_witnesses':8,
      'scope':'frozen two-epoch q2 second-mark synthetic observation only',
      'quantization_vs_continuous_W_bias_certified':False,
      'mathematical_quantile_rounding_evidence_uses_frozen_D3':True,
      'checks':{k:{'value_exact':str(F(a)),'same_fraction':True} for k,(a,b) in comparisons.items()},
      'decision':'ABSTAIN'})
    put(out/OUTFILES[4],{'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN',
      'evidence_source':'locally frozen synthetic model, no externally sourced sensor calibration',
      'parent_D9_sha256':'17910aff1231c568e82a9dd4e0859bdeb6c0e87aa3a066d7fcecce61d1187a74',
      'parent_D10_sha256':'074b8e43a818c683a3da8d301e7eba6b541b53327245d8576708d75c1504ab44',
      'parent_D11_sha256':'20ae3eef1356e11561e127252090cdc1326f95deeb8fc7586bdbe4353d3f3495',
      'model_sha256':result['model_sha256'],'profile_sha256':result['profile_sha256'],
      'observations_sha256':result['observations_sha256'],
      'D3_source_2_by_2_by_2_survivor_grid_locked':True,'D11_only_four_reported_categorical_scopes':True,
      'continuous_W_bias_and_physical_source_unqualified':True,
      'input_D3_file_SHA256':digest(ev/'e7_e3g_d3_research/SOURCE_SURVIVOR_Q2.json'),
      'input_D11_report_SHA256':digest(ev/'e7_e3g_d11_research/D11_REPORTED_CATEGORICAL_FIXED_W_CERTIFICATE.json'),
      'input_scenario_SHA256':digest(ev/'e7_e3g_d11_research/D11_105DIGIT_WITNESS_INPUT.json'),
      'previous_original_FFBBP_dev39_unchanged':True})
    hashes={name:digest(out/name) for name in OUTFILES}
    put(out/'D12_FROZEN_CONTENT_HASHES.json',{'schema':'FFBBP_D12_FROZEN_HASHES_V1','sha256_by_name':hashes,'claim':'SOFT_ONLY'})
    print('D12 freeze/replay PASS:',len(OUTFILES),'frozen records; final four-coordinate',float(proof))

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True);opts=a.parse_args();execute(Path(opts.root),Path(opts.out))
