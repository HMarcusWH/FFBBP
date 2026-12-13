"""FFBBP P1-C4 trusted-local synthetic subprocess supervisor.

The C3 job ledger retains result authority; workers are fixed-purpose native
producers and *cannot* directly finish C3 jobs through this interface. Uses
Linux per-process RLIMITs and process groups, not malicious-code confinement,
cgroups, independent keys, real-source admission or external trusted time.
"""
from __future__ import annotations
import contextlib,fcntl,hashlib,json,os,resource,signal,sqlite3,subprocess,sys,time
from pathlib import Path
from .p1_c3_service import SyntheticService, PROFILE, STEPS, Refusal, sha, CLAIM
from .p1_c4_ledger import GrantLedger, FINISHED

HOST='FFBBP_P1_C4_LOCAL_HOST_PROFILE_V1'
GRANT_SCHEMA='FFBBP_P1_C4_NATIVE_GRANT_V1'


def proc_start(pid):
    """Record /proc starttime so a reused PID is never killed by mistake."""
    try:
        s=Path(f'/proc/{pid}/stat').read_text()
        fields=s.rsplit(')',1)[1].split()
        return fields[19] if fields[0]!='Z' else None
    except (FileNotFoundError,ProcessLookupError,PermissionError,IndexError):return None


def boot_id():
    try:return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    except (OSError,ValueError):return None


def still_live(grant):
    if grant['worker_pid'] is None:return False
    if grant['boot_id']!=boot_id() or not grant['boot_id']:return False
    return proc_start(grant['worker_pid'])==grant['worker_start']


def stop_group(grant,signum):
    if not still_live(grant):return False
    try:
        if os.getpgid(grant['worker_pid'])!=grant['worker_pid']:return False
        os.killpg(grant['worker_pid'],signum);return True
    except (ProcessLookupError,PermissionError):return False


class SupervisedSyntheticService(SyntheticService):
    def __init__(self,private_root):
        if sys.platform!='linux' or not hasattr(os,'wait4'):
            raise Refusal('C4_LINUX_NATIVE_HOST_REQUIRED')
        super().__init__(private_root)
        profile_path=Path(__file__).resolve().parents[1]/'release/P1_C4_LOCAL_HOST_PROFILE.json'
        if profile_path.is_symlink() or not profile_path.is_file():raise Refusal('C4_HOST_PROFILE_MISSING')
        data=profile_path.read_bytes()
        profile=json.loads(data)
        if profile.get('schema')!=HOST or profile.get('admitted_profile')!=PROFILE or profile.get('source_class')!='SYNTHETIC' or profile.get('real_source_permissions')!=0 or profile.get('max_concurrency')!=1:
            raise Refusal('C4_HOST_PROFILE_OUT_OF_SCOPE')
        if profile.get('require_no_new_privs') is not True or profile.get('process_group_kill') is not True or profile.get('clear_environment') is not True:
            raise Refusal('C4_REQUIRED_LOCAL_CONTROLS_MISSING')
        self.host_profile=profile
        self.profile_sha=hashlib.sha256(data).hexdigest()
        self.grants=GrantLedger(self.store.root,self.profile_sha)
        self.lock_path=self.store.root/'c4_execution.lock'
        if self.lock_path.is_symlink():raise Refusal('C4_LOCK_SYMLINK')
        flags=os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0)
        fd=os.open(self.lock_path,flags,0o600);os.close(fd)
        if self.lock_path.stat().st_mode&0o077:raise Refusal('C4_LOCK_NOT_PRIVATE')
        self.worker_script=Path(__file__).resolve().parents[1]/'scripts/p1_c4_native_worker.py'
        if not self.worker_script.is_file() or self.worker_script.is_symlink():
            raise Refusal('C4_WORKER_SCRIPT_NOT_PINNED')

    @contextlib.contextmanager
    def _execution_lock(self):
        fd=os.open(self.lock_path,os.O_RDWR|getattr(os,'O_NOFOLLOW',0))
        try:
            try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError as exc:raise Refusal('C4_CONCURRENCY_BUDGET_EXHAUSTED') from exc
            yield
        finally:
            fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)

    def _ensure_no_orphans(self,job_id=None):
        for grant in self.grants.active():
            if still_live(grant):raise Refusal('C4_UNRECONCILED_LIVE_WORKER')
            if job_id is None or grant['job_id']!=job_id:
                raise Refusal('C4_UNRECONCILED_GRANT_REQUIRES_RECOVERY')

    def _child_env(self):
        # No bearer token, source keys, inherited PYTHONPATH, or HTTP environment.
        return {'PATH':'/usr/bin:/bin','HOME':'/nonexistent','LANG':'C.UTF-8',
                'PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1',
                'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1',
                'NUMEXPR_NUM_THREADS':'1','FFBBP_C4_PROFILE_SHA256':self.profile_sha}

    def _launch(self,gid,job_id,step,generation,deadline_ns):
        p=self.native_path(job_id)
        grant={'schema':GRANT_SCHEMA,'grant_id':gid,'job_id':job_id,
               'step':step,'expected_generation':generation,'native_path':str(p),
               'model_digest':self.card_sha}
        cwd=p.parent
        stdout_path=cwd/f'c4_{gid}.stdout';stderr_path=cwd/f'c4_{gid}.stderr'
        if stdout_path.exists() or stderr_path.exists():raise Refusal('C4_OUTPUT_COLLISION')
        fd1=os.open(stdout_path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        fd2=os.open(stderr_path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        proc=None
        try:
            with os.fdopen(fd1,'wb') as sout,os.fdopen(fd2,'wb') as serr:
                proc=subprocess.Popen([sys.executable,'-I','-u',str(self.worker_script)],
                   stdin=subprocess.PIPE,stdout=sout,stderr=serr,cwd=cwd,
                   env=self._child_env(),start_new_session=True,close_fds=True)
                # Worker blocks on stdin: PID/starttime is durable before grant delivery.
                started=proc_start(proc.pid)
                if started is None or boot_id() is None:
                    os.killpg(proc.pid,signal.SIGKILL)
                    raise Refusal('C4_WORKER_START_IDENTITY_UNAVAILABLE')
                self.grants.update(gid,'RUNNING',fields={'worker_pid':proc.pid,
                   'worker_start':started,'boot_id':boot_id()},details={'grant_sha':sha(grant)})
                if self.store.get(job_id)['cancel_requested']:
                    os.killpg(proc.pid,signal.SIGTERM)
                else:
                    proc.stdin.write((json.dumps(grant,sort_keys=True,separators=(',',':'))+'\n').encode())
                    proc.stdin.flush()
                proc.stdin.close()
                start=time.monotonic_ns()
                timedout=False;was_cancelled=False
                hard_seconds=min(float(self.host_profile['max_wall_seconds_per_event']),
                       max(0,(deadline_ns-time.time_ns())/1e9))
                reaped=None
                while True:
                    try:pid,waitstatus,usage=os.wait4(proc.pid,os.WNOHANG)
                    except ChildProcessError:
                        raise Refusal('C4_WORKER_REAP_LOST')
                    if pid==proc.pid:
                        reaped=(waitstatus,usage);break
                    if self.store.get(job_id)['cancel_requested']:
                        was_cancelled=True;stop_group({'worker_pid':proc.pid,'worker_start':started,'boot_id':boot_id()},signal.SIGTERM)
                        break
                    if (time.monotonic_ns()-start)/1e9>hard_seconds:
                        timedout=True;stop_group({'worker_pid':proc.pid,'worker_start':started,'boot_id':boot_id()},signal.SIGTERM)
                        break
                    time.sleep(.04)
                if reaped is None:
                    grace=float(self.host_profile['term_grace_seconds'])
                    until=time.monotonic()+grace
                    while time.monotonic()<until:
                        pid,waitstatus,usage=os.wait4(proc.pid,os.WNOHANG)
                        if pid==proc.pid:reaped=(waitstatus,usage);break
                        time.sleep(.02)
                    if reaped is None:
                        stop_group({'worker_pid':proc.pid,'worker_start':started,'boot_id':boot_id()},signal.SIGKILL)
                        _,waitstatus,usage=os.wait4(proc.pid,0)
                        reaped=(waitstatus,usage)
                # Any descendants in the same process group are terminated.
                stop_group({'worker_pid':proc.pid,'worker_start':started,'boot_id':boot_id()},signal.SIGKILL)
                waitstatus,usage=reaped
                exitcode=os.waitstatus_to_exitcode(waitstatus)
                proc.returncode=exitcode
                wall=time.monotonic_ns()-start
            ob=stdout_path.read_bytes();eb=stderr_path.read_bytes()
            fields={'exit_code':exitcode,'wall_ns':wall,
                  'cpu_user_ns':int(usage.ru_utime*1e9),
                  'cpu_system_ns':int(usage.ru_stime*1e9),
                  'max_rss_kib':int(usage.ru_maxrss),
                  'reason':'TIMEOUT' if timedout else ('CANCELLED' if was_cancelled else ('EXIT_NONZERO' if exitcode else 'EXIT_ZERO'))}
            self.grants.update(gid,'STOPPED',fields=fields,details={
                'stdout_sha256':sha(ob),'stderr_sha256':sha(eb),
                'stdout_bytes':len(ob),'stderr_bytes':len(eb),
                'bounded_output':len(ob)<8192 and len(eb)<8192})
            if timedout:raise Refusal('C4_NATIVE_EVENT_WALL_BUDGET_EXCEEDED')
            if was_cancelled:raise Refusal('C4_NATIVE_EVENT_CANCELLED')
            if len(ob)>=8192 or len(eb)>=8192:raise Refusal('C4_NATIVE_OUTPUT_BUDGET_EXCEEDED')
            if exitcode!=0:raise Refusal('C4_NATIVE_WORKER_NONZERO_EXIT')
            try:hint=json.loads(ob)
            except Exception:raise Refusal('C4_NATIVE_WORKER_HINT_INVALID')
            if hint!={'schema':'FFBBP_P1_C4_CHILD_HINT_V1','grant_id':gid,
                       'generation':generation+1,'native_only':True}:
                raise Refusal('C4_NATIVE_WORKER_HINT_SUBSTITUTED')
            return fields
        except BaseException:
            if proc is not None and proc.returncode is None:
                try:os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                try:proc.wait(timeout=2)
                except (subprocess.TimeoutExpired,ChildProcessError):pass
            raise

    def advance_supervised(self,job_id,req,step):
        with self._execution_lock():
            self._ensure_no_orphans()
            self._validate_mutation(req,job_id,step)
            digest=sha(req);gen=req['expected_generation']
            previous=self.store.reserve(job_id,step=step,request_key=req['idempotency_key'],
                      input_sha=digest,expected_generation=gen)
            if previous is not None:return previous
            gid=self.grants.create(job_id,step,gen,digest)
            info=self.store.get(job_id)
            try:
                if info['cancel_requested']:
                    raise Refusal('C4_CANCELLED_BEFORE_WORKER_START')
                report=self._launch(gid,job_id,step,gen,info['deadline_ns'])
                self._assert_native_latest(job_id,step,gen)
                checked=self.readback(job_id)
                if checked['generation']!=gen+1:raise Refusal('C4_NATIVE_READBACK_GENERATION_CHANGED')
                if self.store.get(job_id)['cancel_requested']:
                    # C3 finish records cancellation, but C4 does not return success.
                    self.store.finish(job_id,step=step,request_key=req['idempotency_key'],
                         input_sha=digest,native_generation=checked['generation'],
                         native_joint_sha=checked['full_joint_content_sha256'],wall_ns=report['wall_ns'])
                    self.grants.update(gid,'SETTLED',fields={'native_sha':checked['full_joint_content_sha256']},details={'decision':'CANCELLED_AFTER_COMMIT'})
                    raise Refusal('C4_CANCELLED_AFTER_NATIVE_COMMIT')
                result=self.store.finish(job_id,step=step,request_key=req['idempotency_key'],
                     input_sha=digest,native_generation=checked['generation'],
                     native_joint_sha=checked['full_joint_content_sha256'],wall_ns=report['wall_ns'])
                self.grants.update(gid,'SETTLED',fields={'native_sha':checked['full_joint_content_sha256']},details={'decision':'SCOPED_SYNTHETIC_VERIFIED'})
                # Preserve exact C3 idempotency: repeated requests return the same stored response.
                # C4 measurements are separately available through the grant/status view.
                return result
            except BaseException:
                # Never treat a failed worker's own stdout as a commit certificate.
                entries=self.grants.rows(job_id);last=next((x for x in entries if x['grant_id']==gid),None)
                if last is not None and last['state'] in ('PREPARED','STOPPED'):
                    try:
                        outcome=super().recover(job_id)
                        state='FAILED_NO_COMMIT' if outcome['status']=='NO_NATIVE_COMMIT_RETRY_REQUIRED' else 'RECONCILED'
                        self.grants.update(gid,state,details={'recovery_status':outcome['status']})
                    except Exception:
                        self.store.quarantine(job_id,'C4_WORKER_RECOVERY_NOT_VERIFIED')
                        try:self.grants.update(gid,'QUARANTINED',details={'reason':'RECOVERY_UNVERIFIED'})
                        except Exception:pass
                raise

    # C3 WSGI routes invoke .step through this override, not the in-process C3 version.
    def step(self,job_id,req,step):return self.advance_supervised(job_id,req,step)

    def recover(self,job_id):
        with self._execution_lock():
            self._ensure_no_orphans(job_id)
            outcome=super().recover(job_id)
            for grant in self.grants.rows(job_id):
                if grant['state'] in FINISHED:continue
                new='FAILED_NO_COMMIT' if outcome['status']=='NO_NATIVE_COMMIT_RETRY_REQUIRED' else 'RECONCILED'
                if grant['state']=='RUNNING':
                    self.grants.update(grant['grant_id'],'STOPPED',fields={'reason':'RESTARTED_AFTER_WORKER_EXIT'},details={'process_reaped_by_other_parent':True})
                self.grants.update(grant['grant_id'],new,details={'recovery_status':outcome['status']})
            return {**outcome,'c4_grant_head':self.grants.head(),
                    'external_trust':False,'real_source_permissions':0}

    def cancel(self,job_id,req):
        response=super().cancel(job_id,req)
        for grant in self.grants.rows(job_id):
            if grant['state']=='RUNNING':stop_group(grant,signal.SIGTERM)
        # Stable repeat response is owned by the original C3 idempotency ledger.
        return response

    def status(self,job_id):
        result=super().status(job_id)
        grant=self.grants.rows(job_id)
        last=grant[-1] if grant else None
        return {**result,'execution_profile':self.host_profile['profile_id'],
                'cgroup_enforced':False,'grant_count':len(grant),
                'last_grant_state':last['state'] if last else None,
                'last_worker_wall_ns':last['wall_ns'] if last else None,
                'last_worker_cpu_user_ns':last['cpu_user_ns'] if last else None,
                'last_worker_cpu_system_ns':last['cpu_system_ns'] if last else None,
                'last_worker_max_rss_kib':last['max_rss_kib'] if last else None,
                'grant_audit_head':self.grants.head()}
