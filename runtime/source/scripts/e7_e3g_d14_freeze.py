"""Deterministic frozen D14 partial-history mathematical outputs.

No hidden truth/oracle data, no production posterior. Fraction enclosures only.
"""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from fractions import Fraction as Q
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d14_adaptive_stratum import (
 source_pinned_adaptive_stratum,source_pinned_one_birth_extinct_interval)


def emit(path,obj):
 path.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n')

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--out',required=True);ap.add_argument('--reuse-existing',action='store_true')
 a=ap.parse_args();root=Path(a.root).resolve();out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
 sfile=root/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json'
 if not sfile.is_file():raise SystemExit('source science scenario absent')
 s=json.loads(sfile.read_text())
 m=GaussianGroupBridgeModel.from_dict(s['model']);p=SelectedGaussianProfile.from_dict(s['profile']);es=tuple(SelectedGaussianEpoch.from_dict(e) for e in s['epochs'])
 arts=[];rows=[]
 for n in (1,4,16,64):
  fn=out/f'D14_ADAPTIVE_LEAVES_{n}.json'
  if a.reuse_existing:
   r=json.loads(fn.read_text())
  else:
   r=source_pinned_adaptive_stratum(m,p,es,n);emit(fn,r)
  if (r.get('schema')!='FFBBP_D14_SOURCE_PINNED_ADAPTIVE_ONE_BIRTH_THEN_EXTINCT_T2_JANOSSY_V1' or r.get('adaptive_leaf_budget')!=n or r.get('model_sha256')!=m.model_digest):raise RuntimeError('frozen budget output source or mode mismatch')
  arts.append(fn)
  rows.append(r)
 fn=out/'D14_UNIFORM_GRID_8.json'
 if not a.reuse_existing:emit(fn,source_pinned_one_birth_extinct_interval(m,p,es,8))
 if json.loads(fn.read_text()).get('cells_per_axis')!=8:raise RuntimeError('uniform grid lock mismatch')
 arts.append(fn)
 fn=out/'D14_INDEPENDENT_NUMERIC.json'
 if not a.reuse_existing:
  subprocess.run([sys.executable,str(root/'scripts/e7_e3g_d14_independent_numeric.py'),
   '--scenario',str(sfile),'--out',str(fn)],cwd=str(root),check=True)
 arts.append(fn)
 diag=json.loads(fn.read_text())
 final=rows[-1]
 low=Q(final['continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_lower_exact'])
 high=Q(final['continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_upper_exact'])
 qlo=Q(final['ideal_finite_q2_same_history_density_lower_exact'])
 qhi=Q(final['ideal_finite_q2_same_history_density_upper_exact'])
 if not(low<=Q.from_float(diag['independent_continuous_Gauss_Jacobi_quadrature_diagnostics']['32'])<=high):
  raise RuntimeError('high-order independent diagnostic outside certified continuous stratum interval')
 if abs(Q.from_float(diag['q2_source_one_birth_extinct_density_binary64'])-qlo)>Q(1,10**12):
  raise RuntimeError('source q2 numerical stratum deviates from ideal q2 beyond diagnostic tolerance')
 if not all(Q(r1['enclosure_width_exact'])>Q(r2['enclosure_width_exact']) for r1,r2 in zip(rows,rows[1:])):
  raise RuntimeError('adaptive source cell budgets failed to tighten the selected bound')
 if not final['mandatory_abstention'] or final['complete_evidence_error_or_conditional_posterior_certified']:
  raise RuntimeError('D14 science guard removed')
 fn=out/'D14_SCIENTIFIC_STATUS.json'
 emit(fn,{'schema':'FFBBP_D14_SCIENTIFIC_STATUS_V1','claim':'SOFT_ONLY','decision':'ABSTAIN',
      'model_sha256':m.model_digest,'parent_stage':'D13',
      'partial_history_stratum':'exactly one birth at t0; extinction and zero birth at t1',
      'adaptive_budgets':[1,4,16,64],
      'final_64_leaf_stratum_lower_exact':str(low),'final_64_leaf_stratum_upper_exact':str(high),
      'final_64_leaf_q2_stratum_error_bound_exact':final['continuous_vs_ideal_q2_one_history_absolute_error_upper_exact'],
      'improved_full_record_evidence_lower_exact':final['improved_global_evidence_lower_from_TWO_DISJOINT_HISTORIES_exact'],
      'full_source_exact_continuous_W_evidence_or_posterior_certified':False,
      'all_other_physical_histories_covered':False,
      'source_binary64_posterior_certified':False,
      'external_physical_source_validation':False,
      'independent_num_check_is_proof':False})
 arts.append(fn)
 manifest={'schema':'FFBBP_D14_FROZEN_DIGESTS_V1','claim':'SOFT_ONLY',
           'sha256_by_name':{z.name:sha(z) for z in sorted(arts)},
           'all_other_histories_or_posterior_certified':False}
 emit(out/'D14_FROZEN_CONTENT_HASHES.json',manifest)
 print('PASS D14 frozen mathematical evidence:',len(arts),'outputs + manifest; q2 stratum error upper',float(Q(final['continuous_vs_ideal_q2_one_history_absolute_error_upper_exact'])))
if __name__=='__main__':main()
