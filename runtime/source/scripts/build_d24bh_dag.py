"""Describe the independently audited *subset*, never mark whole DAG proved."""
from __future__ import annotations
from pathlib import Path
import ast,hashlib,json,argparse

OWNERS=[
('raw_coefficient_field','ffbbp/variable_group.py','VariableCardinalityGroupModel.__post_init__',[],'SOURCE_PARAMETER_BINARY64'),
('population_k0','ffbbp/variable_group.py','VariableCardinalityGroupModel.population_kernel',['raw_coefficient_field'],'EXACT_REAL_MODEL_SPECIALIZATION_ONLY'),
('group_stay_empty','ffbbp/variable_group.py','VariableCardinalityGroupModel.group_kernel',['raw_coefficient_field'],'EXACT_REAL_MODEL_SPECIALIZATION_ONLY'),
('selected_clutter_gauss','ffbbp/finite_extent_reference.py','FiniteExtentModel.gaussian',[],'SCALAR_ZERO_TARGET_MARK_ONLY'),
('selected_status_janossy','ffbbp/e7_e3g_selected_gaussian.py','_sensor_density',['selected_clutter_gauss'],'ZERO_TARGET_CLUTTER_ONLY'),
('shared_nuisance','ffbbp/e7_e3g_selected_gaussian.py','selected_epoch_likelihood',['selected_status_janossy'],'THREE_SIGN_SAME_EPOCH_ONLY'),
('bridge_transition','ffbbp/gaussian_group_bridge.py','GaussianGroupBridgeModel.transition_density',['population_k0','group_stay_empty'],'ZERO_BIRTH_NO_EXTENT_ONLY'),
('continuous_transition','ffbbp/continuous_influence.py','ContinuousInfluenceGroupModel.transition_density',['population_k0','group_stay_empty'],'ZERO_BIRTH_NO_WEIGHT_ONLY'),
('zero_birth_history','ffbbp/d24ar_global_envelope.py','_history_bounds_complete',['shared_nuisance','bridge_transition'],'ZERO_BIRTH_ONLY_PREVIOUS_D24BG_SUPERSET'),
('conditional_beta_half','ffbbp/d24au_survivor_beta_cells.py','survivor_beta_half_cdf',[],'SIX_RATIONAL_PARENT_ENDPOINTS_ONLY'),
('initial_beta_half','ffbbp/d24at_birth_cell_envelopes.py','birth_cdf',[],'TWO_AXIS_HALF_ENDPOINTS_ONLY'),
]

def named_nodes(tree):
    out={}
    for x in tree.body:
        if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)):out[x.name]=x
        if isinstance(x,ast.ClassDef):
            for child in x.body:
                if isinstance(child,(ast.FunctionDef,ast.AsyncFunctionDef)):out[x.name+'.'+child.name]=child
    return out

def build(root):
    root=Path(root);nodes=[]
    for tag,rel,fn,deps,scope in OWNERS:
        p=root/rel
        if p.is_symlink():raise ValueError('symlink source')
        data=p.read_bytes();txt=data.decode('utf8');tree=ast.parse(txt)
        n=named_nodes(tree).get(fn)
        if n is None:raise ValueError('source API moved: '+fn)
        start=n.lineno;end=n.end_lineno
        obj='\n'.join(txt.splitlines()[start-1:end])+'\n'
        nodes.append({'id':tag,'file':rel,'function':fn,'line_start':start,'line_end':end,
            'source_file_sha256':hashlib.sha256(data).hexdigest(),
            'function_text_sha256':hashlib.sha256(obj.encode()).hexdigest(),
            'depends_on':deps,'audited_scope':scope,'full_source_instruction_proved':False})
    return {'schema':'FFBBP_D24BH_ORIGINAL_SOURCE_INSTRUCTION_SUBDAG_REGISTER_V1',
        'classification':'PRIVATE','claim':'SOFT_ONLY','nodes':nodes,'node_count':len(nodes),
        'whole_source_DAG_closure':False,'untested_operational_source':True}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(build(a.source),sort_keys=True,indent=2)+'\n')
