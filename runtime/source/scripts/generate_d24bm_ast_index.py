"""Immutable source-level instruction obligations register, code only, not a proof."""
from __future__ import annotations
import ast,hashlib,json,argparse
from pathlib import Path

ORIGINALS={
 'ffbbp/continuous_influence.py':['ContinuousInfluenceGroupModel.spatial_kernel','ContinuousInfluenceGroupModel.spatial_log_score','ContinuousInfluenceGroupModel.influence_shapes','ContinuousInfluenceGroupModel.transition_density','ContinuousInfluenceGroupModel.influence_transition_logpdf','_beta_logpdf'],
 'ffbbp/variable_group.py':['VariableCardinalityGroupModel.population_kernel','VariableCardinalityGroupModel.group_kernel'],
 'ffbbp/gaussian_group_bridge.py':['GaussianGroupBridgeModel.transition_density','GaussianGroupBridgeModel.target_rates','log_epoch_likelihood'],
 'ffbbp/e7_e3g_selected_gaussian.py':['_sensor_density','selected_epoch_likelihood'],
 'ffbbp/e7_e3g_population_quadrature.py':['beta_quantiles','transition_row'],
}

def load(root):
    out={'schema':'FFBBP_D24BM_SOURCE_INSTRUCTION_OBLIGATION_INDEX_V1','classification':'PRIVATE','claim':'SOFT_ONLY',
         'indexes_actual_source_file_bytes':True,'functions':[],'full_source_floating_IEEE_libm_SciPy_rounding_proved':False}
    for rel,wanted in ORIGINALS.items():
        src=root/rel;data=src.read_bytes();tree=ast.parse(data)
        found={}
        for node in ast.walk(tree):
            if not isinstance(node,ast.ClassDef):continue
            for v in node.body:
                if isinstance(v,(ast.FunctionDef,ast.AsyncFunctionDef)):found[f'{node.name}.{v.name}']=v
        for node in tree.body:
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):found[node.name]=node
        for name in wanted:
            if name not in found:raise ValueError('original function missing '+name)
            node=found[name]
            calls=[]
            for n in ast.walk(node):
                if isinstance(n,ast.Call):
                    try:s=ast.unparse(n.func)
                    except Exception:s='?'
                    calls.append(s)
            out['functions'].append({'path':rel,'function':name,'start_line':node.lineno,'end_line':node.end_lineno,
                 'source_file_sha256':hashlib.sha256(data).hexdigest(),'calls':sorted(set(calls)),
                 'scope':'SAMPLED_NATIVE_OUTPUT_ONLY_OR_UNQUALIFIED_SOURCE_PRIMITIVE',
                 'rounding_instruction_level_certified':False})
    out['unaudited_calls_of_interest']=sorted({call for item in out['functions'] for call in item['calls'] if any(t in call for t in ('lgamma','log1p','log(','exp','betaincinv','fsum','gaussian'))})
    return out

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.parent.mkdir(exist_ok=True,parents=True);a.output.write_text(json.dumps(load(a.source),sort_keys=True,indent=2)+'\n')
