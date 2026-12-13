#!/usr/bin/env python3
"""Reproducible D24BD fixtures with pinned source and scope-limited review."""
from __future__ import annotations
import tempfile,json,os,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp import d24bd_admission as a,d24bd_attested_journal as j
from ffbbp import d24bc_signed_journal as prior, d24bc_source_authority as source
from ffbbp import d24bd_worker_guard as worker,d24ba_native_joint as native
from tools.verify_d24bd_independent import verify as independent


def write(path,obj):
    path.write_text(a.stable(obj)+'\n')

def execute(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    policy=a.fixture_policy();policy_sha=a.digest(policy)
    scenarios=[];audits=[]
    for kind,change in [('SHARED_CONTINUOUS_TIME','SCHEDULED_MISSING'),
                         ('INDEPENDENT_CONTINUOUS_TIME','UNAVAILABLE')]:
        with tempfile.TemporaryDirectory() as root:
            db=Path(root)/'owned.sqlite'
            owner=j.ReviewedPosteriorOwner(db,policy,expected_policy_sha256=policy_sha,kind=kind)
            origins=[]
            for idx,fam in enumerate(prior.FAMILIES):
                rev=prior.issue(fam,1,kind=kind,signer=source.test_signer_only() if fam=='CC' else None)
                att=a.fixture_reviews(rev)
                result=owner.commit(rev,att,expected_generation=idx)
                origins.append({'family':fam,'source_case_sha256':a.digest(rev.case),
                                'attestation_sha256':a.digest(att)})
            correction=prior.issue('CC',2,kind=kind,signer=source.test_signer_only(),
                                   b_status=change,a_time=.62)
            last=owner.commit(correction,a.fixture_reviews(correction),expected_generation=4)
            readback=owner.verify()
            if last['checkpoint']!=readback['checkpoint']:raise AssertionError('postcommit mismatch')
            res=last['checkpoint']['posterior']['result']
            scenarios.append({'model_kind':kind,'correction_status':change,
                'generations':last['generation'],'source_revision_map':last['checkpoint']['posterior']['source_revisions'],
                'first_generation_sources':origins,
                'final_CC_source_sha256':a.digest(correction.case),
                'final_attestations_sha256':a.digest(a.fixture_reviews(correction)),
                'posterior_checkpoint_sha256':a.digest(last['checkpoint']),
                'evidence_density':res['evidence_density'],
                'posterior_field_high':res['posterior_marginals']['F1_HIGH'],
                'clock_masses':res['clock_posterior'],
                'gaussian_mean':res['X_posterior_mean'],
                'gaussian_covariance':res['X_posterior_covariance'],
                'source_signing_key_is_public_fixture':True,
                'real_data_or_operational_claim':False})
            audits.append(independent(db,policy,policy_sha,kind))
    checks=worker.probe_guard()
    proposals=[]
    for f in ('C','O'):
        z=worker.guarded_factor(f,native.native_case(f))
        proposals.append({'family':f,'factor_sha256':a.digest(z['factor']),
                          'guard_rules':z['guard_report']['deny_count'],
                          'parent_conditional_reference_checked':z['native_reference_checked']})
    testimony={'schema':'FFBBP_D24BD_AUTHORITY_GUARD_WITNESS_V1',
       'claim':a.CLAIM,'classification':'PRIVATE','policy_sha256':policy_sha,
       'scenarios':scenarios,'real_world_source_admitted':False,
       'empirical_clock_calibration_performed':False,
       'worker_full_os_sandbox_qualified':False,
       'real_identity_or_actor_inference_authorized':False,
       'C06_count_TV_upper_unchanged':.2113272527931061,
       'C08_count_TV_upper_unchanged':.4589924293556655}
    result={'schema':'FFBBP_D24BD_INDEPENDENT_SOURCE_MATH_REVIEW_SUMMARY_V1',
       'claim':a.CLAIM,'reviews':audits,'all_passed':all(x['full_final_math_reviews']==1 for x in audits),
       'not_a_full_W3_W4_source_proof':True}
    guard={'schema':'FFBBP_D24BD_WORKER_GUARD_WITNESS_V1','claim':worker.CLAIM,
           'os_denial_probe':checks,'native_conditional_proposals':proposals,
           'not_full_network_filesystem_tenant_sandbox':True}
    write(out/'D24BD_ADMISSION_JOINT_WITNESS.json',testimony)
    write(out/'D24BD_INDEPENDENT_READONLY_REVIEW.json',result)
    write(out/'D24BD_GUARDED_C_O_WORKER_PROBES.json',guard)
    print(a.stable({'status':'PASS_SYNTHETIC_ONLY','policy_sha256':policy_sha,
          'scenarios':len(scenarios),'independent_reviews':len(audits),'worker_probes':checks['probes']}))

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: run_d24bd.py OUTPUT_DIR')
    execute(sys.argv[1])
