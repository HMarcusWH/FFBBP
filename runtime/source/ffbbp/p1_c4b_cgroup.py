"""FFBBP C4B: kernel-only cgroup v2 process-tree budget adapter.

A host budget mechanism, NOT a hostile-worker sandbox or release grant.
No mock filesystem can satisfy production admission: mount identity and a real
write probe are required. Linux CPU time is sampled (not a hard CPU-time cap);
cpu.max constrains instantaneous aggregate bandwidth. The supervisor additionally
requires a wall timeout and a zero-population teardown before settling a grant.
"""
from __future__ import annotations
import os
import re
import secrets
import time
from dataclasses import dataclass
from pathlib import Path
from .p1_c3_store import Refusal

REQUIRED = frozenset(('cpu','memory','pids'))
SAFE_LEAF = re.compile(r'^grant-[0-9a-f]{32}$')


def _read(path: Path) -> str:
    if path.is_symlink():
        raise Refusal('C4B_CGROUP_SYMLINK')
    try:
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_CLOEXEC | getattr(os,'O_NOFOLLOW',0)),'r') as f:
            return f.read(16384)
    except OSError as exc:
        raise Refusal('C4B_KERNEL_FILE_UNAVAILABLE') from exc


def _write(path: Path, value: str) -> None:
    if path.is_symlink(): raise Refusal('C4B_CGROUP_SYMLINK')
    try:
        with os.fdopen(os.open(path,os.O_WRONLY | os.O_CLOEXEC | getattr(os,'O_NOFOLLOW',0)),'w') as f:
            f.write(value+'\n'); f.flush()
    except OSError as exc:
        raise Refusal('C4B_KERNEL_CONTROL_WRITE_DENIED') from exc


def parse_fields(raw: str) -> dict[str,int]:
    out={}
    for line in raw.splitlines():
        parts=line.split()
        if len(parts)!=2 or parts[0] in out or not parts[1].isdecimal():
            raise Refusal('C4B_KERNEL_COUNTER_INVALID')
        out[parts[0]]=int(parts[1])
    return out


def find_cgroup2_mount(mountinfo: str, path: Path) -> tuple[Path,bool]:
    """Return the longest covering cgroup2 mount and its mount read/write status."""
    candidates=[]
    for line in mountinfo.splitlines():
        before,sep,after=line.partition(' - ')
        if not sep:continue
        lhs=before.split();rhs=after.split()
        if len(lhs)<6 or not rhs or rhs[0]!='cgroup2':continue
        mount=Path(lhs[4].replace('\\040',' '))
        try:path.relative_to(mount)
        except ValueError:continue
        candidates.append((mount,'rw' in lhs[5].split(',')))
    if not candidates:raise Refusal('C4B_CGROUP_V2_MOUNT_MISSING')
    return max(candidates,key=lambda entry:len(str(entry[0])))


@dataclass(frozen=True)
class Limits:
    memory_max: int
    cpu_quota_us: int
    cpu_period_us: int
    pids_max: int
    cpu_time_us: int
    settle_timeout_s: float = 5.0

    def validate(self):
        if any(type(x) is not int for x in (self.memory_max,self.cpu_quota_us,self.cpu_period_us,self.pids_max,self.cpu_time_us)):
            raise Refusal('C4B_LIMIT_TYPE')
        if not (128*1024*1024<=self.memory_max<=64*1024**3):raise Refusal('C4B_MEMORY_LIMIT_INVALID')
        if not (1000<=self.cpu_period_us<=1000000 and 1000<=self.cpu_quota_us<=64*self.cpu_period_us):
            raise Refusal('C4B_CPU_RATE_INVALID')
        if not (1<=self.pids_max<=512):raise Refusal('C4B_PIDS_LIMIT_INVALID')
        if not (100000<=self.cpu_time_us<=86400*1000000):raise Refusal('C4B_CPU_TIME_INVALID')
        if type(self.settle_timeout_s) not in (int,float) or not 0.1<=self.settle_timeout_s<=30:
            raise Refusal('C4B_SETTLE_TIMEOUT_INVALID')
        return self


class CgroupV2:
    """Requires a genuinely delegated writable cgroup-v2 directory."""
    def __init__(self,root: Path,limits: Limits):
        self.limits=limits.validate()
        self.root=Path(root)
        if not self.root.is_absolute() or not self.root.is_dir():raise Refusal('C4B_ABSOLUTE_DELEGATION_REQUIRED')
        if self.root.resolve()!=self.root:raise Refusal('C4B_DELEGATION_SYMLINK')
        for parent in (self.root,*self.root.parents):
            if parent.is_symlink():raise Refusal('C4B_DELEGATION_SYMLINK')
        try: mi=Path('/proc/self/mountinfo').read_text()
        except OSError as exc:raise Refusal('C4B_MOUNTINFO_UNAVAILABLE') from exc
        self.mount,writeable=find_cgroup2_mount(mi,self.root)
        if not writeable:raise Refusal('C4B_CGROUP_MOUNT_READ_ONLY')
        try:
            controllers=set(_read(self.root/'cgroup.controllers').split())
            enabled=set(_read(self.root/'cgroup.subtree_control').split())
            if not REQUIRED.issubset(controllers & enabled):raise Refusal('C4B_CONTROLLERS_NOT_DELEGATED')
            if _read(self.root/'cgroup.procs').strip():raise Refusal('C4B_DELEGATION_HAS_INTERNAL_PROCESSES')
        except Refusal:raise
        self._probe()

    def _probe(self):
        """Actually exercise delegation, not an os.access() heuristic."""
        name='ffbbp-probe-'+secrets.token_hex(8)
        p=self.root/name
        try:
            p.mkdir(mode=0o700)
            self._configure(p)
            if not (p/'cgroup.kill').is_file():raise Refusal('C4B_KERNEL_KILL_UNAVAILABLE')
        except OSError as exc:
            raise Refusal('C4B_CGROUP_DELEGATION_NOT_WRITABLE') from exc
        finally:
            if p.is_dir():
                try:p.rmdir()
                except OSError as exc:raise Refusal('C4B_PROBE_CLEANUP_FAILED') from exc

    def _configure(self,p):
        q=self.limits
        settings={'memory.max':str(q.memory_max),'memory.swap.max':'0',
                  'cpu.max':f'{q.cpu_quota_us} {q.cpu_period_us}',
                  'pids.max':str(q.pids_max),'memory.oom.group':'1'}
        for name,value in settings.items():
            _write(p/name,value)
            if _read(p/name).strip()!=value:raise Refusal('C4B_KERNEL_LIMIT_READBACK_MISMATCH')
        for name in ('cgroup.procs','cgroup.events','cpu.stat','memory.events','pids.events','memory.peak','cgroup.kill'):
            if not (p/name).is_file():raise Refusal('C4B_MANDATORY_KERNEL_ACCOUNTING_MISSING')

    def path(self,gid):
        if not isinstance(gid,str) or not SAFE_LEAF.fullmatch(gid):raise Refusal('C4B_GRANT_ID_INVALID')
        return self.root/gid

    def create(self,gid):
        p=self.path(gid)
        try:p.mkdir(mode=0o700)
        except FileExistsError as exc:raise Refusal('C4B_STALE_OR_COLLIDING_CGROUP') from exc
        except OSError as exc:raise Refusal('C4B_CGROUP_CREATE_DENIED') from exc
        try:self._configure(p)
        except BaseException:
            try:p.rmdir()
            except OSError:pass
            raise
        return p

    def populated(self,gid):
        p=self.path(gid)
        if not p.is_dir():return False
        e=parse_fields(_read(p/'cgroup.events'))
        if 'populated' not in e:raise Refusal('C4B_POPULATION_STATUS_MISSING')
        return bool(e['populated'])

    def verified_pid(self,gid,pid):
        """Grant input is released only after the launched leader joined the leaf."""
        if type(pid) is not int or pid<=0:raise Refusal('C4B_INVALID_PID')
        p=self.path(gid)
        members={int(x) for x in _read(p/'cgroup.procs').split() if x.isdecimal()}
        return pid in members

    def stats(self,gid):
        p=self.path(gid)
        cpu=parse_fields(_read(p/'cpu.stat'));mem=parse_fields(_read(p/'memory.events'))
        pid=parse_fields(_read(p/'pids.events'))
        if not {'usage_usec'}.issubset(cpu) or not {'oom','oom_kill'}.issubset(mem) or 'max' not in pid:
            raise Refusal('C4B_COUNTER_REQUIRED_FIELD_MISSING')
        peak=_read(p/'memory.peak').strip()
        if not peak.isdecimal():raise Refusal('C4B_MEMORY_PEAK_INVALID')
        return {'cpu_usage_usec':cpu['usage_usec'],'memory_peak_bytes':int(peak),
                'memory_oom':mem['oom'],'memory_oom_kill':mem['oom_kill'],'pids_max_events':pid['max']}

    def kill(self,gid):
        if self.path(gid).is_dir():_write(self.path(gid)/'cgroup.kill','1')

    def empty_or_refuse(self,gid):
        deadline=time.monotonic()+self.limits.settle_timeout_s
        while time.monotonic()<deadline:
            if not self.populated(gid):return
            time.sleep(.025)
        raise Refusal('C4B_CGROUP_STILL_POPULATED')

    def finish(self,gid):
        p=self.path(gid)
        if not p.is_dir():raise Refusal('C4B_EXPECTED_CGROUP_MISSING')
        self.kill(gid)
        self.empty_or_refuse(gid)
        try:p.rmdir()
        except OSError as exc:raise Refusal('C4B_CGROUP_TEARDOWN_FAILED') from exc
