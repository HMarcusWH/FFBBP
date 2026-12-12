"""D24BC reproducible synthetic witness + revision journal generator."""
from __future__ import annotations
import json,sys,tempfile
from pathlib import Path
from ffbbp import d24bc_source_authority as auth,d24bc_continuous_clock as clock
from ffbbp import d24bc_signed_journal as journal,d24ba_native_joint as base
from tools.verify_d24bc_independent import review
from tools.verify_d24bc_journal_readonly import verify as journal_review

BUNDLES=(('NATIVE_ACTIVE',('ACTIVE','ACTIVE','ACTIVE')),
         ('NATIVE_MIXED',('SCHEDULED_MISSING','ACTIVE','SCHEDULED_MISSING')))
PARAMS=(('A',{'a_time':.45,'b_time':1.12,'calibration':auth.make_calibration(.37,.49)}),
        ('B',{'a_time':.80,'b_time':.70,'calibration':auth.make_calibration(.25,.62)}))

def generate(out_witness,out_journal):
    trust=auth.test_trust_registry();signer=auth.test_signer_only()
    scenarios=[]
    for label,modes in BUNDLES:
        native={f:base.native_case(f,mode) for f,mode in zip(base.FAMILIES,modes)}
        for b_state in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):
            for suffix,parameters in PARAMS:
                source=auth.sign_source(auth.create_unsigned_source(b_status=b_state,**parameters),signer)
                for kind in clock.KINDS:
                    result,_=clock.calculate(native,source,kind=kind,trust_registry=trust)
                    rev=review(native,source,kind,result,trust)
                    scenarios.append({'id':'_'.join((label,b_state,suffix,kind)),
                         'native':native,'source':source,'kind':kind,'report':result,
                         'independent_review':rev})
    witness={'schema':'FFBBP_D24BC_SYNTHETIC_CONTINUOUS_TIMESTAMP_WITNESS_V1',
       'claim':auth.CLAIM,'test_signer_public_key':trust,
       'publicly_derived_signer_NOT_REAL_AUTHENTICATION':True,
       'conditional_source_scope_only':True,'scenarios':scenarios,
       'original_C06_C08_TV_unchanged':[.2113272527931061,.4589924293556655]}
    Path(out_witness).write_text(auth.stable(witness)+'\n')
    journals=[]
    with tempfile.TemporaryDirectory() as t:
        for kind in clock.KINDS:
            path=Path(t)/(kind+'.sqlite')
            owner=journal.SignedPosteriorOwner(path,kind=kind,trust_registry=trust)
            for i,f in enumerate(journal.FAMILIES):
                owner.commit(journal.issue(f,1,kind=kind,signer=signer if f=='CC' else None),
                            expected_generation=i)
            owner.commit(journal.issue('CC',2,kind=kind,b_status='SCHEDULED_MISSING',
                      signer=signer,a_time=.69),expected_generation=4)
            owner.commit(journal.issue('C',2,kind=kind,b_status='UNAVAILABLE'),expected_generation=5)
            independent=journal_review(path,kind,trust)
            last=owner.verify()
            journals.append({'kind':kind,'independent':independent,
                'generations':last['generation'],'revisions':last['snapshot']['source_revisions'],
                'final_evidence_density':last['snapshot']['result']['evidence_density']})
    out={'schema':'FFBBP_D24BC_SIGNED_SOURCE_JOURNAL_WITNESS_V1','claim':auth.CLAIM,
       'journals':journals,'signed_test_source_not_externally_authorized':True,
       'worker_os_isolation_qualified':False,'continuous_Beta_certified':False}
    Path(out_journal).write_text(auth.stable(out)+'\n')
    return {'scenarios':len(scenarios),'journals':len(journals),'events':sum(z['generations'] for z in journals)}

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage run_d24bc.py witness.json journal.json')
    print(auth.stable(generate(*sys.argv[1:])))
