"""Source-owner AST provenance; this is a *mapping*, not a proof of whole code."""
import argparse,ast,hashlib,json
from pathlib import Path
nodes={
 'ffbbp/variable_group.py':['VariableCardinalityGroupModel.population_kernel','VariableCardinalityGroupModel.group_kernel'],
 'ffbbp/continuous_influence.py':['ContinuousInfluenceGroupModel.influence_transition_logpdf',
   'ContinuousInfluenceGroupModel.spatial_log_score','ContinuousInfluenceGroupModel.spatial_kernel','ContinuousInfluenceGroupModel.transition_density'],
 'ffbbp/gaussian_group_bridge.py':['GaussianGroupBridgeModel.target_rates','GaussianGroupBridgeModel.transition_density'],
 'ffbbp/e7_e3g_selected_gaussian.py':['_sensor_density','selected_epoch_likelihood'],
 'ffbbp/finite_extent_reference.py':['FiniteExtentModel.gaussian']
}

def analyze(root):
 out=[]
 for file,names in nodes.items():
  p=root/file;text=p.read_text();tree=ast.parse(text)
  funs={}
  for node in tree.body:
   if isinstance(node,ast.FunctionDef):funs[node.name]=node
   if isinstance(node,ast.ClassDef):
    for child in node.body:
     if isinstance(child,ast.FunctionDef):funs[node.name+'.'+child.name]=child
  for name in names:
   n=funs[name];part=ast.get_source_segment(text,n)
   out.append({'file':file,'function':name,'line_start':n.lineno,'line_end':n.end_lineno,
    'function_text_sha256':hashlib.sha256(part.encode()).hexdigest(),
    'source_file_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
    'proved_scope':'FIXED_ONE_NEWBORN_NO_SURVIVOR_ONE_RETURN_EXACT_REAL_EXPRESSION_ONLY',
    'full_source_instruction_proved':False,'binary64_libm_rounding_certified':False})
 return {'schema':'FFBBP_D24BI_POSITIVE_SOURCE_OWNER_DAG_V1','classification':'PRIVATE','claim':'SOFT_ONLY',
  'nodes':out,'owner_function_count':len(out),'whole_DAG_proved':False,
  'scope':'POINTWISE_PATH_DENSITY_EXACT_REAL_FROM_SOURCE_DYADIC_INPUTS'}

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--source',required=True);ap.add_argument('--output',required=True)
 args=ap.parse_args();Path(args.output).write_text(json.dumps(analyze(Path(args.source)),indent=2,sort_keys=True)+'\n')
