"""Regenerate two original-model B017 C06/C08 full finite-q2 research references.

Independent transition/Janossy oracle; numerical q2 nodes share SciPy betaincinv,
and no continuous W/Beta, empirical or real-world claim is made. The immutable
preregistration source is required, and output bytes are deterministic within
pinned runtime math-library versions.
"""
from __future__ import annotations
from pathlib import Path
import json, hashlib, sys
from ffbbp.b017_independent_conditional_reference import (
    case_from_frozen_protocol,full_frozen_finite_q2_joint,CASE_DIGESTS,PROTOCOL_SHA)

def generate(root: Path, out: Path):
    input_path=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    out.mkdir(parents=True,exist_ok=True)
    outputs={}
    for k in CASE_DIGESTS:
        m,p,eps=case_from_frozen_protocol(input_path,k)
        result=full_frozen_finite_q2_joint(m,p,eps)
        payload=(json.dumps(result,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n').encode()
        file=out/(k+'_independent_full_q2.json')
        file.write_bytes(payload)
        outputs[k]={'file':file.name,'sha256':hashlib.sha256(payload).hexdigest(),
                    'evidence':result['source_model_evidence'],
                    'terminal_count':result['terminal_count'],
                    'arcs':result['transition_arcs']}
    return outputs

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: python -m scripts.verify_b017_q2_build_stage ROOT OUTPUT_DIR')
    print(json.dumps(generate(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2))
