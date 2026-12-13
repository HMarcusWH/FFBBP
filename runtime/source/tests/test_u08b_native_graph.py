"""Native execution stays in a child process; inherited absence tests unchanged."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
import pytest
from ffbbp.common import Refusal,digest
from ffbbp.u08b_native_graph import admit_native,checked_tree
ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def native(tmp_path_factory):
    out=tmp_path_factory.mktemp('native')/'receipt'
    env=os.environ.copy();env['PYTHONPATH']=str(ROOT);env['PYTHONDONTWRITEBYTECODE']='1'
    p=subprocess.run([sys.executable,'-B','scripts/u08b_native_campaign.py','--out',str(out),'--no-study'],
          cwd=ROOT,env=env,capture_output=True,timeout=180)
    assert p.returncode==0,p.stderr.decode()+p.stdout.decode()
    return json.loads((out/'NATIVE_ACCEPTANCE.json').read_text())


def test_no_silent_ci_admission():
    with pytest.raises(Refusal,match='EXPLICIT'):admit_native()

@pytest.mark.parametrize('mutation',['missing','changed','extra','symlink'])
def test_dependency_source_manifest_rejects_substitution(tmp_path,mutation):
    pkg=tmp_path/'pkg';pkg.mkdir();f=pkg/'__init__.py';f.write_text('value=1\n')
    mapping={'pkg/__init__.py':hashlib.sha256(f.read_bytes()).hexdigest()}
    assert checked_tree(tmp_path,mapping)==digest(mapping)
    if mutation=='missing':f.unlink()
    elif mutation=='changed':f.write_text('value=2\n')
    elif mutation=='extra':(pkg/'unadmitted.py').write_text('bad=1\n')
    else:
        other=tmp_path/'elsewhere';other.write_bytes(f.read_bytes());f.unlink();f.symlink_to(other)
    with pytest.raises(Refusal):checked_tree(tmp_path,mapping)

@pytest.mark.parametrize('seed',[0,17,99])
def test_actual_gcn_arithmetic_matches_independent_dense_reference(native,seed):
    r=next(r for r in native['parities'] if r['seed']==seed)
    assert r['worlds']==native['support_terms'] and r['max_abs_logit_error']<=2e-6
    assert len(r['native_logits'])==len(r['numpy_logits'])==74


def test_real_dependencies_used_and_no_training_claim(native):
    e=native['environment'];assert e['pyg']=='2.9.0' and e['xxhash']=='4.1.0'
    assert e['native_import_executed'] and e['source_hashes_verified']
    assert e['xxhash_origin']['commit']=='20e59a86459ed951e8af902148aed4a524048331'
    assert not e['trained_checkpoint'] and not e['production_authorized']


def test_batch_permutation_and_singleton_semantics(native):
    assert native['permutation_error']<2e-6 and native['singleton_error']<2e-6


def test_full_support_exact_finite_target_preserved(native):
    assert native['minimum_proposal_probability']>0
    assert abs(native['proposal_probability_sum']-1)<1e-12
    assert abs(native['original_evidence']-native['importance_corrected_evidence'])<1e-14

@pytest.mark.parametrize('check',['torch_rng_restored','replay_identical','corrected_source_replay_identical',
                                  'four_epoch_ancestor_links_checked','failed_horizon_update_restored',
                                  'continuous_native_graph_refused'])
def test_native_multiepoch_revision_and_refusal_invariants(native,check):
    assert native[check] is True


def test_actual_native_graph_used_inside_particle_owner(native):
    r=native['initial_result'];assert r['epochs']==2
    assert r['proposal_work']['native_graph_calls']>0
    assert r['proposal_work']['proposal_draws']==800
    assert r['assurance']['proposal_scores_are_evidence'] is False
    assert r['assurance']['native_GP_PyG_qualification'] is False
    assert r['assurance']['certified_total_numerical_error'] is False


def test_all_revision_targets_retained_and_four_epochs_executed(native):
    assert len(native['revision_posterior_digests'])==4
    assert native['four_epoch_result']['epochs']==4
    assert not native['overall_u06_complete'] and native['programme_release']=='DENY_FULL_RELEASE'
