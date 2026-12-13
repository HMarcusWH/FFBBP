"""Local P1-C2 CLI contract only. It never launches an HTTP inference service."""
import copy,json,os,subprocess,sys
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/'scripts/p1_c2_contract_cli.py'
EXAMPLES=json.loads((ROOT/'release/P1_C2_SYNTHETIC_OPPORTUNITY_EXAMPLES.json').read_text())['valid_examples']


def run(*args):
    env=dict(os.environ,PYTHONPATH=str(ROOT),PYTHONDONTWRITEBYTECODE='1')
    return subprocess.run([sys.executable,str(CLI),*map(str,args)],text=True,capture_output=True,
                          cwd=ROOT,env=env,timeout=25)


def test_cli_readonly_bundle_verification():
    p=run('verify-bundle')
    assert p.returncode==0,p.stderr+p.stdout
    assert json.loads(p.stdout)['decision']=='VALID_CONTRACT_RELEASE_DENIED'


def test_cli_lists_target_not_operational():
    p=run('list-targets')
    assert p.returncode==0
    data=json.loads(p.stdout)
    assert len(data['targets'])==11 and data['real_source_admissions']==0
    assert all(not a['accepted'] for a in data['targets'])

@pytest.mark.parametrize('i',range(7))
def test_cli_synthetic_opportunity_statuses(i,tmp_path):
    file=tmp_path/'record.json';file.write_text(json.dumps(EXAMPLES[i]))
    p=run('check-opportunity',file)
    assert p.returncode==0,p.stdout+p.stderr
    assert json.loads(p.stdout)['admission_allowed'] is False


def test_cli_duplicate_json_keys_fail_closed(tmp_path):
    file=tmp_path/'dup.json';file.write_text('{"schema":"x","schema":"y"}')
    p=run('check-opportunity',file)
    assert p.returncode==2
    assert json.loads(p.stdout)['reason']=='C2_DUPLICATE_JSON_FIELD'


def test_cli_fake_real_source_is_denied(tmp_path):
    e=copy.deepcopy(EXAMPLES[0]);e['source_class']='REAL'
    file=tmp_path/'real.json';file.write_text(json.dumps(e))
    p=run('check-opportunity',file)
    assert p.returncode==2
    assert json.loads(p.stdout)['reason']=='C2_REAL_SOURCE_OR_TRUTH_NOT_AUTHORIZED'


def test_cli_release_claim_is_denied(tmp_path):
    file=tmp_path/'claim.json';file.write_text(json.dumps({
      'profile_id':'JOINT_HGCO_NORMALIZED','requested_status':'RELEASE_ACCEPTED','evidence_receipt':None}))
    p=run('check-qualification',file)
    assert p.returncode==2
    assert json.loads(p.stdout)['reason']=='C2_NO_SELF_PROMOTED_ACCEPTANCE'


def test_cli_wrong_target_migration_fails():
    p=run('propose-reference-port','N29_TWO_EPOCH','C_LOG_GAUSSIAN_COX','0'*64)
    assert p.returncode==2
    assert json.loads(p.stdout)['decision']=='REFUSED'
