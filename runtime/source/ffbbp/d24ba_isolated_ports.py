"""D24BA: bounded local subprocess worker proposal + independent source check.

This is a separate process with minimized environment, Python -I and POSIX
resource ceilings. It is NOT a filesystem/network/tenant sandbox or proof of
preventing malicious same-UID process access. No worker owns the posterior.
"""
from __future__ import annotations
from pathlib import Path
import math,json,os,subprocess,sys,tempfile
import numpy as np
from .d24ba_native_joint import (MODEL_DIGEST,CLAIM,MEASURES,stable,digest,
    Refusal,check_source_pins,gaussian_conditional,family_source_sha)
from ffbbp_research_reference import w3_joint_tiny as hg
from ffbbp_research_reference import w4_count_family as cnt
from ffbbp_research_reference import w4_operator_family as op

SCHEMA='FFBBP_D24BA_ISOLATED_CONDITIONAL_WORKER_V1'
ROLE='SYNTHETIC_CONDITIONAL_FACTOR_PROPOSAL_ONLY'

def bounded_limits():
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU,(6,6))
        resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
        resource.setrlimit(resource.RLIMIT_FSIZE,(1024**2,1024**2))
        resource.setrlimit(resource.RLIMIT_NOFILE,(128,128))
    except (OSError,ImportError,ValueError) as exc:
        os._exit(112)

def request(family,case):
    if family not in ('C','O'):raise Refusal('only registered C/O reference workers')
    return {'schema':SCHEMA,'model_digest':MODEL_DIGEST,'family':family,
        'source_case':case,'role':ROLE}

def verify_proposal(response,family,case):
    check_source_pins()
    if type(response)!=dict or set(response)!={'schema','family','model_digest','source_sha256',
            'base_measure','role','claim','values','posterior_permission','commitment_sha256'}:
        raise Refusal('worker result schema/output scope violation')
    sha=response['commitment_sha256']
    if sha!=digest({k:v for k,v in response.items() if k!='commitment_sha256'}):
        raise Refusal('worker response commitment invalid')
    if (response['schema']!=SCHEMA+'_REPLY' or response['family']!=family or
        response['model_digest']!=MODEL_DIGEST or response['claim']!=CLAIM or
        response['role']!=ROLE or response['posterior_permission'] is not False or
        response['base_measure']!=MEASURES[family] or response['source_sha256']!=family_source_sha(family,case)):
        raise Refusal('wrong worker model, permissions, base measure or source revision')
    data=response['values']
    if family=='C':
        rows=cnt.validate(case)
        if set(data)!={'epoch_count_factors','state_order_sha256'}:raise Refusal('unknown worker C output')
        if data['state_order_sha256']!=digest([list(s) for s in hg.STATES]):raise Refusal('wrong ordered states')
        tables=data['epoch_count_factors']
        if type(tables)!=list or len(tables)!=2 or any(type(e)!=list or len(e)!=len(hg.STATES) for e in tables):
            raise Refusal('wrong C factor table dimensions')
        for epoch in (0,1):
            for state,v in zip(hg.STATES,tables[epoch]):
                want=cnt.factor(1 if state[1]==1 else 0,state[5],rows[epoch]['A'])*cnt.factor(1 if state[1]==1 else 0,state[5],rows[epoch]['B'])
                if type(v) is not float or not math.isfinite(v) or v<0 or not math.isclose(v,want,rel_tol=3e-13,abs_tol=1e-14):
                    raise Refusal('worker C conditional likelihood differs from source')
    elif family=='O':
        rows=op.check(case)
        if set(data)!={'conditional_gaussians'} or type(data['conditional_gaussians'])!=dict:
            raise Refusal('wrong O factor table')
        table=data['conditional_gaussians']
        if set(table)!={f'{f}:{g}' for f in (-1,1) for g in (0,1)}:raise Refusal('incomplete O profile')
        for f in (-1,1):
            for g in (0,1):
                got=table[f'{f}:{g}'];true=gaussian_conditional(rows,f,g)
                if type(got)!=dict or set(got)!={'density','mean','covariance'}:raise Refusal('O density/conditional distribution absent')
                scalars=[got['density'],*got['mean'],*(x for row in got['covariance'] for x in row)]
                if any(type(x)is not float or not math.isfinite(x) for x in scalars):raise Refusal('invalid Gaussian numbers')
                if not math.isclose(got['density'],true[0],rel_tol=4e-13,abs_tol=1e-14) or not np.allclose(got['mean'],true[1],rtol=3e-12,atol=1e-13) or not np.allclose(got['covariance'],true[2],rtol=3e-12,atol=1e-13):
                    raise Refusal('worker Gaussian incorrect')
    else:raise Refusal('not a C/O worker')
    return True

def run(family,case,*,timeout=8):
    req=request(family,case)
    if os.name!='posix':raise Refusal('POSIX profile required for this worker-process contract')
    # Python -I ignores user site and Pythonpath. Entrypoint adds only the
    # source root bundled with this release. This is process separation, not
    # network/filesystem confinement; real-world inputs remain forbidden.
    worker=Path(__file__).resolve().parents[1]/'scripts/d24ba_worker.py'
    if not worker.is_file():raise Refusal('worker missing from pinned local source')
    env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'OPENBLAS_NUM_THREADS':'1',
         'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONNOUSERSITE':'1','LC_ALL':'C'}
    with tempfile.TemporaryDirectory() as workdir:
        try:
            p=subprocess.run([sys.executable,'-I',str(worker)],input=stable(req),text=True,
                capture_output=True,cwd=workdir,env=env,timeout=timeout,
                preexec_fn=bounded_limits)
        except (subprocess.TimeoutExpired,OSError,ValueError) as exc:
            raise Refusal('isolated factor worker unavailable/incomplete') from exc
    if p.returncode!=0 or not p.stdout or len(p.stdout)>131072:
        raise Refusal('worker failed or emitted unbounded output')
    try:reply=json.loads(p.stdout)
    except (ValueError,TypeError) as exc:raise Refusal('invalid worker output JSON') from exc
    verify_proposal(reply,family,case)
    return reply
