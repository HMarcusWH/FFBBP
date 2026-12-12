"""Linux enforced UID/rlimit boundary for *probe* subprocesses, not a complete sandbox.

The worker is intentionally unprivileged; no network/seccomp/cgroup isolation is
claimed. Parent measures wait4 resource use; never accept worker-reported metrics.
"""
from __future__ import annotations
import ctypes,os,resource,signal,subprocess,sys,tempfile,time
from pathlib import Path

class Refusal(ValueError):pass
PR_SET_NO_NEW_PRIVS=38

def _enter(uid,gid,cpu_seconds,memory_bytes,file_bytes):
    os.setsid()
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(cpu_seconds,cpu_seconds))
    resource.setrlimit(resource.RLIMIT_AS,(memory_bytes,memory_bytes))
    resource.setrlimit(resource.RLIMIT_FSIZE,(file_bytes,file_bytes))
    resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
    os.setgroups([]);os.setgid(gid);os.setuid(uid)
    if ctypes.CDLL(None).prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)!=0:os._exit(125)

def launch(command,*,cwd,uid=65534,gid=65534,cpu_seconds=2,wall_seconds=3.,memory_bytes=96<<20,file_bytes=1<<20):
    if sys.platform!='linux' or os.geteuid()!=0:raise Refusal('requires a privileged Linux OS-test coordinator')
    if type(command) not in (tuple,list) or not command or any(type(x)!=str for x in command):raise Refusal('typed executable command required')
    if uid==0 or gid==0 or uid==os.geteuid() or not (1<=cpu_seconds<=15) or not (.05<=wall_seconds<=15) or not (32<<20<=memory_bytes<=1024<<20) or not (1024<=file_bytes<=16<<20):raise Refusal('unsupported isolation budget')
    d=Path(cwd).resolve()
    if not d.is_dir() or not os.access(d,os.R_OK):raise Refusal('missing worker scratch root')
    env={'PATH':'/usr/bin:/bin','LANG':'C','PYTHONDONTWRITEBYTECODE':'1','HOME':'/nonexistent','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
    with tempfile.TemporaryFile() as stdout,tempfile.TemporaryFile() as stderr:
        before=time.monotonic_ns()
        p=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,cwd=str(d),env=env,
              close_fds=True,preexec_fn=lambda:_enter(uid,gid,cpu_seconds,memory_bytes,file_bytes))
        timedout=False;status=None;usage=None
        while True:
            pid,result,ru=os.wait4(p.pid,os.WNOHANG)
            if pid:
                status=result;usage=ru;break
            if (time.monotonic_ns()-before)/1e9>wall_seconds:
                timedout=True
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                _,status,usage=os.wait4(p.pid,0);break
            time.sleep(.01)
        p.returncode=os.waitstatus_to_exitcode(status)
        stdout.seek(0);stderr.seek(0)
        # Never return unrestricted worker output; small probes only.
        return {'schema':'N32_KERNEL_MEASURED_WORKER_V1','returncode':p.returncode,'timed_out':timedout,
          'uid':uid,'gid':gid,'cpu_user_ns':int(usage.ru_utime*1e9),'cpu_system_ns':int(usage.ru_stime*1e9),
          'max_rss_kib':usage.ru_maxrss,'wall_ns':time.monotonic_ns()-before,
          'rlimit_cpu_seconds':cpu_seconds,'rlimit_as_bytes':memory_bytes,'rlimit_fsize_bytes':file_bytes,
          'stdout':stdout.read(4096).decode(errors='replace'),'stderr':stderr.read(4096).decode(errors='replace'),
          'measurement_source':'PARENT_WAIT4_KERNEL_NOT_WORKER_SELF_REPORT','claim':'SOFT_ONLY'}
