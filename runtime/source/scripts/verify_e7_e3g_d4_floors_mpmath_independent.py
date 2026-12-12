"""Independent 105-digit no-birth denominator witness source-free check.

Loads a *source-free* fixed Janossy mpmath evaluator with runpy. Reads the raw
model and observation data, does not import any ffbbp library or optimized G
transition. Does not claim that mpmath numerics constitute a proof.
"""
import json, runpy
from pathlib import Path
import mpmath as mp
from fractions import Fraction as F

r=Path(__file__).resolve().parents[1]
mp.mp.dps=105
# This independent file uses no FFBBP imports. Executed verifier does its own
# 12 source-free fixed-world tests and writes a diagnostic first.
ns=runpy.run_path(str(r/'scripts/verify_e7_e3g_d4_mpmath_independent.py'))
raw=json.loads((r/'evidence/e7_e3g_d4_research/FIXED_WORLD_SOURCE_WITNESSES.json').read_text())
floors=json.loads((r/'evidence/e7_e3g_d4_research/TWO_EPOCH_RATIONAL_DENOMINATOR_FLOORS.json').read_text())
M=ns['M'];J=ns['janossy']
model=raw['model'];p=raw['profile'];empty=[[0,0,[],[]],[]]
b=model['group']['base']
lam=M(b['birth_rate']); gamma=M(b['population_coupling'])
p0=1/(1+lam+lam**2*mp.exp(gamma)/2)
results={}
for label,tag in [('ORIGINAL_ZERO_RETURN','EMPTY_MARK_RECORD'),('ONE_GAUSSIAN_MARK','ONE_MARK_RECORD')]:
 rows=raw['witnesses']
 ep0=next(w['selected_epoch'] for w in rows if w['scenario_label']==tag and w['epoch']==0)
 ep1=next(w['selected_epoch'] for w in rows if w['scenario_label']==tag and w['epoch']==1)
 exact=p0*p0*J(model,p,ep0,empty)*J(model,p,ep1,empty)
 lower=F(floors['records'][label]['source_empty_birth_history_floor']['joint_evidence_density_lower_exact'])
 l=mp.mpf(lower.numerator)/lower.denominator
 if not (0<l<=exact):raise RuntimeError(f'no-birth exact-rational denominator bound failed: {label}')
 if not (exact<float(floors['records'][label]['observed_numeric_q2_evidence_not_certified'])):
  raise RuntimeError('witness fraction may not exceed source numeric total q2')
 results[label]={'independent_high_precision_empty_path_janossy':mp.nstr(exact,42),
    'claimed_rational_lower_below_independent':True,
    'relative_gap_percent_approx':float((exact-l)/exact*100)}
out={'schema':'FFBBP_E7_E3G_D4_INDEPENDENT_EMPTY_HISTORY_DENOMINATOR_AUDIT_V1',
 'claim':'SOFT_ONLY','decision':'ABSTAIN','results':results,
 'not_independent_physical_source_verification':True,
 'unrounded_B016_no_birth_probability_derived_without_ffbbp':mp.nstr(p0,45)}
(r/'evidence/e7_e3g_d4_research/INDEPENDENT_EMPTY_PATH_105DIGIT.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print('PASS independent high precision empty-path T2 witness',len(results),'scenarios')
