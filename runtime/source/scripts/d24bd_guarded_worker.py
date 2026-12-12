#!/usr/bin/env python3
"""Trusted, content-pinned D24BD worker; not an arbitrary-code executor.

No requests from real sources. Import trust/reference modules before installing
seccomp; no filesystem/network/process syscalls are permitted after guard load.
Only fixed synthetic native C/O factor work or a narrow OS-denial probe.
"""
from __future__ import annotations
import json,sys,os,socket,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp import d24bd_worker_guard as gate
from ffbbp.d24ba_native_joint import (stable,Refusal,MODEL_DIGEST,MEASURES,CLAIM,
    digest,family_source_sha,gaussian_conditional,check_source_pins)
from ffbbp_research_reference import w3_joint_tiny as hg
from ffbbp_research_reference import w4_count_family as cnt
from ffbbp_research_reference import w4_operator_family as op
from ffbbp import d24ba_isolated_ports as ports

def native_factor_without_filesystem_io(request):
    # Native code/bytes were pinned immediately before the kernel policy was
    # installed; no new source file opens are performed afterwards.
    if type(request)!=dict or set(request)!={'schema','model_digest','family','source_case','role'}:
        raise Refusal('unregistered factor request')
    if request['schema']!=ports.SCHEMA or request['model_digest']!=MODEL_DIGEST or request['role']!=ports.ROLE:
        raise Refusal('factor role/model mismatch')
    family=request['family'];case=request['source_case']
    if family=='C':
        rows=cnt.validate(case);arr=[]
        for t in (0,1):
            arr.append([float(cnt.factor(int(s[1]==1),s[5],rows[t]['A'])*
                              cnt.factor(int(s[1]==1),s[5],rows[t]['B'])) for s in hg.STATES])
        values={'epoch_count_factors':arr,
                'state_order_sha256':digest([list(s) for s in hg.STATES])}
    elif family=='O':
        rows=op.check(case)
        values={'conditional_gaussians':{f'{f}:{g}':
            {'density':float(e),'mean':m.tolist(),'covariance':v.tolist()}
            for f in (-1,1) for g in (0,1)
            for e,m,v in [gaussian_conditional(rows,f,g)]}}
    else:raise Refusal('unregistered source-specific worker')
    reply={'schema':ports.SCHEMA+'_REPLY','family':family,'model_digest':MODEL_DIGEST,
        'source_sha256':family_source_sha(family,case),'base_measure':MEASURES[family],
        'role':ports.ROLE,'claim':CLAIM,'values':values,'posterior_permission':False}
    reply['commitment_sha256']=digest(reply)
    return reply

def blocked(action):
    try:action()
    except OSError as exc:
        if exc.errno==1:return 'EPERM'
        return 'OTHER_OS_ERROR_'+str(exc.errno)
    except Exception as exc:return 'OTHER_EXCEPTION_'+type(exc).__name__
    return 'ALLOWED_UNSAFE'

def probe():
    return {
       'read':blocked(lambda:open('/etc/passwd','rb').read(1)),
       'stat':blocked(lambda:os.stat('/etc/passwd')),
       'socket':blocked(lambda:socket.socket(socket.AF_INET,socket.SOCK_STREAM)),
       'spawn':blocked(lambda:subprocess.run(['/bin/true'],check=True)),
       'write':blocked(lambda:open('/tmp/d24bd_forbidden_creating_file','wb').write(b'x'))}

def main():
    # This pre-guard step is trusted pinned-code initialization. Any failure
    # aborts before it can process attacker/user work data.
    check_source_pins()
    report=gate.load_syscall_deny_profile()
    raw=sys.stdin.buffer.read(131073)
    if len(raw)>131072:raise Refusal('unbounded work request')
    request=json.loads(raw.decode())
    if type(request)!=dict or request.get('guard_schema')!=gate.SCHEMA:
        raise Refusal('invalid guard request')
    if request.get('mode')=='PROBE' and set(request)=={'guard_schema','mode'}:
        ans={'schema':gate.SCHEMA+'_PROBE','guard':report,'probes':probe(),'claim':gate.CLAIM}
    else:
        if set(request)!={'guard_schema','schema','model_digest','family','source_case','role'}:
            raise Refusal('unregistered work payload')
        without_guard={k:v for k,v in request.items() if k!='guard_schema'}
        ans={'schema':gate.SCHEMA+'_FACTOR','guard':report,'factor':native_factor_without_filesystem_io(without_guard)}
    sys.stdout.write(stable(ans)+'\n')

if __name__=='__main__':
    try:main()
    except BaseException as exc:
        sys.stderr.write('D24BD_REFUSED: '+type(exc).__name__+': '+str(exc)[:200]+'\n')
        sys.exit(17)
