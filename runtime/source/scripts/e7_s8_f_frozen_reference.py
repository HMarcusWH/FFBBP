#!/usr/bin/env python3
"""Freeze once or replay S8-F research reference outputs.

Not prospective truth / externally trusted preregistration. This local SHA
ledger detects later mutations; it cannot prove chronology or source truth.
"""
from pathlib import Path
import json,hashlib,argparse,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.e7_s8_f_parameter_envelope import emit_report
from scripts.verify_e7_s8_f_independent import evaluate
from scripts.e7_s8_f_source_grid_diagnostic import run as source_grid

DATA=ROOT/'evidence'/'e7_s8_f_uncertainty'
SOURCES=['ffbbp/e7_s8_f_parameter_envelope.py','scripts/verify_e7_s8_f_independent.py',
         'scripts/e7_s8_f_source_grid_diagnostic.py','ffbbp/e7_s8_e_joint_observation.py']
FILES=tuple(f'{stem}_{scenario}.json' for scenario in ('WIDE','NARROW')
       for stem in ('SCENARIO','CERTIFICATE','INDEPENDENT','SOURCE_DIAGNOSTIC'))

def digest(data):return hashlib.sha256(data).hexdigest()

def generate(name):
    obj=json.loads((DATA/f'SCENARIO_{name}.json').read_text())
    report=emit_report(obj)
    return {
        f'CERTIFICATE_{name}.json':report,
        f'INDEPENDENT_{name}.json':evaluate(report,obj),
        f'SOURCE_DIAGNOSTIC_{name}.json':source_grid(obj)}

def read_manifest():
    return {'schema':'FFBBP_E7_S8_F_LOCAL_FROZEN_REFERENCE_LEDGER_V1',
            'claim':'SOFT_ONLY','not_external_preregistration':True,
            'original_source_certified':False,
            'source_sha256':{p:digest((ROOT/p).read_bytes()) for p in SOURCES},
            'stage_sha256':{name:digest((DATA/name).read_bytes()) for name in FILES}}

def run(mode):
    protocol=DATA/'FROZEN_PROTOCOL.json'
    if mode=='create':
        if protocol.exists():raise RuntimeError('FROZEN_PROTOCOL_ALREADY_EXISTS_NO_OVERWRITE')
        for name in ('WIDE','NARROW'):
            outputs=generate(name)
            for file,record in outputs.items():
                expected=json.dumps(record,indent=2,sort_keys=True)+'\n'
                if (DATA/file).read_text()!=expected:raise RuntimeError('STAGE_MISMATCH_BEFORE_FREEZE '+file)
        protocol.write_text(json.dumps(read_manifest(),indent=2,sort_keys=True)+'\n')
        return {'status':'LOCAL_LOCK_CREATED','stage_count':len(FILES)}
    if mode!='replay':raise RuntimeError('INVALID_STAGE')
    expected=json.loads(protocol.read_text())
    if read_manifest()!=expected:raise RuntimeError('SOURCE_OR_EVIDENCE_HASH_MISMATCH')
    for name in ('WIDE','NARROW'):
        for filename,obj in generate(name).items():
            generated=json.dumps(obj,indent=2,sort_keys=True)+'\n'
            if (DATA/filename).read_text()!=generated:
                raise RuntimeError('FROZEN_STAGE_REPLAY_MISMATCH '+filename)
    return {'status':'BYTE_IDENTICAL_FROZEN_REFERENCE_REPLAY',
            'stage_count':len(FILES),'research_class':'SOFT_ONLY',
            'real_physical_source_authenticated':False,'E3G_transfer':False}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('create','replay'),required=True)
    a=ap.parse_args();print(json.dumps(run(a.stage),sort_keys=True))
