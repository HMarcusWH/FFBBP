from __future__ import annotations
from copy import deepcopy
import math,json,os,subprocess,sys
from pathlib import Path
import pytest
from ffbbp.d24ba_native_joint import native_case,calculate,MODEL_DIGEST,Refusal
from ffbbp.d24ba_isolated_ports import run,verify_proposal,request,SCHEMA,ROLE
from tools.verify_d24ba_independent import review

@pytest.mark.skipif(os.name!='posix',reason='POSIX subprocess resource-bound profile')
@pytest.mark.parametrize('mode',['ACTIVE','UNAVAILABLE','SCHEDULED_MISSING'])
def test_count_worker_source_bound_and_likelihood_verified(mode):
    case=native_case('C',mode)
    reply=run('C',case)
    assert reply['posterior_permission'] is False
    assert reply['model_digest']==MODEL_DIGEST
    assert verify_proposal(reply,'C',case)
    assert len(reply['values']['epoch_count_factors'])==2
    assert len(reply['values']['epoch_count_factors'][0])==100

@pytest.mark.skipif(os.name!='posix',reason='POSIX subprocess resource-bound profile')
@pytest.mark.parametrize('mode',['ACTIVE','UNAVAILABLE','SCHEDULED_MISSING'])
def test_gaussian_worker_returns_covariance_not_binary_score(mode):
    case=native_case('O',mode)
    reply=run('O',case)
    assert verify_proposal(reply,'O',case)
    assert set(reply['values']['conditional_gaussians'])=={'-1:0','-1:1','1:0','1:1'}
    assert all(v['density']>0 for v in reply['values']['conditional_gaussians'].values())

@pytest.mark.skipif(os.name!='posix',reason='POSIX subprocess resource-bound profile')
@pytest.mark.parametrize('mode',['ACTIVE','UNAVAILABLE','SCHEDULED_MISSING'])
def test_separate_workers_supply_proposals_to_one_owner(mode):
    b={f:native_case(f,mode) for f in ['HG','C','O']}
    proposals={f:run(f,b[f]) for f in ('C','O')}
    remote=calculate(b,worker_proposals=proposals).report
    local=calculate(b).report
    assert remote['worker_factor_proposal_used']==['C','O']
    assert remote['posterior_marginals']==local['posterior_marginals']
    assert math.isclose(remote['evidence_density'],local['evidence_density'],rel_tol=1e-14)
    assert review(b,remote)

@pytest.mark.parametrize('field,value',[
 ('posterior_permission',True),('base_measure','ELBO_SCORE'),
 ('source_sha256','stale'),('model_digest','alien-model'),
 ('claim','FULL_RUNTIME_VALIDATED'),('role','ORACLE')])
def test_worker_response_unauthorized_promotion_or_staleness_refused(field,value):
    x=native_case('C')
    from scripts.d24ba_worker import work
    from ffbbp.d24ba_native_joint import digest
    r=work(request('C',x))
    r[field]=value
    r['commitment_sha256']=digest({k:v for k,v in r.items() if k!='commitment_sha256'})
    with pytest.raises(Refusal):verify_proposal(r,'C',x)

def test_worker_factor_numeric_mutation_refused_even_with_new_digest():
    from scripts.d24ba_worker import work
    from ffbbp.d24ba_native_joint import digest
    case=native_case('C');r=work(request('C',case))
    r['values']['epoch_count_factors'][0][0]*=1.01
    r['commitment_sha256']=digest({k:v for k,v in r.items() if k!='commitment_sha256'})
    with pytest.raises(Refusal):verify_proposal(r,'C',case)

def test_gaussian_worker_covariance_mutation_refused_even_with_new_digest():
    from scripts.d24ba_worker import work
    from ffbbp.d24ba_native_joint import digest
    case=native_case('O');r=work(request('O',case))
    r['values']['conditional_gaussians']['1:0']['covariance'][0][0]+=0.08
    r['commitment_sha256']=digest({k:v for k,v in r.items() if k!='commitment_sha256'})
    with pytest.raises(Refusal):verify_proposal(r,'O',case)

@pytest.mark.skipif(os.name!='posix',reason='POSIX subprocess resource-bound profile')
@pytest.mark.parametrize('kind',['ORACLE_LABEL','UNAUTHORIZED_PATH','ARBITRARY_COMMAND','UNKNOWN_WORKER_FAMILY'])
def test_process_rejects_undeclared_io_and_oracle_roles(kind,tmp_path):
    worker=Path(__file__).resolve().parents[1]/'scripts/d24ba_worker.py'
    x=request('C',native_case('C'))
    if kind=='ORACLE_LABEL':x['oracle_truth']={'state':1}
    if kind=='UNAUTHORIZED_PATH':x['read_file']='/etc/passwd'
    if kind=='ARBITRARY_COMMAND':x['command']='id'
    if kind=='UNKNOWN_WORKER_FAMILY':x['family']='ORACLE'
    env={'OPENBLAS_NUM_THREADS':'1','PYTHONNOUSERSITE':'1','PATH':os.environ.get('PATH','/usr/bin:/bin')}
    p=subprocess.run([sys.executable,'-I',str(worker)],input=json.dumps(x),text=True,capture_output=True,env=env,cwd=tmp_path,timeout=8)
    assert p.returncode==17
    assert 'REFUSED_SYNTHETIC_FACTOR_ONLY' in p.stderr

def test_no_native_worker_for_HG_or_general_os_sandbox_claim():
    with pytest.raises(Refusal):request('HG',native_case('HG'))
    assert ROLE=='SYNTHETIC_CONDITIONAL_FACTOR_PROPOSAL_ONLY'
