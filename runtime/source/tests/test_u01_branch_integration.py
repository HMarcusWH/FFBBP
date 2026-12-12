"""U01 source adoption and semantic isolation. No new likelihood or release authority."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MATH = json.loads((ROOT / 'release/U01_PARENT_R84_SOURCE_MAP.json').read_text())
PRODUCT = json.loads((ROOT / 'release/U01_PARENT_C4B_SOURCE_MAP.json').read_text())
LEDGER = json.loads((ROOT / 'release/CURRENT_BRANCH_DISPOSITION.json').read_text())


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit_head(service):
    from contextlib import closing
    with closing(service.store.db()) as db:
        return service.store.head(db)


def case():
    return json.loads((ROOT / 'research_cases/R80_CASE_02_JOINT_GCO_NO_H_MARKS.json').read_text())


@pytest.fixture
def service(tmp_path):
    from ffbbp.p1_c3_service import SyntheticService
    root = tmp_path / 'legacy-private'
    root.mkdir(mode=0o700)
    root.chmod(0o700)
    return SyntheticService(root)


def test_all_2724_mathematical_source_paths_are_unchanged():
    assert len(MATH) == 2724
    assert all(sha(ROOT / path) == expected for path, expected in MATH.items())


def test_all_62_product_additions_are_exact_and_conflict_is_explicit():
    additions = set(PRODUCT) - set(MATH)
    conflicts = {p for p in PRODUCT.keys() & MATH.keys() if PRODUCT[p] != MATH[p]}
    assert len(additions) == 62
    assert conflicts == {'tools/verify_d24bn_independent.py'}
    assert all(sha(ROOT / path) == PRODUCT[path] for path in additions if path != 'tests/test_d24bn_trace_order_regression.py')
    original = (ROOT / 'tests/test_d24bn_trace_order_regression.py').read_text().replace('from tools.verify_d24bn_issued_context import CASES, check_one, Reject', 'from tools.verify_d24bn_independent import CASES, check_one, Reject')
    assert hashlib.sha256(original.encode()).hexdigest() == PRODUCT['tests/test_d24bn_trace_order_regression.py']
    assert sha(ROOT / next(iter(conflicts))) == MATH[next(iter(conflicts))]
    assert {r['path'] for r in LEDGER['product_path_decisions']} == additions


def test_canonical_backlog_acceptance_and_release_guard_are_unchanged():
    for path in ('release/FULL_BACKLOG_CANONICAL.json',
                 'release/P0_ACCEPTANCE_REGISTER.json', 'tools/p0_release_coverage_guard.py'):
        assert sha(ROOT / path) == MATH[path]


def test_model_registries_are_distinct_not_implicitly_fused():
    from ffbbp import p1_c1_contracts as L
    from ffbbp import p1p2_r81_dispatch as D
    legacy = L.build_matrix()
    current = D.capabilities()
    assert len(legacy['registered_profiles']) == 5
    assert len(current['profiles']) == 5
    legacy_ids = {p['profile_id'] for p in legacy['registered_profiles']}
    current_ids = {p['profile_id'] for p in current['profiles']}
    assert legacy_ids.isdisjoint(current_ids)
    assert current['cross_profile_fusion'] is False
    assert legacy['no_cross_profile_evidence_product'] is True
    assert LEDGER['cross_profile_fusion'] is False


@pytest.mark.parametrize('index', range(5))
def test_legacy_service_refuses_every_current_research_profile_without_committing(service, index):
    from ffbbp import p1p2_r81_dispatch as D
    from ffbbp.p1_c3_service import Refusal
    req = service.make_request()
    req['profile_id'] = D.capabilities()['profiles'][index]['profile_id']
    before = audit_head(service)
    with pytest.raises(Refusal, match='C3_UNREGISTERED_PROFILE_OR_MODEL'):
        service.submit(req)
    assert audit_head(service) == before


def test_legacy_service_cannot_accept_current_owner_digest(service):
    from ffbbp import p1p2_r81_transaction as T
    from ffbbp.p1_c3_service import Refusal
    req = service.make_request()
    req['model_digest'] = T.profile_identity()
    before = audit_head(service)
    with pytest.raises(Refusal, match='C3_UNREGISTERED_PROFILE_OR_MODEL'):
        service.submit(req)
    assert audit_head(service) == before


def test_current_dispatch_refuses_legacy_profile_before_database_creation(tmp_path):
    from ffbbp import p1p2_r81_dispatch as D
    from ffbbp.p1_c3_service import PROFILE
    path = tmp_path / 'wrong-law.sqlite'
    with pytest.raises(D.Refusal, match='R81_UNKNOWN_PROFILE'):
        D.Broker.initialize(path, case(), PROFILE)
    assert not path.exists()


@pytest.mark.parametrize('field,value', [('source_class', 'REAL'),
                                         ('partition', 'CONFIRMATION'),
                                         ('claim_scope', 'FULL_RELEASE')])
def test_legacy_coexistence_does_not_create_new_authority(service, field, value):
    from ffbbp.p1_c3_service import Refusal
    req = service.make_request()
    req[field] = value
    before = audit_head(service)
    with pytest.raises(Refusal):
        service.submit(req)
    assert audit_head(service) == before


def test_current_owner_retains_full_functional_distribution_in_combined_tree(tmp_path):
    from ffbbp import p1p2_r81_transaction as T
    from ffbbp.p1_c3_service import SyntheticService
    root = tmp_path / 'legacy-private'
    root.mkdir(mode=0o700)
    root.chmod(0o700)
    s = SyntheticService(root)
    before = audit_head(s)
    j = T.Transaction.initialize(tmp_path / 'current.sqlite', case())
    try:
        j.run(j.token())
        posterior = j.inspect()['posterior']
        assert posterior['journal_functional_schema'] == 'FFBBP_R81_FULL_POISSON_TILTED_GAUSSIAN_ORIGIN_DENSITY_V1'
        assert posterior['unconditional_gaussian_posterior_claim'] is False
        assert posterior['components']
        for component in posterior['components']:
            assert {'gaussian_base_mean', 'gaussian_base_covariance', 'functional_tilt'} <= component.keys()
        assert j.verify(j.anchor())['full_functional_snapshots_recomputed'] == 1
        assert j.token()['programme_release'] == 'DENY_FULL_RELEASE'
    finally:
        j.close()
    assert audit_head(s) == before


def test_current_database_cannot_be_opened_as_legacy_profile(tmp_path):
    from ffbbp import p1p2_r81_transaction as T
    from ffbbp import p1p2_r81_dispatch as D
    from ffbbp.p1_c3_service import PROFILE
    p = tmp_path / 'current.sqlite'
    j = T.Transaction.initialize(p, case())
    j.close()
    original = sha(p)
    with pytest.raises(D.Refusal, match='R81_CROSS_PROFILE_JOURNAL'):
        D.Broker.open(p, PROFILE)
    assert sha(p) == original


def test_explicit_cgroup_host_admission_does_not_fall_back(tmp_path):
    from ffbbp.p1_c4b_supervisor import CgroupSupervisedSyntheticService, load_policy
    policy, _, _ = load_policy()
    assert policy['allow_c4_per_process_fallback'] is False
    assert policy['qualification'] == 'NOT_QUALIFIED_HOST_REQUIRED'
    fake = tmp_path / 'not-a-kernel-cgroup'
    fake.mkdir()
    service_root = tmp_path / 'must-not-create-service'
    with pytest.raises(ValueError):
        CgroupSupervisedSyntheticService(service_root, delegation_root=fake)
    assert not service_root.exists()


def test_release_guard_preserved_and_still_denies():
    from tools.p0_release_coverage_guard import check
    raw = (ROOT / 'release/FULL_BACKLOG_CANONICAL.json').read_bytes()
    acceptance = json.loads((ROOT / 'release/P0_ACCEPTANCE_REGISTER.json').read_text())
    result = check(json.loads(raw), raw, acceptance)
    assert result['result'] == 'DENY_FULL_RELEASE'
    assert result['original68_covered_by_register'] == 68
    assert result['supplements_covered'] == 6
    assert result['is_scientific_certification'] is False


def test_upstream_numerical_gap_not_promoted_by_adoption():
    current = LEDGER['surfaces']['current_mathematical']
    assert current['numerical_scope'] == 'CONDITIONAL_DOWNSTREAM_BOUNDS_ONLY'
    assert current['upstream_mass_and_conditioning_certified'] is False
    assert current['legacy_c3_job_migration_implemented'] is False
    assert LEDGER['programme_release'] == 'DENY_FULL_RELEASE'


from tools.verify_d24bn_issued_context import check_one as issued_context_review


@pytest.mark.parametrize('index', [0, 1])
def test_selected_reviewer_with_authenticated_sequential_context(index):
    from tools.verify_d24bn_independent import CASES
    certs = ROOT / 'evidence/d24bn_multi_origin'
    # Deliberately leave a warmed cache before the reviewed invocation.
    issued_context_review(ROOT, certs, CASES[1])
    report = issued_context_review(ROOT, certs, CASES[index])
    assert report['native_source_calls_reproduced'] is True
    assert report['whole_history_rounding_or_TV_certified'] is False


def test_authenticated_trace_primer_rejects_forged_predecessor(tmp_path):
    from tools.verify_d24bn_independent import CASES, Reject
    certs = ROOT / 'evidence/d24bn_multi_origin'
    for which in CASES:
        obj = json.loads((certs / f'{which}.D24BN_CERT.json').read_text())
        if which == CASES[0]:
            obj['source_owner_sha256']['ffbbp/continuous_influence.py'] = '0' * 64
        (tmp_path / f'{which}.D24BN_CERT.json').write_text(json.dumps(obj))
    with pytest.raises(Reject):
        issued_context_review(ROOT, tmp_path, CASES[1])


def test_authenticated_trace_primer_does_not_hide_missing_target_probes(tmp_path):
    from tools.verify_d24bn_independent import CASES, Reject
    certs = ROOT / 'evidence/d24bn_multi_origin'
    for which in CASES:
        obj = json.loads((certs / f'{which}.D24BN_CERT.json').read_text())
        if which == CASES[1]:
            obj['math_log_log1p_lgamma_native_argument_probes'] = []
        (tmp_path / f'{which}.D24BN_CERT.json').write_text(json.dumps(obj))
    with pytest.raises(Reject):
        issued_context_review(ROOT, tmp_path, CASES[1])


def test_sequential_adapter_rejects_unknown_case(tmp_path):
    from tools.verify_d24bn_issued_context import Reject
    with pytest.raises(Reject, match='unknown original case'):
        issued_context_review(ROOT, tmp_path, 'NOT_AN_ISSUED_CASE')


def test_sequential_adapter_rejects_unavailable_predecessor(tmp_path):
    from tools.verify_d24bn_issued_context import CASES
    (tmp_path / f'{CASES[1]}.D24BN_CERT.json').write_bytes((ROOT / 'evidence/d24bn_multi_origin' / f'{CASES[1]}.D24BN_CERT.json').read_bytes())
    with pytest.raises(FileNotFoundError):
        issued_context_review(ROOT, tmp_path, CASES[1])


def test_sequential_adapter_refuses_background_thread():
    from concurrent.futures import ThreadPoolExecutor
    from tools.verify_d24bn_issued_context import CASES, Reject
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(issued_context_review, ROOT, ROOT / 'evidence/d24bn_multi_origin', CASES[0])
        with pytest.raises(Reject, match='sequential main-thread only'):
            future.result()
