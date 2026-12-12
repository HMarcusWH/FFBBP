from pathlib import Path
from hashlib import sha256
import ast,argparse,json
OWNER_NAMES={
 'ffbbp/continuous_influence.py':['_beta_logpdf','influence_shapes','influence_transition_logpdf'],
 'ffbbp/gaussian_group_bridge.py':['log_epoch_likelihood'],
 'ffbbp/d24bl_complete_survivor_history.py':[],
 'ffbbp/d24bn_multi_origin_float_audit.py':['log_call_enclosure']}
def make(root):
    result={}
    for rel,features in OWNER_NAMES.items():
        path=Path(root)/rel
        if not path.is_file() or path.is_symlink():continue
        raw=path.read_bytes();tree=ast.parse(raw.decode('utf-8'))
        funcs=[]
        for node in ast.walk(tree):
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and (not features or node.name in features):
                funcs.append({'name':node.name,'first_line':node.lineno,'last_line':node.end_lineno})
        result[rel]={'sha256':sha256(raw).hexdigest(),'owners':funcs}
    return {'schema':'FFBBP_D24BO_EXACT_SOURCE_AST_OWNER_INDEX_V1','scope':'PARTIAL','original_source_functions':result,'no_executable_full_rounding_proof':True}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 Path(a.output).parent.mkdir(parents=True,exist_ok=True)
 Path(a.output).write_text(json.dumps(make(a.source),sort_keys=True,indent=2)+'\n')
