from pathlib import Path
import ast,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
TARGETS={
 'ffbbp/continuous_influence.py':['influence_shapes','influence_transition_logpdf','transition_density','spatial_kernel','spatial_log_score'],
 'ffbbp/variable_group.py':['population_kernel','group_kernel'],
 'ffbbp/gaussian_group_bridge.py':['transition_density','extent_rows','target_rates'],
 'ffbbp/e7_e3g_selected_gaussian.py':['_sensor_density','selected_epoch_likelihood'],
 'ffbbp/d24bi_positive_path_audit.py':['positive_epoch','certified_positive_path'],
 'ffbbp/d24bh_zero_birth_factor_audit.py':['gauss_scalar','exp_positive','exp_neg','pi_machin']
}
result={}
for path,owners in TARGETS.items():
 p=ROOT/path;txt=p.read_text();tree=ast.parse(txt)
 defs={}
 for top in ast.walk(tree):
  if isinstance(top,(ast.FunctionDef,ast.AsyncFunctionDef)) and top.name in owners:
   defs.setdefault(top.name,[]).append([top.lineno,top.end_lineno])
 for owner in owners:
  if owner not in defs:raise RuntimeError(f'unknown source function {owner} in {path}')
 result[path]={'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'owners':defs}
report={'schema':'FFBBP_D24BJ_SOURCE_OWNER_AST_INDEX_V1','claim':'SOFT_ONLY',
 'classification':'PRIVATE','complete_source_python_instruction_DAG_proved':False,
 'math_survivor_path_pointwise_only':True,'math_synthetic_multireturn_conditional_only':True,
 'source_function_signatures':result}
out=ROOT/'evidence/d24bj_survivor_origin/D24BJ_SOURCE_FUNCTION_DAG.json'
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print('AST indexed',sum(len(x['owners']) for x in result.values()),'source owner names')
