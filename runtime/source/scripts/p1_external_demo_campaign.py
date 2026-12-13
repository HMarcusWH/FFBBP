#!/usr/bin/env python3
"""Rebuild a public SYNTHETIC enrollment demonstration from ephemeral role keys.

The six private keys are generated in memory, used for test-only signatures and
not written to disk. There is no production root, real source, measured clock,
actual grant or independent administrator in this demonstration.
"""
from __future__ import annotations
import argparse, importlib.util, json
from pathlib import Path
from ffbbp import p1_external_enrollment_v1 as e
from ffbbp import p1_external_operator_v1 as op


def write_json(path,record):
    path.write_bytes(e.canonical(record)+b'\n')


def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(argv)
    out=a.output
    if out.is_symlink() or (out.exists() and any(out.iterdir())):e.fail('OUTPUT_DIRECTORY_MUST_BE_EMPTY')
    out.mkdir(parents=True,exist_ok=True)
    # Test-only fixture from the retained test source; not a privileged signer utility.
    path=Path(__file__).resolve().parents[1]/'tests'/'test_p1_external_enrollment.py'
    spec=importlib.util.spec_from_file_location('p1_external_fixture_tests',path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    f=mod.fixture()
    (out/'SYNTHETIC_BYTES.txt').write_bytes(f['source'])
    for name,obj in [('PUBLIC_ROOT.json',f['root']),('SIGNED_DOSSIER.json',f['dossier']),
                     ('SIGNED_REVOCATIONS.json',f['chain']),('SIGNED_OPERATOR.json',f['operation']())]:
        write_json(out/name,obj)
    write_json(out/'PINNED_HASHES_SIMULATED.json',{
      'schema':e.SCHEMA+'_SIMULATED_PINS','root_sha256':f['root_sha'],
      'revocation_head_sha256':f['head'],'now_ns':mod.NOW,
      'origin':'SAME_PROCESS_EPHEMERAL_SIGNERS_NOT_EXTERNAL_ADMINISTRATION',
      'private_keys_saved':False,'real_source_admitted':False})
    svc=op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],out/'OPERATOR_AUDIT.sqlite')
    result=svc.handle(f['operation'](),f['dossier'],now_ns=mod.NOW,source_bytes=f['source'])
    write_json(out/'DRY_RUN_DENIAL.json',result)
    from tools.verify_p1_external_evidence_independent import independent_verify
    independent=independent_verify(f['root'],f['dossier'],f['chain'],f['root_sha'],f['head'],
        f['source'],mod.NOW,f['operation'](),out/'OPERATOR_AUDIT.sqlite')
    write_json(out/'INDEPENDENT_READBACK.json',independent)
    assert independent['signatures_checked']==6
    assert result['result']['posterior_allowed'] is False
    assert independent['operator_audit_entries']==1
    print(json.dumps({'campaign':'PASS_SCOPED_SYNTHETIC_ONLY',
          'root_sha256':f['root_sha'],'revocation_head_sha256':f['head'],
          'operator_audit_head_sha256':independent['operator_audit_head_sha256'],
          'private_keys_exported':False,'real_source_authorized':False},sort_keys=True))
if __name__=='__main__':main()
