"""C4B host-gate and kernel-contract tests; fake files are NEVER host qualification."""
from __future__ import annotations
import json,os,subprocess,sys,time
from pathlib import Path
import pytest
from ffbbp.p1_c3_store import Refusal
from ffbbp.p1_c4b_cgroup import CgroupV2,Limits,find_cgroup2_mount,parse_fields,_read,_write
from ffbbp.p1_c4b_supervisor import load_policy,CgroupSupervisedSyntheticService

SRC=Path(__file__).resolve().parents[1]

def limits():return load_policy()[2]

def test_policy_is_not_full_release():
 q,hash_,lim=load_policy()
 assert len(hash_)==64
 assert q['source_class']=='SYNTHETIC' and q['real_source_permissions']==0
 assert q['allow_c4_per_process_fallback'] is False
 assert q['qualification']=='NOT_QUALIFIED_HOST_REQUIRED'
 assert q['claim_ceiling']=='PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'
 assert lim.memory_max==3221225472 and lim.pids_max==32

@pytest.mark.parametrize('args,expected',[
 ({'memory_max':True},'TYPE'),({'cpu_quota_us':0},'CPU_RATE'),
 ({'pids_max':0},'PIDS_LIMIT'),({'cpu_time_us':100},'CPU_TIME'),
 ({'memory_max':1},'MEMORY_LIMIT'),({'settle_timeout_s':0},'SETTLE_TIMEOUT'),
])
def test_bad_budget_refused(args,expected):
 data=vars(limits()).copy();data.update(args)
 with pytest.raises(Refusal,match=expected):Limits(**data).validate()

def test_mount_ro_and_rw_identification():
 raw='21 20 0:41 / /sys/fs/cgroup ro,nosuid,nodev - cgroup2 cgroup rw\n'+\
     '22 21 0:42 / /sys/fs/cgroup/delegated rw,nosuid,nodev - cgroup2 cgroup rw'
 assert find_cgroup2_mount(raw,Path('/sys/fs/cgroup/a'))==(Path('/sys/fs/cgroup'),False)
 assert find_cgroup2_mount(raw,Path('/sys/fs/cgroup/delegated/a'))==(Path('/sys/fs/cgroup/delegated'),True)
 with pytest.raises(Refusal,match='MOUNT_MISSING'):find_cgroup2_mount(raw,Path('/var/tmp'))

def test_counters_duplicate_and_negative_refused():
 assert parse_fields('usage_usec 22\nuser_usec 5\n')=={'usage_usec':22,'user_usec':5}
 for bad in ['usage_usec 22\nusage_usec 22','usage_usec -1','usage_usec','nan 2 3']:
  with pytest.raises(Refusal,match='COUNTER_INVALID'):parse_fields(bad)

def test_gid_path_traversal_and_unsafe_name_refused(tmp_path):
 c=CgroupV2.__new__(CgroupV2);c.root=tmp_path
 for bad in ('../stuff','grant-abc','grant-'+'z'*32,'', 'grant-'+'0'*32+'/x'):
  with pytest.raises(Refusal,match='GRANT_ID'):c.path(bad)
 assert c.path('grant-'+'0'*32)==tmp_path/('grant-'+'0'*32)

def test_kernel_stats_from_simulated_files(tmp_path):
 """Pure contract parser, not a kernel/cgroup qualification."""
 c=CgroupV2.__new__(CgroupV2);c.root=tmp_path;c.limits=limits();gid='grant-'+'1'*32
 p=c.path(gid);p.mkdir()
 (p/'cpu.stat').write_text('usage_usec 1234\nuser_usec 1200\n')
 (p/'memory.events').write_text('low 0\nhigh 0\nmax 0\noom 0\noom_kill 0\n')
 (p/'pids.events').write_text('max 0\n')
 (p/'memory.peak').write_text('7654321\n')
 (p/'cgroup.events').write_text('populated 1\nfrozen 0\n')
 (p/'cgroup.procs').write_text('123\n')
 assert c.stats(gid)=={'cpu_usage_usec':1234,'memory_peak_bytes':7654321,
                      'memory_oom':0,'memory_oom_kill':0,'pids_max_events':0}
 assert c.populated(gid)
 assert c.verified_pid(gid,123) and not c.verified_pid(gid,222)
 (p/'cgroup.events').write_text('populated 0\n')
 c.empty_or_refuse(gid)

def test_missing_counter_refused(tmp_path):
 c=CgroupV2.__new__(CgroupV2);c.root=tmp_path;c.limits=limits();gid='grant-'+'2'*32
 p=c.path(gid);p.mkdir()
 (p/'cpu.stat').write_text('user_usec 3\n');(p/'memory.events').write_text('oom 0\noom_kill 0\n')
 (p/'pids.events').write_text('max 0\n');(p/'memory.peak').write_text('1')
 with pytest.raises(Refusal,match='REQUIRED_FIELD'):c.stats(gid)

def test_symlink_control_refused(tmp_path):
 p=tmp_path/'kernel';p.symlink_to(tmp_path/'target')
 with pytest.raises(Refusal,match='SYMLINK'):_read(p)
 with pytest.raises(Refusal,match='SYMLINK'):_write(p,'1')

def test_existing_leaf_collision_refused(tmp_path):
 c=CgroupV2.__new__(CgroupV2);c.root=tmp_path;c.limits=limits()
 gid='grant-'+'3'*32;c.path(gid).mkdir()
 with pytest.raises(Refusal,match='STALE_OR_COLLIDING'):c.create(gid)

def test_direct_source_mutation_refused_by_admission(tmp_path):
 root=tmp_path/'private'
 with pytest.raises(Refusal,match='CGROUP|DELEGATION|MOUNT'):
  CgroupSupervisedSyntheticService(root,delegation_root=tmp_path)
 assert not root.exists()  # Preflight precedes all DB and grant creation.

def test_current_host_cgroup_path_reports_strict_gate():
 # On the present read-only cgroup mount, admission MUST fail. On a delegated
 # external host, a fresh unrelated cgroup path still cannot be admitted.
 root=Path('/sys/fs/cgroup')
 if root.is_dir():
  with pytest.raises(Refusal,match='READ_ONLY|CONTROLLERS|DELEGATION|PROBE|WRITE|PROCESSES'):
   CgroupV2(root,limits())

def test_cgroup_entry_joins_before_running_payload(tmp_path):
 # A regular file models only the command order; it is not a cgroup.
 leaf=tmp_path/'simulated';leaf.mkdir();(leaf/'cgroup.procs').write_text('')
 child=subprocess.run(['/bin/sh',str(SRC/'scripts/p1_c4b_cgroup_entry.sh'),str(leaf),
      sys.executable,'-c','import os; print(os.getpid())'],text=True,capture_output=True,timeout=8)
 assert child.returncode==0,child.stderr
 assert child.stdout.strip()==(leaf/'cgroup.procs').read_text().strip()

def test_cgroup_entry_fails_without_kernel_join_path(tmp_path):
 child=subprocess.run(['/bin/sh',str(SRC/'scripts/p1_c4b_cgroup_entry.sh'),str(tmp_path/'missing'),
       sys.executable,'-c','print("MUST_NOT_EXECUTE")'],text=True,capture_output=True,timeout=8)
 assert child.returncode and 'MUST_NOT_EXECUTE' not in child.stdout

def test_status_refusal_does_not_infer_host_release():
 q,_,_=load_policy()
 assert 'multitenant-isolation' in q['not_provided']
 assert 'malicious-code-confinement' in q['not_provided']
