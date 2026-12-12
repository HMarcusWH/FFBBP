#!/usr/bin/env python3
"""Minimal subprocess-only *proposal* worker (not a security sandbox).

No arbitrary file paths, oracle/test truth, cache routing, model loading or
backend selection can be supplied.  Source role is synthetic fixture only.
Parent retains the only joint posterior owner and recomputes factor parity.
"""
from __future__ import annotations
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from ffbbp.d24ba_native_joint import (MODEL_DIGEST,MEASURES,CLAIM,check_source_pins,
   stable,digest,gaussian_conditional,native_case,family_source_sha,Refusal)
from ffbbp_research_reference import w3_joint_tiny as hg
from ffbbp_research_reference import w4_count_family as cnt
from ffbbp_research_reference import w4_operator_family as op

SCHEMA='FFBBP_D24BA_ISOLATED_CONDITIONAL_WORKER_V1'
ROLE='SYNTHETIC_CONDITIONAL_FACTOR_PROPOSAL_ONLY'

def work(request):
    if type(request)!=dict or set(request)!={'schema','model_digest','family','source_case','role'}:
        raise Refusal('unadmitted work request fields/oracle payload')
    if request['schema']!=SCHEMA or request['model_digest']!=MODEL_DIGEST or request['role']!=ROLE:
        raise Refusal('wrong model source permission / worker role')
    fam=request['family']
    if fam not in ('C','O'):raise Refusal('unregistered native worker family')
    check_source_pins()
    case=request['source_case']
    if fam=='C':
        rows=cnt.validate(case)
        arr=[]
        for t in (0,1):
            values=[]
            for s in hg.STATES:
                z=1 if s[1]==1 else 0
                values.append(float(cnt.factor(z,s[5],rows[t]['A'])*cnt.factor(z,s[5],rows[t]['B'])))
            arr.append(values)
        values={'epoch_count_factors':arr,'state_order_sha256':digest([list(s) for s in hg.STATES])}
    else:
        readings=op.check(case)
        values={'conditional_gaussians':{
            f'{f}:{g}':{'density':float(e),'mean':m.tolist(),'covariance':v.tolist()}
            for f in (-1,1) for g in (0,1)
            for e,m,v in [gaussian_conditional(readings,f,g)]}}
    reply={'schema':SCHEMA+'_REPLY','family':fam,'model_digest':MODEL_DIGEST,
        'source_sha256':family_source_sha(fam,case),'base_measure':MEASURES[fam],
        'role':ROLE,'claim':CLAIM,'values':values,'posterior_permission':False}
    reply['commitment_sha256']=digest(reply)
    return reply

if __name__=='__main__':
    try:
        # A bounded single message, no paths or executable command accepted.
        data=sys.stdin.buffer.read(131073)
        if len(data)>131072:raise Refusal('oversized source proposal request')
        request=json.loads(data.decode('utf-8'))
        sys.stdout.write(stable(work(request))+'\n')
    except (ValueError,TypeError,UnicodeError,KeyError,IndexError) as exc:
        sys.stderr.write('REFUSED_SYNTHETIC_FACTOR_ONLY: '+str(exc)+'\n')
        sys.exit(17)
