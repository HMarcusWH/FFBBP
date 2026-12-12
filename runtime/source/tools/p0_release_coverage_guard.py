"""Fail-closed final-completion guard for FFBBP-FULL-PLAN-20261028-R1.

No acceptance state is inferred from a passing narrow test or a status in the
planning artifact. This checker is a structural guard, NOT scientific evidence.
Usage: python tools/p0_release_coverage_guard.py --backlog <canonical.json>
             --register <acceptance.json> [--require-release]
"""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path

SOURCE_SHA='6766bd1b3507e4e67e5ce59b28f0f0233e8a9ae134e64b50ef04a74e1f0a00a9'
PACKAGE_ID='FFBBP-FULL-PLAN-20261028-R1'
SCHEMA='FFBBP_P0_FINAL_RELEASE_ACCEPTANCE_REGISTER_V1'

class ContractInvalid(ValueError):pass

def _toposort(deps):
    result=[];visiting=set();done=set()
    def visit(n):
        if n in visiting:raise ContractInvalid('cyclic dependencies')
        if n in done:return
        visiting.add(n)
        for m in deps[n]:
            if m not in deps:raise ContractInvalid('dependency is absent: '+str(m))
            visit(m)
        visiting.remove(n);done.add(n);result.append(n)
    for n in deps:visit(n)
    return result

def _closure(deps,node):
    reached=set();stack=list(deps[node])
    while stack:
        x=stack.pop()
        if x not in reached:reached.add(x);stack.extend(deps[x])
    return reached

def structural(backlog,source_bytes):
    if hashlib.sha256(source_bytes).hexdigest()!=SOURCE_SHA:raise ContractInvalid('unexpected backlog bytes')
    if backlog['package_id']!=PACKAGE_ID:raise ContractInvalid('wrong planning package')
    b={x['id']:x for x in backlog['tasks']};f={x['id']:x for x in backlog['supplementary_tasks']}
    expected_b={f'B{i:03}' for i in range(1,69)}
    expected_f={f'F{i:03}' for i in range(1,7)}
    if set(b)!=expected_b or set(f)!=expected_f:raise ContractInvalid('missing/extra original or supplementary ID')
    for i,task in b.items():
        if task['original_requirement']['id']!=i or task['original_requirement']['task']!=task['title']:
            raise ContractInvalid('original task wording identity mismatch')
    deps=backlog['dependency_graphs']['integrated_proposed']
    if set(deps)!=expected_b|expected_f:raise ContractInvalid('integrated graph coverage mismatch')
    _toposort(deps)
    unprotected=(expected_b|expected_f)-{'B068'}-_closure(deps,'B068')
    if unprotected:raise ContractInvalid('B068 ancestor bypass: '+','.join(sorted(unprotected)))
    # The original graph must remain a separate historical record.
    original=backlog['dependency_graphs']['original']
    if set(original)!=expected_b:raise ContractInvalid('original graph missing')
    if len(backlog['dependency_graphs']['original_B068_uncovered_transitive_tasks'])!=14:
        raise ContractInvalid('historical gap documentation missing')
    if set(backlog['architecture_gate_definitions'])!={f'E{i}' for i in range(10)}:
        raise ContractInvalid('architecture gate missing')
    if set(backlog['mathematical_obligation_definitions_exact_original_labels'])!={f'M{i:02}' for i in range(1,15)}:
        raise ContractInvalid('math obligation missing')
    return expected_b,expected_f

def _accepted(row):
    if row.get('status')!='RELEASE_ACCEPTED':return False
    if not row.get('accepted_in') or not row.get('independent_reviewer'):return False
    for k in ('implementation_evidence','qualification_evidence'):
        if not isinstance(row.get(k),list) or not row[k] or any(not isinstance(x,str) or not x.strip() for x in row[k]):return False
    return True

def check(backlog,source_bytes,register):
    b,f=structural(backlog,source_bytes)
    all_ids=b|f
    if register.get('schema')!=SCHEMA or register.get('package_id')!=PACKAGE_ID or register.get('backlog_file_sha256')!=SOURCE_SHA:
        raise ContractInvalid('register not bound to canonical backlog')
    if register.get('classification')!='PRIVATE':raise ContractInvalid('unexpected disclosure classification')
    tasks=register.get('tasks',{})
    if set(tasks)!=all_ids:raise ContractInvalid('acceptance register missing/extra task IDs')
    E=register.get('architecture_gates',{})
    M=register.get('mathematical_obligations',{})
    if set(E)!={f'E{i}' for i in range(10)} or set(M)!={f'M{i:02}' for i in range(1,15)}:
        raise ContractInvalid('architecture/math acceptance register incomplete')
    if not isinstance(register.get('profiles'),dict) or not register['profiles']:
        raise ContractInvalid('no final profile portfolio')
    outstanding=[k for k in sorted(tasks) if not _accepted(tasks[k])]
    gates=[k for k in sorted(E) if E[k].get('status')!='RELEASE_ACCEPTED' or not E[k].get('evidence')]
    maths=[k for k in sorted(M) if M[k].get('status')!='RELEASE_ACCEPTED' or not M[k].get('evidence')]
    profiles=[k for k,p in sorted(register['profiles'].items())
              if p.get('status')!='RELEASE_ACCEPTED' or not p.get('scope_decision') or not p.get('claim')]
    permitted=not (outstanding or gates or maths or profiles)
    return {'schema':'FFBBP_P0_RELEASE_COVERAGE_GUARD_RESULT_V1',
        'result':'ALLOW_STRUCTURAL_RELEASE_COVERAGE_ONLY' if permitted else 'DENY_FULL_RELEASE',
        'is_scientific_certification':False,'original68_covered_by_register':len(b),'supplements_covered':len(f),
        'incomplete_tasks':outstanding,'incomplete_e_gates':gates,'incomplete_m_obligations':maths,
        'unqualified_or_unresolved_profiles':profiles,'conditional_graph_complete':True,
        'known_historical_B068_missing_ancestors':backlog['dependency_graphs']['original_B068_uncovered_transitive_tasks']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--backlog',required=True);p.add_argument('--register',required=True);p.add_argument('--require-release',action='store_true');a=p.parse_args()
    raw=Path(a.backlog).read_bytes()
    result=check(json.loads(raw),raw,json.loads(Path(a.register).read_text()))
    print(json.dumps(result,indent=2,sort_keys=True))
    if a.require_release and result['result']!='ALLOW_STRUCTURAL_RELEASE_COVERAGE_ONLY':raise SystemExit(2)
