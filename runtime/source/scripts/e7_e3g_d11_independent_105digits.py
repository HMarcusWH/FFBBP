"""Source-free 105-digit Janossy reference using inherited standalone D7 formulas.

No ffbbp imports. Inputs carry only explicit source model, conditional world,
physical observation sidecar and pre-existing exact rational enclosures.
"""
import sys,json,importlib.util,argparse
from pathlib import Path
from fractions import Fraction as F
import mpmath as mp
mp.mp.dps=105
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('source_free_d7',ROOT/'e7_e3g_d7_high_precision_independent.py')
d7=importlib.util.module_from_spec(spec);spec.loader.exec_module(d7)

def readfrac(s):
 x=F(s);return mp.mpf(x.numerator)/mp.mpf(x.denominator)

def run(bundle):
 results=[]
 for i,item in enumerate(bundle['witnesses']):
  world=item['world'];ep=bundle['epochs'][item['epoch']]
  ideal=d7.source_janossy(bundle['model'],bundle['profile'],ep,world)
  lo,hi=map(readfrac,item['certified_ideal_interval'])
  source=d7.M(item['source_binary64'])
  err=readfrac(item['certified_source_abs_error_upper_exact'])
  if not (lo<=ideal<=hi and abs(source-ideal)<=err):
   raise AssertionError(f'D11 independent reference failed witness {i}')
  results.append({'epoch':item['epoch'],'support_index':item['support_index'],
     'true_mathematical_janossy_40digits':mp.nstr(ideal,40),'within_exact_rational_bounds':True})
 return {'schema':'FFBBP_D11_INDEPENDENT_SOURCE_FREE_105_DIGIT_MARK_REFERENCE_V1',
     'claim':'SOFT_ONLY','decision':'ABSTAIN',
     'witnesses_checked':len(results),'ffbbp_runtime_imported':False,
     'all_witnesses_inside_mathematical_intervals':True,
     'physical_source_authenticity_or_full_q2_reference_proved':False,
     'witnesses':results}

def main():
 p=argparse.ArgumentParser();p.add_argument('--bundle',required=True);p.add_argument('--out',required=True);a=p.parse_args()
 j=json.loads(Path(a.bundle).read_text());x=run(j)
 Path(a.out).write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
 print('PASS source-free',x['witnesses_checked'])
if __name__=='__main__':main()
