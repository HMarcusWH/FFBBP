"""Independent D24I 2^10 history-corner and numerical-budget recomposition.
No import of the official D24I composer, no family-level alias reuse.
"""
from __future__ import annotations
import argparse,itertools,json,hashlib
from fractions import Fraction as R
from pathlib import Path

def inspect(cert, original):
 rec=json.loads(Path(cert).read_text());old=json.loads(Path(original).read_text())
 if rec['schema']!='FFBBP_D24I_SOURCE_BOUND_CONTINUOUS_BETA_TERMINAL_CARDINALITY_V1' or rec['claim']!='SOFT_ONLY' or rec['mandatory_abstention'] is not True:raise ValueError('D24I invalid scope')
 rows=rec['all_histories'];oldrows=old['refined_strata']
 if len(rows)!=10 or set(rows)!=set(oldrows):raise ValueError('ten exhaustive histories violated')
 ks=sorted(rows);lv=[];uv=[];co=[]
 for k in ks:
  r=rows[k];a=R(r['lower_exact']);b=R(r['upper_exact'])
  if not R(oldrows[k]['lower_exact'])<=a<=b<=R(oldrows[k]['upper_exact']):raise ValueError('not nested')
  if r['count'] not in (0,1,2):raise ValueError('illegal count')
  lv.append(a);uv.append(b);co.append(r['count'])
 qs=[R(rec['terminal_probabilities'][str(i)]['q2_exact']) for i in range(3)]
 eps0=R(rec['terminal_probabilities']['0']['D12_allowance_exact']);eps1=R(rec['terminal_probabilities']['1']['D12_allowance_exact']);eps2=R(rec['terminal_probabilities']['2']['D12_allowance_exact'])
 if sum(qs,R())!=1 or eps1!=2*eps0 or eps2!=eps0:raise ValueError('numeric allowance mismatch')
 minp=[R(1)]*3;maxp=[R(0)]*3;best=R(0);tested=0
 for select in itertools.product((0,1), repeat=10):
  masses=[uv[i] if select[i] else lv[i] for i in range(10)]
  z=sum(masses,R())
  if z<=0:raise ValueError('nonpositive evidence at corner')
  probs=[sum((masses[i] for i in range(10) if co[i]==k),R())/z for k in range(3)]
  for k in range(3):minp[k]=min(minp[k],probs[k]);maxp[k]=max(maxp[k],probs[k])
  for e0,e2 in itertools.product((-1,1),repeat=2):
   q0=qs[0]+e0*eps0;q2=qs[2]+e2*eps2;q1=R(1)-q0-q2
   if min(q0,q1,q2)<0:raise ValueError('numeric corner non-probability')
   tv=max(abs(probs[0]-q0),abs(probs[1]-q1),abs(probs[2]-q2))
   best=max(best,tv);tested+=1
 if tested!=4096:raise ValueError('invalid exhaustive corners')
 for k in range(3):
  p=rec['terminal_probabilities'][str(k)]
  if minp[k]!=R(p['posterior_lower_exact']) or maxp[k]!=R(p['posterior_upper_exact']):raise ValueError('independent 1024 history-corner mismatch')
 if best!=R(rec['D24I_tv_upper_exact']):raise ValueError('independent TV/numeric-corner mismatch')
 return {'schema':'FFBBP_D24I_INDEPENDENT_1024_CORNER_RECOMPOSITION_V1','source':'independent_exact_fraction_ten_history_corners',
 'history_corners_tested':1024,'joint_with_D12_numeric_vertices_tested':tested,
 'D12_q2_allowance_applied':True,
 'TV_upper_exact':str(best),'TV_upper_display':float(best),
 'category_envelopes_exact':{str(k):[str(minp[k]),str(maxp[k])] for k in range(3)},
 'matches_canonical_composer_exactly':True,'preserves_negative_claims':True,
 'claim':'SOFT_ONLY','mandatory_abstention':True}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--certificate',required=True);a.add_argument('--parent',required=True);a.add_argument('--out',required=True);x=a.parse_args()
 z=inspect(x.certificate,x.parent);p=Path(x.out)
 if p.exists():raise ValueError('overwrite refusal')
 p.write_text(json.dumps(z,sort_keys=True,indent=2)+'\n');print('PASS independent',z['TV_upper_display'],hashlib.sha256(p.read_bytes()).hexdigest())
