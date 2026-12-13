"""Independent standard-library Fraction audit of frozen exhaustive T2 ledger.

This program does not import FFBBP, the D21 partition module, or numerical
libraries. It independently recomposes all ten entries and extrema of the
conditional cardinality event ratios from machine-readable rational strings.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction
import json

SCHEMA='FFBBP_D21_SOURCE_FREE_INDEPENDENT_FRACTION_PARTITION_AUDIT_V1'
CLASSES={
 '0_births_0_late':0,
 '0_births_1_late':1,
 '0_births_2_late':2,
 '1_births_extinct_no_late':0,
 '1_births_survive_no_late':1,
 '1_births_extinct_1_late':1,
 '1_births_survive_1_late':2,
 '2_births_extinct_no_late':0,
 '2_births_one_survive_no_late':1,
 '2_births_two_survive_no_late':2,
}

def compute(root):
 folder=Path(root)/'evidence/e7_e3g_d21_research'
 d=json.loads((folder/'D21_COMPLETE_PARTITION.json').read_text())
 tab=d['ten_exhaustive_disjoint_structural_classes']
 if set(tab)!=set(CLASSES) or d['claim']!='SOFT_ONLY' or not d['mandatory_abstention']:
  raise ValueError('D21 forged or incomplete source ledger')
 rows=[]
 for key,count in CLASSES.items():
  x=tab[key]
  if x['live']!=count:raise ValueError('D21 source birth/survival cardinality mismatch')
  lo,hi=Fraction(x['lower_exact']),Fraction(x['upper_exact'])
  if not 0<lo<=hi:raise ValueError('D21 invalid physical class likelihood bound')
  rows.append((count,lo,hi))
 lower=sum((x[1] for x in rows),Fraction(0));upper=sum((x[2] for x in rows),Fraction(0))
 if (lower,upper)!=(Fraction(d['full_evidence_density_lower_exact']),Fraction(d['full_evidence_density_upper_exact'])):
  raise ValueError('D21 global sum is wrong')
 ans={}
 for count in range(3):
  l=sum((x[1] for x in rows if x[0]==count),Fraction(0))
  h=sum((x[2] for x in rows if x[0]==count),Fraction(0))
  othersl=sum((x[1] for x in rows if x[0]!=count),Fraction(0))
  othersh=sum((x[2] for x in rows if x[0]!=count),Fraction(0))
  rlo=l/(l+othersh);rhi=h/(h+othersl)
  claimed=d['event_posteriors_conditional_on_exact_continuous_W_model'][f'N2_live_{count}']
  if (rlo,rhi)!=(Fraction(claimed['lower_exact']),Fraction(claimed['upper_exact'])):
   raise ValueError('D21 terminal cardinality interval is mis-composed')
  ans[str(count)]={'lower_exact':str(rlo),'upper_exact':str(rhi),'lower_display':float(rlo),'upper_display':float(rhi)}
 survive_lo=1-Fraction(d['event_posteriors_conditional_on_exact_continuous_W_model']['N2_live_0']['upper_exact'])
 survive_hi=1-Fraction(d['event_posteriors_conditional_on_exact_continuous_W_model']['N2_live_0']['lower_exact'])
 if (survive_lo,survive_hi)!=(Fraction(d['P_at_least_one_alive_lower_exact']),Fraction(d['P_at_least_one_alive_upper_exact'])):
  raise ValueError('D21 live/complement event inconsistency')
 return {'schema':SCHEMA,'claim':'SOFT_ONLY',
   'decision':'ABSTAIN_NO_GLOBAL_NUMERIC_QUADRATURE_OR_FULL_POSTERIOR_CERTIFICATE',
   'ten_nonoverlapping_histories_covered':len(rows),
   'full_evidence_lower_exact':str(lower),'full_evidence_upper_exact':str(upper),
   'terminal_cardinality_conditional_bounds':ans,
   'P_any_alive_lower_exact':str(survive_lo),'P_any_alive_upper_exact':str(survive_hi),
   'source_free_independent_arithmetic_only':True,
   'does_not_prove_individual_historical_integral_enclosures':True,
   'not_source_q2_or_physical_posterior_certification':True,'mandatory_abstention':True}

if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--out',required=True)
 z=ap.parse_args();r=compute(z.root)
 p=Path(z.out);p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 print('D21 independent Fraction PASS',r['ten_nonoverlapping_histories_covered'])
