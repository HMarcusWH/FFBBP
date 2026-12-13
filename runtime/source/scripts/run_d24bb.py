"""D24BB sealed synthetic scenario and model/revision witness generator.
Stable JSON contains no wall clock timestamps. Output is *not* a certificate
of population accuracy, physical mechanism identity, or source authorization.
"""
from __future__ import annotations
import json,sys,tempfile
from pathlib import Path
from ffbbp import d24ba_native_joint as native
from ffbbp import d24bb_registered_clock as clock
from ffbbp.d24bb_clock_journal import ClockPosteriorOwner,issue
from tools.verify_d24bb_journal_readonly import verify as independent_db_review

NATIVE_MODES=(
 ('ALL_ACTIVE',('ACTIVE','ACTIVE','ACTIVE')),
 ('NATIVE_MIXED_A',('SCHEDULED_MISSING','ACTIVE','SCHEDULED_MISSING')),
 ('NATIVE_MIXED_B',('UNAVAILABLE','SCHEDULED_MISSING','ACTIVE')),
 ('NATIVE_MIXED_C',('ACTIVE','UNAVAILABLE','UNAVAILABLE')),
)
CLOCK_SOURCE_PROFILES=(
 ('SINGLE',dict(reading=.20,count=1,exposure_a=.90,
                exposure_b=1.30,count_b=0,reading_b=0.0)),
 ('MULTI',dict(reading=.44,count=2,exposure_a=1.56,
               exposure_b=1.80,count_b=1,reading_b=.18)),
)

def generate(witness_path,journal_path):
    scenarios=[]
    for label,modes in NATIVE_MODES:
        bundle={f:native.native_case(f,mode) for f,mode in zip(native.FAMILIES,modes)}
        for mode in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):
            for suffix,params in CLOCK_SOURCE_PROFILES:
                src=clock.make_clock_source(mode,**params)
                for kind in clock.MODEL_KIND:
                    report,_=clock.calculate(bundle,src,kind)
                    scenarios.append({'id':'_'.join((label,mode,suffix,kind)),
                         'native':bundle,'clocked':src,'model_kind':kind,'producer':report})
    witness={'schema':'FFBBP_D24BB_REGISTERED_CLOCK_WITNESS_V1','claim':clock.CLAIM,
             'source_scope':'NEW_SYNTHETIC_MARKED_COUNT_2_EPOCH_CLOCK_ONLY',
             'inherited_model_digest':native.MODEL_DIGEST,
             'law_card_digests':clock.CARD_SHA,
             'model_laws':['SHARED_CLOCK','INDEPENDENT_CLOCK'],
             'observational_equivalence_not_mechanism_identification':True,
             'scenarios':scenarios}
    Path(witness_path).write_text(clock.stable(witness)+'\n')
    receipts=[]
    with tempfile.TemporaryDirectory() as scratch:
        for kind in clock.MODEL_KIND:
            db=Path(scratch)/(kind+'.sqlite');o=ClockPosteriorOwner(db,kind=kind)
            for i,f in enumerate(('HG','C','O','CC')):o.commit(issue(f,1,kind=kind),expected_generation=i)
            o.commit(issue('CC',2,'SCHEDULED_MISSING',kind=kind),expected_generation=4)
            o.commit(issue('C',2,'UNAVAILABLE',kind=kind),expected_generation=5)
            ref=independent_db_review(db);final=o.verify()
            receipts.append({'kind':kind,'journal_independent':ref,
              'final_generation':final['generation'],
              'final_evidence_density':final['snapshot']['result']['evidence_density'],
              'source_revisions':final['snapshot']['source_revisions']})
    Path(journal_path).write_text(clock.stable({'schema':'FFBBP_D24BB_DURABLE_JOURNAL_WITNESS_V1',
             'claim':clock.CLAIM,'events_per_model':6,'journal_reviews':receipts,
             'signed_source_authenticity':False,'full_worker_isolation':False})+'\n')
    return {'scenario_count':len(scenarios),'journal_model_count':len(receipts)}

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: run_d24bb.py WITNESS.json JOURNAL.json')
    print(clock.stable(generate(sys.argv[1],sys.argv[2])))
