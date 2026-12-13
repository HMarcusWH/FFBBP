"""Kernel-enforced limited Linux syscall denial; no generic sandbox claim."""
from __future__ import annotations
import copy,platform
import pytest
from ffbbp import d24bd_worker_guard as w,d24ba_native_joint as base,d24ba_isolated_ports as legacy

LINUX=platform.system()=='Linux'
@pytest.mark.skipif(not LINUX,reason='only Linux seccomp hosts')
def test_kernel_denies_five_syscall_categories():
    z=w.probe_guard()
    assert all(v=='EPERM' for v in z['probes'].values())
    assert z['guard']['deny_count']>=25
    assert z['guard']['loaded'] is True

@pytest.mark.skipif(not LINUX,reason='Linux-only guard')
@pytest.mark.parametrize('family',('C','O'))
@pytest.mark.parametrize('status',('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'))
def test_guarded_native_worker_conditional_likelihoods_checked_by_parent(family,status):
    case=base.native_case(family,status)
    z=w.guarded_factor(family,case)
    assert z['native_reference_checked'] is True
    assert z['factor']['posterior_permission'] is False
    assert z['security_scope']=='LIMITED_KERNEL_SYSCALL_DENIAL_ONLY'
    assert legacy.verify_proposal(z['factor'],family,case)

@pytest.mark.parametrize('family',('HG','CC','ALL',''))
def test_worker_rejects_nonregistered_family(family):
    with pytest.raises(base.Refusal):w.guarded_factor(family,{})


def test_worker_source_hash_mismatch_fails_closed(monkeypatch):
    monkeypatch.setattr(w,'WORKER_SOURCE_SHA256','00'*32)
    with pytest.raises(base.Refusal,match='content pin'):
        w.probe_guard()

@pytest.mark.skipif(not LINUX,reason='Linux-only')
def test_worker_refuses_wrong_model_source_without_using_forged_factor():
    c=copy.deepcopy(base.native_case('C'))
    c['source_sha256']='0'*64
    with pytest.raises(base.Refusal):w.guarded_factor('C',c)

@pytest.mark.skipif(not LINUX,reason='Linux-only')
def test_guard_does_not_claim_full_os_isolation():
    z=w.probe_guard()
    assert z['guard']['claim']==w.CLAIM
    assert 'NOT_FULL_SANDBOX' in z['guard']['claim']
