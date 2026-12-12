"""N33 synthetic observation-only inference under user+network namespaces and seccomp.

This process never receives signing keys, SQLite paths for writing, or a full
trusted source grant. Its output is untrusted until the parent broker recomputes.
"""
from __future__ import annotations
import ctypes,ctypes.util,errno,hashlib,json,os,socket,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from ffbbp import n29_variable_hgco as n29
from ffbbp import n30_durable_replay as n30

DENIED_SYSCALLS=('socket','socketpair','connect','bind','listen','accept','accept4',
    'sendto','sendmsg','recvmsg','ptrace','process_vm_readv','process_vm_writev',
    'mount','setns','unshare','bpf','keyctl')

def restrict_syscalls():
    path=ctypes.util.find_library('seccomp')
    if not path:raise RuntimeError('SECURITY_REFUSAL_MISSING_LIBSECCOMP')
    lib=ctypes.CDLL(path,use_errno=True)
    lib.seccomp_init.argtypes=[ctypes.c_uint32];lib.seccomp_init.restype=ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
    lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32];lib.seccomp_rule_add.restype=ctypes.c_int
    lib.seccomp_load.argtypes=[ctypes.c_void_p];lib.seccomp_load.restype=ctypes.c_int
    lib.seccomp_release.argtypes=[ctypes.c_void_p]
    ctx=lib.seccomp_init(0x7fff0000)
    if not ctx:raise RuntimeError('SECURITY_REFUSAL_SECCOMP_INIT')
    try:
        for s in DENIED_SYSCALLS:
            n=lib.seccomp_syscall_resolve_name(s.encode())
            if n<0:raise RuntimeError('SECURITY_REFUSAL_UNRESOLVED_SYSCALL_'+s)
            rc=lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,n,0)
            if rc:raise RuntimeError('SECURITY_REFUSAL_SECCOMP_RULE_'+s)
        rc=lib.seccomp_load(ctx)
        if rc:raise RuntimeError('SECURITY_REFUSAL_SECCOMP_LOAD')
    finally:lib.seccomp_release(ctx)

def inspect_private(path):
    try:
        with open(path,'rb') as fd:fd.read(1)
    except (PermissionError,FileNotFoundError):return 'ACCESS_DENIED'
    return 'UNSAFE_ACCESS_GRANTED'

def main():
    if len(sys.argv)!=4:raise SystemExit(2)
    case=json.loads(Path(sys.argv[1]).read_text())
    assert os.readlink('/proc/self/ns/net')!=sys.argv[2], 'network namespace not isolated'
    # libseccomp loaded after imports so Python's mathematical dependencies need
    # no unsafe syscalls after the policy is installed.
    restrict_syscalls()
    sec=[s for s in Path('/proc/self/status').read_text().splitlines() if s.startswith('Seccomp:')]
    assert sec and int(sec[0].split(':')[1])==2
    try:socket.socket()
    except PermissionError:network='DENIED_BY_SECCOMP'
    else:raise RuntimeError('unsafe socket allowed')
    path_access=inspect_private(sys.argv[3]);assert path_access=='ACCESS_DENIED'
    report,joint=n29.run(case)
    print(json.dumps({'schema':'N33_UNTRUSTED_NAMESPACE_POSTERIOR_V1',
        'case_sha256':case['case_sha256'],'joint_sha256':n30.RevisionJournal._joint_digest(joint),
        'report_sha256':n30.digest(report),'posterior_entries':len(joint),
        'host_uid_mapped':os.getuid()==0,'network_namespace':os.readlink('/proc/self/ns/net'),
        'seccomp_mode':2,'socket_result':network,'protected_path':path_access,
        'claim':'SOFT_ONLY','classification':'PRIVATE'},sort_keys=True))
if __name__=='__main__':main()
