"""C4B kernel-cgroup-required extension to the C4 synthetic service.

No fallback to RLIMIT-only C4. Only a correctly delegated cgroup v2 host can
construct this class. Host capability is not malicious-code isolation and the
existing journal/posterior independently checked C3/C4 owner remains authoritative.
"""
from __future__ import annotations
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from .p1_c4_supervisor import SupervisedSyntheticService, Refusal, proc_start, boot_id, sha
from .p1_c4b_cgroup import CgroupV2, Limits

HOST='FFBBP_P1_C4B_CGROUP_HOST_POLICY_V1'


def load_policy():
    p=Path(__file__).resolve().parents[1]/'release/P1_C4B_HOST_POLICY_V1.json'
    if p.is_symlink() or not p.is_file():raise Refusal('C4B_HOST_POLICY_MISSING')
    data=p.read_bytes()
    q=json.loads(data)
    if (q.get('schema')!=HOST or q.get('source_class')!='SYNTHETIC' or
        q.get('real_source_permissions')!=0 or q.get('allow_c4_per_process_fallback') is not False or
        q.get('claim_ceiling')!='PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE' or
        q.get('required_controllers')!=['cpu','memory','pids'] or
        q.get('qualification')!='NOT_QUALIFIED_HOST_REQUIRED'):
        raise Refusal('C4B_HOST_POLICY_INVALID')
    limits=Limits(memory_max=q['memory_max_bytes'],cpu_quota_us=q['cpu_quota_us'],
                  cpu_period_us=q['cpu_period_us'],pids_max=q['pids_max'],
                  cpu_time_us=q['cpu_time_us_sampled_ceiling'],settle_timeout_s=q['settle_timeout_s']).validate()
    return q,hashlib.sha256(data).hexdigest(),limits


class CgroupSupervisedSyntheticService(SupervisedSyntheticService):
    def __init__(self,private_root,*,delegation_root):
        policy,policy_sha,limits=load_policy()
        # Mandatory REAL kernel preflight *before* creating any C3/C4 private database.
        cg=CgroupV2(Path(delegation_root),limits)
        super().__init__(private_root)
        if policy['admitted_profile']!=self.host_profile['admitted_profile'] or policy['inherits']!=self.host_profile['profile_id']:
            raise Refusal('C4B_PARENT_PROFILE_SUBSTITUTED')
        self.cgroups=cg
        self.cgroup_policy=policy
        self.cgroup_policy_sha=policy_sha
        self.entry=Path(__file__).resolve().parents[1]/'scripts/p1_c4b_cgroup_entry.sh'
        if self.entry.is_symlink() or not self.entry.is_file():raise Refusal('C4B_ENTRY_SCRIPT_UNPINNED')
        # The entry is invoked with /bin/sh; executable bits alone are not sufficient attestation.
        if not Path('/bin/sh').exists():raise Refusal('C4B_SHELL_UNAVAILABLE')

    def _ensure_no_orphans(self,job_id=None):
        for g in self.grants.rows():
            if (job_id is None or g['job_id']!=job_id) and self.cgroups.path(g['grant_id']).is_dir():
                # Including settled rows: a populated old leaf must never be ignored.
                if self.cgroups.populated(g['grant_id']):raise Refusal('C4B_LIVE_PROCESS_TREE_REQUIRES_OPERATOR')
                raise Refusal('C4B_STALE_CGROUP_REQUIRES_RECOVERY')
        super()._ensure_no_orphans(job_id)

    def _launch(self,gid,job_id,step,generation,deadline_ns):
        p=self.native_path(job_id)
        grant={'schema':'FFBBP_P1_C4_NATIVE_GRANT_V1','grant_id':gid,'job_id':job_id,
               'step':step,'expected_generation':generation,'native_path':str(p),
               'model_digest':self.card_sha}
        cwd=p.parent
        stdout_path=cwd/f'c4_{gid}.stdout';stderr_path=cwd/f'c4_{gid}.stderr'
        if stdout_path.exists() or stderr_path.exists():raise Refusal('C4B_OUTPUT_COLLISION')
        leaf=self.cgroups.create(gid)
        proc=None;reaped=None;stats=None;main_reason=None
        # Only the fixed shell launcher is executed before the kernel leaf is joined;
        # the native worker is never given its grant before kernel membership proof.
        try:
            fd1=os.open(stdout_path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,'O_NOFOLLOW',0),0o600)
            try:fd2=os.open(stderr_path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,'O_NOFOLLOW',0),0o600)
            except BaseException:os.close(fd1);raise
            with os.fdopen(fd1,'wb') as sout,os.fdopen(fd2,'wb') as serr:
                proc=subprocess.Popen(['/bin/sh',str(self.entry),str(leaf),
                            sys.executable,'-I','-u',str(self.worker_script)],
                            stdin=subprocess.PIPE,stdout=sout,stderr=serr,cwd=cwd,
                            env=self._child_env(),start_new_session=True,close_fds=True)
                started=proc_start(proc.pid)
                if started is None or boot_id() is None:raise Refusal('C4B_WORKER_IDENTITY_UNAVAILABLE')
                until=time.monotonic()+5
                while time.monotonic()<until:
                    if proc.poll() is not None:raise Refusal('C4B_PRE_GRANT_WORKER_EXITED')
                    if self.cgroups.verified_pid(gid,proc.pid):break
                    time.sleep(.02)
                else:raise Refusal('C4B_PRE_GRANT_CGROUP_JOIN_UNPROVEN')
                before=self.cgroups.stats(gid)
                self.grants.update(gid,'RUNNING',fields={'worker_pid':proc.pid,'worker_start':started,'boot_id':boot_id()},
                   details={'cgroup_leaf':gid,'cgroup_policy_sha256':self.cgroup_policy_sha,'attached_before_grant':True})
                if self.store.get(job_id)['cancel_requested']:
                    main_reason='CANCELLED';self.cgroups.kill(gid)
                else:
                    proc.stdin.write((json.dumps(grant,sort_keys=True,separators=(',',':'))+'\n').encode())
                    proc.stdin.flush()
                proc.stdin.close()
                start=time.monotonic_ns()
                wall_max=min(float(self.host_profile['max_wall_seconds_per_event']),
                    max(0,(deadline_ns-time.time_ns())/1e9))
                while main_reason is None:
                    try:pid,status,usage=os.wait4(proc.pid,os.WNOHANG)
                    except ChildProcessError as exc:raise Refusal('C4B_WORKER_REAP_LOST') from exc
                    if pid==proc.pid:reaped=(status,usage);break
                    if self.store.get(job_id)['cancel_requested']:main_reason='CANCELLED'
                    elif (time.monotonic_ns()-start)/1e9>wall_max:main_reason='WALL_EXCEEDED'
                    elif self.cgroups.stats(gid)['cpu_usage_usec']-before['cpu_usage_usec']>self.cgroups.limits.cpu_time_us:
                        main_reason='CPU_SAMPLED_CEILING_EXCEEDED'
                    if main_reason:self.cgroups.kill(gid)
                    else:time.sleep(.04)
                # Mandatory whole-tree teardown regardless of leader exit status.
                self.cgroups.kill(gid)
                if reaped is None:
                    _,status,usage=os.wait4(proc.pid,0)
                    reaped=(status,usage)
                self.cgroups.empty_or_refuse(gid)
                stats=self.cgroups.stats(gid)
                status,usage=reaped
                exitcode=os.waitstatus_to_exitcode(status)
                proc.returncode=exitcode
                wall=time.monotonic_ns()-start
            # Check output size *before* reading its bytes; no process can remain alive.
            if stdout_path.stat().st_size>=8192 or stderr_path.stat().st_size>=8192:
                raise Refusal('C4B_NATIVE_OUTPUT_LIMIT_EXCEEDED')
            ob=stdout_path.read_bytes(); eb=stderr_path.read_bytes()
            fields={'exit_code':exitcode,'wall_ns':wall,
                    'cpu_user_ns':int(usage.ru_utime*1e9),'cpu_system_ns':int(usage.ru_stime*1e9),
                    'max_rss_kib':int(usage.ru_maxrss),'reason':main_reason or ('EXIT_NONZERO' if exitcode else 'EXIT_ZERO')}
            self.cgroups.finish(gid)
            self.grants.update(gid,'STOPPED',fields=fields,details={
                'cgroup_policy_sha256':self.cgroup_policy_sha,'aggregate_cpu_usage_usec':stats['cpu_usage_usec']-before['cpu_usage_usec'],
                'memory_peak_bytes':stats['memory_peak_bytes'],'memory_oom_events':stats['memory_oom']-before['memory_oom'],
                'memory_oom_kills':stats['memory_oom_kill']-before['memory_oom_kill'],
                'pids_max_events':stats['pids_max_events']-before['pids_max_events'],
                'cgroup_empty_before_settlement':True,'stdout_sha256':sha(ob),'stderr_sha256':sha(eb)})
            if main_reason:raise Refusal('C4B_'+main_reason)
            if any(stats[k]<before[k] for k in ('cpu_usage_usec','memory_oom','memory_oom_kill','pids_max_events')):
                raise Refusal('C4B_KERNEL_COUNTER_ROLLBACK')
            if stats['cpu_usage_usec']-before['cpu_usage_usec']>self.cgroups.limits.cpu_time_us:
                raise Refusal('C4B_CPU_SAMPLED_CEILING_EXCEEDED')
            if stats['memory_peak_bytes']>self.cgroups.limits.memory_max:
                raise Refusal('C4B_MEMORY_PEAK_EXCEEDS_LIMIT')
            if stats['memory_oom']>before['memory_oom'] or stats['memory_oom_kill']>before['memory_oom_kill']:
                raise Refusal('C4B_MEMORY_OOM_BUDGET_VIOLATED')
            if stats['pids_max_events']>before['pids_max_events']:
                raise Refusal('C4B_PROCESS_COUNT_BUDGET_VIOLATED')
            if exitcode:raise Refusal('C4B_NATIVE_WORKER_NONZERO_EXIT')
            try:hint=json.loads(ob)
            except (ValueError,UnicodeDecodeError) as exc:raise Refusal('C4B_NATIVE_WORKER_HINT_INVALID') from exc
            if hint!={'schema':'FFBBP_P1_C4_CHILD_HINT_V1','grant_id':gid,
                      'generation':generation+1,'native_only':True}:
                raise Refusal('C4B_NATIVE_HINT_SUBSTITUTED')
            return fields
        except BaseException:
            # Do not erase any unverified live leaf or mark a successful native commit.
            if proc is not None and proc.stdin is not None and not proc.stdin.closed:
                # Refusal can occur before a grant is written. Closing the pipe
                # releases the descriptor and lets a waiting worker observe EOF.
                try:proc.stdin.close()
                except OSError:pass
            if self.cgroups.path(gid).is_dir():
                try:self.cgroups.kill(gid)
                except Exception:pass
            if proc is not None and proc.returncode is None:
                try:proc.wait(timeout=5)
                except (subprocess.TimeoutExpired,ChildProcessError):pass
            if self.cgroups.path(gid).is_dir():
                try:self.cgroups.finish(gid)
                except Exception:pass
            raise

    def recover(self,job_id):
        # A live cgroup cannot be reconciled from a dead *leader* PID alone.
        with self._execution_lock():
            for g in self.grants.rows():
                leaf=self.cgroups.path(g['grant_id'])
                if not leaf.is_dir():continue
                if self.cgroups.populated(g['grant_id']):raise Refusal('C4B_LIVE_PROCESS_TREE_REQUIRES_OPERATOR')
                self.cgroups.finish(g['grant_id'])
        return super().recover(job_id)

    def terminate_orphan(self,job_id,gid):
        """Explicit local operator action, not an implicit restart side effect."""
        with self._execution_lock():
            g=next((x for x in self.grants.rows(job_id) if x['grant_id']==gid),None)
            if g is None:raise Refusal('C4B_ORPHAN_GRANT_UNKNOWN')
            if g['state'] in ('SETTLED','RECONCILED','FAILED_NO_COMMIT','QUARANTINED'):
                raise Refusal('C4B_ORPHAN_GRANT_ALREADY_FINAL')
            if not self.cgroups.path(gid).is_dir():raise Refusal('C4B_ORPHAN_LEAF_MISSING')
            self.cgroups.kill(gid)
            self.cgroups.empty_or_refuse(gid)
            self.cgroups.finish(gid)
            # Preserve the intervention in the existing hash-chained grant audit.
            if g['state']=='RUNNING':
                self.grants.update(gid,'STOPPED',fields={'reason':'C4B_EXPLICIT_OPERATOR_KILL'},
                                   details={'operator_intervention':True,'cgroup_empty':True})
            elif g['state']=='PREPARED':
                self.grants.update(gid,'QUARANTINED',details={'operator_intervention':True,
                                   'pre_running_grant_unverified':True})
            # The C3 native journal must still be independently reconciled.
            return {'state':'KILLED_CGROUP_AWAITING_INDEPENDENT_RECOVERY','grant_id':gid,
                    'real_source_permissions':0,'full_release_allowed':False}

    def cancel(self,job_id,req):
        response=super().cancel(job_id,req)
        for g in self.grants.rows(job_id):
            if g['state']=='RUNNING' and self.cgroups.path(g['grant_id']).is_dir():
                self.cgroups.kill(g['grant_id'])
        return response

    def status(self,job_id):
        result=super().status(job_id)
        rows=self.grants.rows(job_id)
        # A merely PREPARED grant is not evidence of a worker attached to a leaf.
        attached=bool(rows) and all(g['worker_pid'] is not None and g['state']=='SETTLED' for g in rows)
        return {**result,'execution_profile':self.cgroup_policy['profile_id'],
                'cgroup_required':True,'cgroup_enforced':attached,
                'cgroup_scope':'TRUSTED_SYNTHETIC_HOST_ONLY',
                'host_independent_qualification':False,'real_source_permissions':0,
                'claim_ceiling':'PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'}
