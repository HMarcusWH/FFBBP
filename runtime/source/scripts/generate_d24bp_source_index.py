"""Pinned native-source AST function locations for D24BP's partial DAG."""
import argparse,ast,hashlib,json
from pathlib import Path
OWNERS={
 'ffbbp/continuous_influence.py':('_beta_logpdf','influence_shapes','influence_transition_logpdf'),
 'ffbbp/d24bo_uniform_beta_gamma.py':('log_gamma','_positive_ln'),
 'ffbbp/b017_build3d_binary64_witness.py':('exp_interval',),
 'ffbbp/d24bh_zero_birth_factor_audit.py':('exp_positive','exp_neg'),
 'tools/verify_d24bo_independent.py':('gamma','logpos'),
}
def generate(root):
    rows=[]
    for name,names in OWNERS.items():
        path=Path(root)/name
        source=path.read_bytes();root_ast=ast.parse(source.decode())
        for label in names:
            matches=[x for x in ast.walk(root_ast) if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name==label]
            if len(matches)!=1:raise ValueError('source-function owner ambiguity '+name+' '+label)
            n=matches[0]
            rows.append({'source':name,'function':label,'first_line':n.lineno,'last_line':n.end_lineno,
             'source_sha256':hashlib.sha256(source).hexdigest()})
    return {'schema':'FFBBP_D24BP_PINNED_PARTIAL_EXECUTION_DAG_V1','source_function_owners':rows,
            'claim':'SOFT_ONLY','classification':'PRIVATE','complete_source_instruction_DAG_proved':False,
            'source_semantics': 'Actual binary64 operand calculations captured; controlled rational reference only',
            'previous_negative_results_unchanged':True}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();dst=Path(a.output);dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_text(json.dumps(generate(a.source),sort_keys=True,indent=2)+'\n')
