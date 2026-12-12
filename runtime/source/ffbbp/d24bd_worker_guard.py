"""D24BD pinned local worker guard.

On supported Linux hosts, a child installs kernel seccomp ERRNO rules for
selected filesystem, network, process-creation and system-control syscalls
AFTER loading trusted pinned Python code, then handles a single synthetic C/O
proposal. This is a tested syscall-denial profile; it is NOT a complete OS
sandbox, no network namespace, no UID/tenant separation, and not a claim of
secure execution of arbitrary malicious Python or native extensions.
"""
from __future__ import annotations
import ctypes,ctypes.util,errno,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from . import d24ba_isolated_ports as ports
from . import d24ba_native_joint as joint

SCHEMA='FFBBP_D24BD_PINNED_SYNTHETIC_WORKER_GUARD_V1'
CLAIM='PRIVATE_SOFT_ONLY_TESTED_SYSCALL_DENIAL_NOT_FULL_SANDBOX'
Refusal=joint.Refusal
DENY=(
 'open','openat','openat2','creat','truncate','ftruncate','rename','renameat',
 'renameat2','unlink','unlinkat','mkdir','mkdirat','rmdir','mknod','mknodat',
 'chmod','fchmodat','chown','fchownat',
 'stat','lstat','newfstatat','statx','readlink','readlinkat',
 'access','faccessat','faccessat2','getdents','getdents64',
 'socket','socketpair','connect','bind','listen','accept','accept4',
 'sendto','sendmsg','recvmsg',
 'fork','vfork','clone','clone3','execve','execveat','ptrace',
 'process_vm_readv','process_vm_writev','mount','umount2','pivot_root',
 'bpf','kexec_load','keyctl','init_module','finit_module','delete_module',
 'io_uring_setup','io_uring_enter','io_uring_register')

# Committed pinned digest of reviewed, in-repo worker source, filled only
# after file creation. Parent checks worker bytes before execution.
WORKER_SOURCE_SHA256='75553cf3c29d77c6543ff7de76fbfa517c00aef8596b99508ad2d202301a7c0b'

def _fail(msg):raise Refusal(msg)

def load_syscall_deny_profile():
    """Install a test-scoped seccomp profile in the trusted child only."""
    if sys.platform!='linux':_fail('Linux seccomp guard unavailable')
    libname=ctypes.util.find_library('seccomp')
    if not libname:_fail('no system libseccomp')
    lib=ctypes.CDLL(libname,use_errno=True)
    lib.seccomp_init.argtypes=[ctypes.c_uint32];lib.seccomp_init.restype=ctypes.c_void_p
    lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
    lib.seccomp_rule_add.restype=ctypes.c_int
    lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p]
    lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
    lib.seccomp_load.argtypes=[ctypes.c_void_p];lib.seccomp_load.restype=ctypes.c_int
    lib.seccomp_release.argtypes=[ctypes.c_void_p];lib.seccomp_release.restype=None
    ctx=lib.seccomp_init(0x7fff0000)  # SCMP_ACT_ALLOW by default
    if not ctx:_fail('seccomp context unavailable')
    count=0
    try:
        for name in DENY:
            num=lib.seccomp_syscall_resolve_name(name.encode())
            if num<0:continue # syscall not implemented for current arch
            rc=lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,num,0)
            if rc!=0:_fail('seccomp syscall rule unavailable: '+name)
            count+=1
        if count<25:_fail('insufficient seccomp rules installed')
        rc=lib.seccomp_load(ctx)
        if rc!=0:_fail('seccomp cannot be installed: errno='+str(-rc))
    finally:lib.seccomp_release(ctx)
    return {'schema':SCHEMA,'loaded':True,'deny_count':count,
            'policy_id':hashlib.sha256(','.join(DENY).encode()).hexdigest(),
            'claim':CLAIM}

def preexec_limits():
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU,(12,12))
        resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
        resource.setrlimit(resource.RLIMIT_FSIZE,(1048576,1048576))
        resource.setrlimit(resource.RLIMIT_NOFILE,(24,24))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    except Exception:os._exit(113)

def _launch(data,*,timeout=14):
    if sys.platform!='linux' or os.name!='posix':_fail('Linux-only syscall denial profile')
    worker=Path(__file__).resolve().parents[1]/'scripts'/'d24bd_guarded_worker.py'
    if not worker.is_file() or hashlib.sha256(worker.read_bytes()).hexdigest()!=WORKER_SOURCE_SHA256:
        _fail('worker executable content pin mismatch')
    env={'PATH':'/usr/bin:/bin','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1',
         'MKL_NUM_THREADS':'1','LC_ALL':'C','PYTHONNOUSERSITE':'1'}
    with tempfile.TemporaryDirectory() as directory:
        try:
            done=subprocess.run([sys.executable,'-I',str(worker)],input=joint.stable(data),
                text=True,capture_output=True,timeout=timeout,env=env,cwd=directory,
                close_fds=True,preexec_fn=preexec_limits)
        except (OSError,ValueError,subprocess.TimeoutExpired) as exc:
            raise Refusal('bounded worker failed or timed out') from exc
    if done.returncode!=0 or len(done.stdout)>131072 or len(done.stderr)>8192:
        _fail('bounded worker nonzero, incomplete or oversized')
    try:ans=json.loads(done.stdout)
    except (ValueError,TypeError) as exc:raise Refusal('malformed bounded worker reply') from exc
    return ans

def guarded_factor(family,case):
    request=ports.request(family,case)
    request['guard_schema']=SCHEMA
    result=_launch(request)
    if type(result)!=dict or set(result)!={'schema','guard','factor'} or result['schema']!=SCHEMA+'_FACTOR':
        _fail('unexpected guarded factor reply schema')
    g=result['guard']
    if type(g)!=dict or g.get('schema')!=SCHEMA or g.get('loaded') is not True or \
       g.get('policy_id')!=hashlib.sha256(','.join(DENY).encode()).hexdigest() or \
       g.get('deny_count',0)<25 or g.get('claim')!=CLAIM:
        _fail('kernel guard attestation malformed')
    # Guard report is self-reported. Correctness still independently checked
    # from admitted native bytes and conditional likelihood in parent.
    ports.verify_proposal(result['factor'],family,case)
    return {'guard_report':g,'factor':result['factor'],'claim':CLAIM,
            'native_reference_checked':True,'security_scope':'LIMITED_KERNEL_SYSCALL_DENIAL_ONLY'}

def probe_guard():
    result=_launch({'guard_schema':SCHEMA,'mode':'PROBE'},timeout=9)
    if type(result)!=dict or set(result)!={'schema','guard','probes','claim'} or \
       result['schema']!=SCHEMA+'_PROBE' or result['claim']!=CLAIM:
        _fail('malformed guard probe response')
    p=result['probes']
    if type(p)!=dict or set(p)!={'read','stat','socket','spawn','write'} or \
       any(p[k]!='EPERM' for k in p):
        _fail('kernel syscall denial tests did not produce EPERM')
    return result
