"""Fail-closed D24BT original native-factor instruction owner inventory.

Lists potential nontrivial float/library sites directly from source AST. This
is an audit index, not a proof of their error, precision or call coverage.
"""
from __future__ import annotations
import ast,json,hashlib,argparse
from pathlib import Path
OWNERS=('ffbbp/variable_group.py','ffbbp/continuous_influence.py',
        'ffbbp/gaussian_group_bridge.py','ffbbp/b017_build3_source_bounds.py')
TARGETS={'log','log1p','lgamma','exp','expm1','sqrt','softmax','sum','fsum','cholesky',
         'inv','slogdet','det','beta','betainc','betaincinv','ppf','cdf','logpdf'}

def ident(node):
 if isinstance(node,ast.Name):return node.id
 if isinstance(node,ast.Attribute):
  p=ident(node.value);return (p+'.' if p else '')+node.attr
 return None

def inspect(root:Path):
 root=Path(root);records=[]
 for rel in OWNERS:
  p=root/rel
  if not p.is_file() or p.is_symlink():raise ValueError('original numerical source owner unavailable')
  content=p.read_bytes();tree=ast.parse(content,filename=rel)
  calls=[]
  for n in ast.walk(tree):
   if isinstance(n,ast.Call):
    k=ident(n.func)
    if k and k.split('.')[-1] in TARGETS:
     calls.append({'callee':k,'line':n.lineno,'column':n.col_offset})
  calls.sort(key=lambda z:(z['line'],z['column'],z['callee']))
  records.append({'owner':rel,'sha256':hashlib.sha256(content).hexdigest(),
    'risk_call_sites':calls,'risk_call_count':len(calls),'calls_are_unproved_not_runtime_traces':True})
 if not any(c['callee'].endswith('lgamma') for d in records for c in d['risk_call_sites']):raise ValueError('expected native Beta gamma site vanished')
 return {'schema':'FFBBP_D24BT_NATIVE_NUMERICAL_OBLIGATION_INVENTORY_V1',
         'classification':'PRIVATE','claim':'SOFT_ONLY','source_owners':records,
         'selected_native_risk_call_sites':sum(d['risk_call_count'] for d in records),
         'all_source_paths_and_called_library_primitives_exhaustively_covered':False,
         'native_source_IEEE_libm_SciPy_uniform_rounding_certified':False,
         'native_complete_history_status':'NUMERIC_INCONCLUSIVE',
         'logical_note':'Static source AST calls. Not a call graph, runtime trace, proof of native rounding, or source-owner authentication.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 obj=inspect(a.source);a.output.parent.mkdir(parents=True,exist_ok=True)
 a.output.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
 print('AST_SOURCE_OWNERS',len(obj['source_owners']),'CANDIDATE_CALL_SITES',obj['selected_native_risk_call_sites'],'NATIVE_GATE',obj['native_complete_history_status'])
if __name__=='__main__':main()
