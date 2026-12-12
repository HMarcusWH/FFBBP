"""Source-owner provenance manifest, limited AST—not an instruction proof."""
import ast,json,argparse
from pathlib import Path
from hashlib import sha256
OWNERS={'ffbbp/continuous_influence.py':['influence_shapes','_beta_logpdf'],
  'ffbbp/d24bk_parent_grid.py':['axis_cell','child_cdf_bracket','birth_cdf'],
  'ffbbp/d24bl_complete_survivor.py':['original_factor_bounds'],
  'ffbbp/d24at_birth_cell_envelopes.py':['cell_sites','cell_epoch_emission'],
  'ffbbp/d24au_survivor_beta_cells.py':['mixed_site_intervals'],
  'ffbbp/d24as_field_site_envelope.py':['bounded_expectation_by_site','extent_weight'],
  'ffbbp/d24bp_controlled_beta.py':['controlled_case']}
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 root=Path(a.source);result=[]
 for name,wanted in OWNERS.items():
  raw=(root/name).read_bytes();nodes=ast.walk(ast.parse(raw.decode()));index={node.name:(node.lineno,node.end_lineno) for node in nodes if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))}
  for n in wanted:
   if n not in index:raise ValueError('frozen source function missing '+name+':'+n)
   result.append({'file':name,'sha256':sha256(raw).hexdigest(),'owner':n,'lines':index[n]})
 out={'schema':'FFBBP_D24BQ_PINNED_ORIGINAL_SOURCE_FUNCTION_AST_V1','classification':'PRIVATE','claim':'SOFT_ONLY','owners':result,
  'source_instruction_IEEE_proved':False,'complete_original_source_factor_DAG_proved':False}
 x=Path(a.output);x.parent.mkdir(parents=True,exist_ok=True);x.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
