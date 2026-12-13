#!/usr/bin/env python3
"""Independent source-scoped release verifier (never calls producer/owner)."""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
from .verify_d24ba_independent import review,certified_source,Refusal,stable,c_likelihood,o_conditional,STATES,EXPECTED,digest as source_digest
from itertools import product
import math

CLAIM='PRIVATE_SOFT_ONLY_SYNTHETIC_NOT_OPERATIONAL'
EXPECTED_MODEL_DIGEST='8bfedc420ccdf6048e7c0efd6848fd8d55b1edbbee3ada757809c16d2b6ec470'
SCHEMA_JOURNAL='FFBBP_D24BA_NATIVE_W3_W4_REVISIONED_OWNER_V1'

def check(path):
    data=json.loads(Path(path).read_text())
    if type(data)!=dict or data.get('schema')!='FFBBP_D24BA_FROZEN_WITNESS_ENVELOPE_V1' or data.get('claim')!=CLAIM:
        raise Refusal('not a private and source-scoped D24BA witness')
    if data.get('model_digest')!=EXPECTED_MODEL_DIGEST:raise Refusal('wrong frozen source/model law identity')
    if len(data.get('scenarios',[]))!=27 or len(data.get('revisioned_events',[]))!=6:
        raise Refusal('incomplete required scenarios/events')
    results=[]
    for scene in data['scenarios']:
        modes=certified_source(scene['bundle'])
        if modes!=scene['modes']:raise Refusal('case/mode mixup')
        oracle=review(scene['bundle'],scene['producer'])
        if oracle!=scene['independent']:raise Refusal('independent scenario witness altered')
        results.append(scene['id'])
    events=data['revisioned_events']
    modes={}; previous='GENESIS';last_snapshot=None
    for i,event in enumerate(events,1):
        if event['generation']!=i or event['revision']!=(1 if i<=3 else 2):
            raise Refusal('correction/generation sequence modified')
        k=event['family'];modes[k]=event['status']
        rec=event['event_record']
        if rec['schema']!=SCHEMA_JOURNAL or rec['family']!=k or rec['revision']!=event['revision'] or rec['model_digest']!=EXPECTED_MODEL_DIGEST:
            raise Refusal('journal source event identity changed')
        if rec['source_sha256']!=EXPECTED[k][modes[k]] or rec['case']['case_sha256' if k=='HG' else 'source_sha256']!=EXPECTED[k][modes[k]]:
            raise Refusal('journal raw source revision changed')
        sha=hashlib.sha256(stable(rec).encode()).hexdigest()
        expected_tip=hashlib.sha256(stable({'schema':SCHEMA_JOURNAL,'generation':i,'previous':previous,'event_body_sha':sha}).encode()).hexdigest()
        if event['journal_tip']!=expected_tip:raise Refusal('journal event hash chain altered')
        previous=expected_tip
        last_snapshot=event['snapshot']
        if i<=2:
            if event['owner_status']!='PARTIAL_SOFT_ONLY':raise Refusal('early hard posterior')
        else:
            if event['owner_status']!='JOINT_SYNTHETIC_SOFT_ONLY':raise Refusal('missing joint posterior')
            source=event['active_family_cases'];rev_m=certified_source(source)
            if rev_m!=modes:raise Refusal('stale source correction')
            own=event['snapshot']['result']
            ind=review(source,own)
            if ind!=event['independent']:raise Refusal('independent revision mismatch')
            for f in ('HG','C','O'):
                if own['family_source_hashes'][f]!=source[f]['case_sha256' if f=='HG' else 'source_sha256']:
                    raise Refusal('changed source case factor')
    recovered=data['owner_cold_restart']
    if recovered['generation']!=6 or recovered['journal_tip']!=previous or recovered['snapshot']!=last_snapshot:
        raise Refusal('cold restarted owner snapshot disagrees with journal')
    work=data['worker_proposal_bridge']
    if work['producer_with_workers'].get('worker_factor_proposal_used')!=['C','O']:
        raise Refusal('two native worker proposals not used')
    check_result=review(work['source_case'],work['producer_with_workers'])
    if check_result!=work['independent_against_workers']:raise Refusal('wrong independent worker parity')
    # Independent re-evaluation of *all* C and O worker tables, using only
    # this reviewer's direct conditional Poisson and 2x2 Gaussian formulas.
    if set(work['workers'])!={'C','O'}:raise Refusal('wrong native worker coverage')
    for family,r in work['workers'].items():
        if r.get('posterior_permission') is not False or r.get('claim')!=CLAIM or r['model_digest']!=EXPECTED_MODEL_DIGEST or r['role']!='SYNTHETIC_CONDITIONAL_FACTOR_PROPOSAL_ONLY':
            raise Refusal('worker claim/mathematical ownership promotion')
        if r['family']!=family or r['source_sha256']!=work['source_case'][family]['source_sha256']:
            raise Refusal('worker source revision mismatch')
        if r['commitment_sha256']!=hashlib.sha256(stable({k:v for k,v in r.items() if k!='commitment_sha256'}).encode()).hexdigest():
            raise Refusal('worker response content commitment mismatch')
        if family=='C':
            rows=work['source_case']['C']['epochs']
            vals=r['values']['epoch_count_factors']
            if len(vals)!=2 or any(len(ep)!=100 for ep in vals):raise Refusal('C worker dimensions invalid')
            # Reconstruct historical W3.STATES order without importing W3.
            sorted_states=[]
            for mask in range(4):
                opts0=(0,1,2) if mask&1 else (-1,)
                opts1=(0,1,2) if mask&2 else (-1,)
                for f in (-1,1):
                    for g in ((0,1) if mask==3 else (0,)):
                        for w0,w1 in product(opts0,opts1):
                            for u in (-1,1):sorted_states.append((mask,f,g,w0,w1,u))
            if len(sorted_states)!=100:raise Refusal('C worker state domain changed')
            if r['values']['state_order_sha256']!=hashlib.sha256(stable([list(s) for s in sorted_states]).encode()).hexdigest():
                raise Refusal('C worker source state-order commitment changed')
            for t in (0,1):
                for state,got in zip(sorted_states,vals[t]):
                    truth=c_likelihood(state,rows[t]);
                    if type(got) is not float or not math.isclose(got,truth,rel_tol=2e-12,abs_tol=2e-14):
                        raise Refusal('independent count worker source-factor disagreement')
        else:
            d=r['values']['conditional_gaussians']
            if set(d)!={f'{f}:{g}' for f in (-1,1) for g in (0,1)}:
                raise Refusal('O worker missing conditional states')
            for f in (-1,1):
                for g in (0,1):
                    expected=o_conditional(f,g,work['source_case']['O'])
                    rec=d[f'{f}:{g}']
                    actual=[rec['density'],*rec['mean'],*(x for row in rec['covariance'] for x in row)]
                    truth=[expected[0],*expected[1],*(x for row in expected[2] for x in row)]
                    if any(type(a) is not float or not math.isclose(a,b,rel_tol=2e-12,abs_tol=2e-13)
                           for a,b in zip(actual,truth)):
                        raise Refusal('independent Gaussian worker density/covariance disagreement')
    if data.get('no_external_calibration_or_authentication') is not True or data.get('no_full_68_task_acceptance') is not True or data.get('not_general_PMBM_or_science') is not True:
        raise Refusal('nonclaim annotations removed')
    if data.get('worker_process_not_security_sandbox') is not True:raise Refusal('worker security claim upgraded')
    if data['parent_B017_C06_C08_count_TV_unchanged']!=[.2113272527931061,.4589924293556655]:raise Refusal('historical negative results altered')
    return {'status':'PASS_SCOPED_D24BA_INDEPENDENT_REFERENCES_ONLY',
            'scenarios_independently_matched':results,'revisioned_events':len(events),
            'worker_proposal_cases':sorted(work['workers']),
            'joint_native_W3_W4_scope':'NEW_REGISTERED_SYNTHETIC_CONDITIONAL_FINITE_GAUSSIAN_LAW',
            'claim':CLAIM,'no_original_B001_B068_fully_accepted':True}

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: python -m tools.verify_d24ba_bundle WITNESS.json')
    print(stable(check(sys.argv[1])))
