"""Original source instruction owners for the bounded D24BN native math audit."""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
import ast,json,argparse
FILES=(
 'ffbbp/continuous_influence.py','ffbbp/gaussian_group_bridge.py',
 'ffbbp/finite_extent_reference.py','ffbbp/e7_e3g_selected_gaussian.py',
 'ffbbp/interacting_group.py','ffbbp/variable_group.py',
)
WATCH={'log','log1p','lgamma','cholesky','sqrt','fsum','exp'}
def index(root):
 result={}
 for rel in FILES:
  p=root/rel;s=p.read_bytes();tree=ast.parse(s)
  vals=[]
  for f in ast.walk(tree):
   if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef)):
    for n in ast.walk(f):
     if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in WATCH:
      vals.append({'function':f.name,'line':n.lineno,'call':n.func.attr})
  vals.sort(key=lambda q:(q['line'],q['function'],q['call']))
  result[rel]={'sha256':sha256(s).hexdigest(),'math_calls':vals}
 return {'schema':'FFBBP_D24BN_SOURCE_AST_NATIVE_CALL_OWNERS_V1',
         'classification':'PRIVATE','claim':'SOFT_ONLY',
         'all_exact_executable_rounding_certified':False,
         'math_call_source_owners':result}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
 a=p.parse_args();a.output.parent.mkdir(parents=True,exist_ok=True)
 a.output.write_text(json.dumps(index(a.source),indent=2,sort_keys=True)+'\n')
