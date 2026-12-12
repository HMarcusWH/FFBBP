"""N30 deterministic engineering replay campaign on N29 frozen synthetic observation 0.

Only observations are loaded. No evaluator truth, real sensor, actor, or causal
model is accessed. A new *versioned correction law*, not a new N29 scientific law.
"""
from __future__ import annotations
import argparse,copy,json,hashlib,shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from ffbbp import n29_variable_hgco as n29
from ffbbp import n30_durable_replay as journal
from ffbbp_research_reference import n30_independent_offline as offline

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def emit(path,obj):Path(path).write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')

PROTOCOL_NAME='FFBBP_N30_10_REVISION_COLD_REPLAY_V1'

def make_protocol():
    steps=[
     ('CORRECT','C:1:A',n29.make_op('C',1,'A','ACTIVE',event='SINGLE',mark=.41,exposure=.9)),
     ('CORRECT','H:0:A',n29.make_op('H',0,'A','ACTIVE',event='EMPTY')),
     ('INSERT','H:1:B',n29.make_op('H',1,'B','ACTIVE',event='SINGLE',mark=.35)),
     ('INSERT','O:1:B',n29.make_op('O',1,'B','ACTIVE',reading=-.12)),
     ('CORRECT','C:0:B',n29.make_op('C',0,'B','ACTIVE',event='SINGLE',mark=.16,exposure=.9)),
     ('WITHDRAW','H:1:A',None),
     ('WITHDRAW','C:1:A',None),
     ('INSERT','C:1:A',n29.make_op('C',1,'A','ACTIVE',event='EMPTY',exposure=.9)),
     ('WITHDRAW','O:1:B',None),
     ('WITHDRAW','H:0:A',None),
    ]
    arr=[]
    for i,(act,slot,op) in enumerate(steps,1):
        arr.append({'event_id':f'n30-seq-{i:03d}','operation':act,'slot':slot,'revision':None,'observation':op})
    base=Path(__file__).resolve().parent.parent
    cases=json.loads((base/'evidence/n29/N29_OBSERVATIONS_ONLY.json').read_text())['cases']
    p={'schema':'FFBBP_N30_FROZEN_ENGINEERING_CAMPAIGN_V1','model_sha256':n29.model_digest(),
       'baseline_case_sha256':cases[0]['case_sha256'],'baseline_case_index':0,
       'N29_original_challenge_sha256':'2aeec600d7cb2cb24b3814644391874c2357e196532f1582573617f56f7aee1e',
       'mode':'PRIVATE_SOURCE_ONLY_SOFT_SYNTHETIC_CORRECTION_REFERENCE','schema_journal':journal.SCHEMA,
       'steps':arr,'scientific_claims_excluded':['real source calibration','original B017 posterior','mechanism power','operational actor attribution','cryptographic authentication'],
       'independent_reference':'N29 complete-history Gaussian-mixture offline oracle, not inference code',
       'generation0_is_frozen_N29_case':True}
    p['protocol_sha256']=digest(p)
    return p

def run(protocol,out_dir,save_db=True):
    p=copy.deepcopy(protocol)
    ph=p.pop('protocol_sha256')
    if digest(p)!=ph:raise ValueError('protocol mismatch')
    if p['model_sha256']!=n29.model_digest():raise ValueError('model changed')
    base=Path(__file__).resolve().parent.parent
    baseline=copy.deepcopy(json.loads((base/'evidence/n29/N29_OBSERVATIONS_ONLY.json').read_text())['cases'][0])
    if baseline['case_sha256']!=p['baseline_case_sha256']:raise ValueError('baseline changed')
    out=Path(out_dir);out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as td:
        db=Path(td)/'source_journal.sqlite'
        j=journal.RevisionJournal.initialize(db,baseline)
        events=[];refs=[]
        highest_joint=0.;highest_evidence=0.;total_entries=0
        for gen in range(0,len(p['steps'])+1):
            if gen:
                req=p['steps'][gen-1]
                before=j.snapshot()[1]
                current_rev=before['revisions'][req['slot']]+1
                next_token=j.apply(req['event_id'],req['slot'],current_rev,req['operation'],req['observation'],before)
                if gen%2==0: # Exercise restart after committed evidence.
                    j.close();j=journal.RevisionJournal(db)
                j.verify_external_anchor(next_token)
                assert j.latest_receipt() is None
            case,tok=j.snapshot()
            prepared=j.prepare_verified(tok)
            receipt=j.commit_verified(prepared)
            assert j.latest_receipt()['receipt_sha256']==receipt['receipt_sha256']
            assert offline.replay(db,tok['head'])[0]==case
            # Independent *offline* W3 physical-history/Gaussian model oracle.
            report,joint=n29.run(case)
            check=offline.check_full_posterior(db,report,joint,tok['head'])
            err=check['max_joint_coordinate_difference'];ev=check['evidence_difference']
            highest_joint=max(highest_joint,err);highest_evidence=max(highest_evidence,ev)
            total_entries+=check['entries']
            core={'generation':gen,'head':tok['head'],'case_sha256':tok['case_sha256'],
                  'event_id':None if gen==0 else p['steps'][gen-1]['event_id'],
                  'event_slot':None if gen==0 else p['steps'][gen-1]['slot'],
                  'source_revision':None if gen==0 else tok['revisions'][p['steps'][gen-1]['slot']],
                  'receipt_sha256':receipt['receipt_sha256'],'joint_sha256':prepared['joint_sha'],
                  'evidence_density':report['evidence_density'],'joint_entries':len(joint),
                  'P_both_exist':report['marginals']['BOTH_EXIST'],
                  'P_group_given_both':report['marginals']['P_GROUP_GIVEN_BOTH'],
                  'operator_mean':report['operator_mean'], 'external_calibrated':False}
            events.append(core)
            refs.append({'generation':gen,'journal_head':tok['head'],'independent_event_count':check['entries'],
               'source_to_independent_max_coordinate_difference':err,'evidence_difference':ev,
               'independent_law_status':check['result'],'source_case_sha256':tok['case_sha256']})
        final_token=j.snapshot()[1]
        j.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        j.close()
        if save_db:shutil.copyfile(db,out/'N30_REFERENCE_FINAL_JOURNAL.sqlite')
        j=journal.RevisionJournal(db)
        assert j.snapshot()[1]==final_token
        j.verify_external_anchor(final_token)
        assert offline.replay(db,final_token['head'])[1]['generation']==len(p['steps'])
        j.close()
    stats={'schema':'FFBBP_N30_CORRECTION_CAMPAIGN_RECEIPT_V1','protocol_sha256':ph,'source_model_sha256':p['model_sha256'],
      'generations':len(events),'accepted_events':len(p['steps']),'posterior_owner':'ONE_N29_HGCO_JOINT_PER_SOURCE_GENERATION',
      'all_restarts_passed':True,'external_generation_anchor':{'head':final_token['head'],'generation':final_token['generation'],'case_sha256':final_token['case_sha256']},
      'total_independent_full_joint_coordinates':total_entries,
      'max_independent_full_joint_coordinate_difference':highest_joint,'max_evidence_difference':highest_evidence,
      'entries':events,'claim':'SOFT_ONLY','original_B017_numerical_or_real_science_qualified':False}
    oracle={'schema':'FFBBP_N30_INDEPENDENT_OFFLINE_CAMPAIGN_REVIEW_V1','protocol_sha256':ph,
      'all_generations_scoped_independent_pass':True,'results':refs,
      'max_joint_difference':highest_joint,'max_evidence_difference':highest_evidence,
      'real_device_authenticity':False,'external_scientific_truth':False,'result':'PASS_SCOPED_ONLY'}
    emit(out/'N30_JOURNAL_CAMPAIGN.json',stats);emit(out/'N30_INDEPENDENT_OFFLINE_REVIEW.json',oracle)
    return stats,oracle

def main():
    pa=argparse.ArgumentParser();pa.add_argument('--stage',choices=['freeze','run'],required=True);pa.add_argument('--protocol');pa.add_argument('--out',required=True);pa.add_argument('--sample-db',action='store_true');args=pa.parse_args()
    if args.stage=='freeze':emit(args.out,make_protocol())
    else:
        if not args.protocol:pa.error('missing frozen protocol')
        run(json.loads(Path(args.protocol).read_text()),args.out,args.sample_db)

if __name__=='__main__':main()
