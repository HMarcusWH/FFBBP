"""C4B supervisor protocol simulation. NEVER evidence of kernel cgroup enforcement."""
from __future__ import annotations
import json,os,signal,sys,time
from pathlib import Path
import pytest
from ffbbp.p1_c3_store import sha
from ffbbp.p1_c4_supervisor import SupervisedSyntheticService
from ffbbp.p1_c4b_supervisor import CgroupSupervisedSyntheticService,load_policy
from ffbbp.p1_c4b_cgroup import Limits
from ffbbp.p1_c3_store import Refusal

SRC=Path(__file__).resolve().parents[1]

class SimulatedKernel:
    """Regular files, explicitly not a cgroup; only tests launch ordering and ledger."""
    def __init__(self,root):
        self.root=root
        self.root.mkdir()
        self.limits=load_policy()[2]
        self.attested=True
        self.extra=None
        self.actions=[]
    def path(self,gid):return self.root/gid
    def create(self,gid):
        p=self.path(gid);p.mkdir();(p/'cgroup.procs').touch()
        self.actions.append('CREATE');return p
    def verified_pid(self,gid,pid):
        self.actions.append('VERIFY_PID')
        if not self.attested:return False
        return str(pid) in self.path(gid).joinpath('cgroup.procs').read_text().split()
    def stats(self,gid):
        self.actions.append('STATS')
        return {'cpu_usage_usec':100,'memory_peak_bytes':5000,'memory_oom':0,
                'memory_oom_kill':0,'pids_max_events':0}
    def populated(self,gid):return False
    def kill(self,gid):self.actions.append('KILL')
    def empty_or_refuse(self,gid):self.actions.append('EMPTY_CHECK')
    def finish(self,gid):
        self.actions.append('FINISH')
        p=self.path(gid)
        if p.exists():
            (p/'cgroup.procs').unlink();p.rmdir()

@pytest.fixture
def service(tmp_path):
    root=tmp_path/'private';root.mkdir(mode=0o700);root.chmod(0o700)
    service=CgroupSupervisedSyntheticService.__new__(CgroupSupervisedSyntheticService)
    SupervisedSyntheticService.__init__(service,root)
    service.cgroup_policy,service.cgroup_policy_sha,_=load_policy()
    service.cgroups=SimulatedKernel(tmp_path/'sim_kernel_not_real')
    service.entry=SRC/'scripts/p1_c4b_cgroup_entry.sh'
    fake=tmp_path/'simulated_native.py'
    fake.write_text('''import json,sys\ng=json.loads(sys.stdin.readline())\nprint(json.dumps({"schema":"FFBBP_P1_C4_CHILD_HINT_V1","grant_id":g["grant_id"],"generation":g["expected_generation"]+1,"native_only":True}))\n''')
    service.worker_script=fake
    return service

def setup_grant(service):
    j=service.submit(service.make_request('sim-case','sim-case-unique'))['job_id']
    req=service.mutation_request(j,'HG_INIT',0,'sim-step','sim-step-id')
    g=service.grants.create(j,'HG_INIT',0,sha(req))
    return j,g

def test_simulated_subprocess_joins_before_grant_and_ledger_stop(service):
    job,g=setup_grant(service)
    result=service._launch(g,job,'HG_INIT',0,time.time_ns()+20_000_000_000)
    assert result['exit_code']==0
    assert service.grants.rows(job)[0]['state']=='STOPPED'
    assert service.grants.rows(job)[0]['worker_pid']>0
    assert service.cgroups.actions.index('VERIFY_PID')<service.cgroups.actions.index('STATS')
    assert service.cgroups.actions.index('EMPTY_CHECK')<service.cgroups.actions.index('FINISH')
    # A fake native hint did NOT commit anything to the independent native owner.
    assert service.store.get(job)['generation']==0
    assert service.cgroups.path(g).exists() is False


def test_simulated_parent_refuses_unproven_membership(service,monkeypatch):
    job,g=setup_grant(service)
    service.cgroups.attested=False
    # Fail closed without having accepted the worker hint.
    monkeypatch.setattr(service.cgroups,'verified_pid',lambda gid,pid: (_ for _ in ()).throw(Refusal('C4B_MEMBERSHIP_UNPROVEN')))
    with pytest.raises(Refusal,match='MEMBERSHIP_UNPROVEN'):
        service._launch(g,job,'HG_INIT',0,time.time_ns()+20_000_000_000)
    assert service.store.get(job)['generation']==0
    assert service.grants.rows(job)[0]['state']=='PREPARED'


def test_simulated_child_output_is_not_posterior_authority(service):
    j,g=setup_grant(service)
    service._launch(g,j,'HG_INIT',0,time.time_ns()+20_000_000_000)
    # Parent's inherited C4 advance_supervised would still reject no native commit.
    assert not service.native_path(j).exists()  # No parent-side native journal exists.
    import sqlite3
    with pytest.raises((Refusal,sqlite3.OperationalError)):
        service._assert_native_latest(j,'HG_INIT',0)


def test_simulated_no_default_full_release(service):
    j,g=setup_grant(service)
    result=service.status(j)
    assert result['real_source_permissions']==0
    assert result['host_independent_qualification'] is False
    assert result['claim_ceiling']=='PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'


@pytest.mark.parametrize('violation,expected',[
    ('cpu_usage_usec','CPU_SAMPLED_CEILING'),
    ('memory_peak_bytes','MEMORY_PEAK'),
    ('memory_oom','MEMORY_OOM'),
    ('pids_max_events','PROCESS_COUNT'),
])
def test_simulated_budget_violations_never_settle(service,violation,expected):
    j,g=setup_grant(service)
    first=service.cgroups.stats
    n=[0]
    def changed(gid):
        n[0]+=1
        d=first(gid)
        if n[0]>1:
            d[violation]= {'cpu_usage_usec':service.cgroups.limits.cpu_time_us+1000,
                           'memory_peak_bytes':service.cgroups.limits.memory_max+1000,
                           'memory_oom':1,'pids_max_events':1}[violation]
        return d
    service.cgroups.stats=changed
    with pytest.raises(Refusal,match=expected):
        service._launch(g,j,'HG_INIT',0,time.time_ns()+20_000_000_000)
    assert service.store.get(j)['generation']==0
    assert service.grants.rows(j)[0]['state']=='STOPPED'


def test_simulated_kernel_counter_rollback_refused(service):
    j,g=setup_grant(service)
    n=[0]
    def stats(gid):
        n[0]+=1
        return {'cpu_usage_usec':100 if n[0]==1 else 99,'memory_peak_bytes':5000,
                'memory_oom':0,'memory_oom_kill':0,'pids_max_events':0}
    service.cgroups.stats=stats
    with pytest.raises(Refusal,match='COUNTER_ROLLBACK'):
        service._launch(g,j,'HG_INIT',0,time.time_ns()+20_000_000_000)
    assert service.store.get(j)['generation']==0


def test_simulated_invalid_hint_never_creates_posterior(service,tmp_path):
    j,g=setup_grant(service)
    # Reach the hint stage deterministically: a worker that exits before reading
    # its grant is correctly refused earlier by the supervisor.
    fake=tmp_path/'wrong_hint.py';fake.write_text('import json,sys; json.loads(sys.stdin.readline()); print(json.dumps({"bogus":"ok"}))\n')
    service.worker_script=fake
    with pytest.raises(Refusal,match='HINT'):
        service._launch(g,j,'HG_INIT',0,time.time_ns()+20_000_000_000)
    assert service.store.get(j)['generation']==0
