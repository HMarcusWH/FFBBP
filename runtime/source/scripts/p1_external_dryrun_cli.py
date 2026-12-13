#!/usr/bin/env python3
"""FFBBP P1 external-evidence prototype: NO real-source enrollment or inference.

All roots/heads must be pinned out of band; the program cannot create trust.
No automatic URL access, no private-key operations, no payload persistence.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from ffbbp import p1_external_enrollment_v1 as e
from ffbbp import p1_external_operator_v1 as operator


def json_file(path):
    raw=Path(path).read_bytes()
    return e.strict_loads(raw)


def main(argv=None):
    p=argparse.ArgumentParser(description='FFBBP P1 real-source evidence DRY RUN ONLY (never admits real sources)')
    p.add_argument('--root',required=True,type=Path,help='externally governed public-root manifest JSON')
    p.add_argument('--root-sha256',required=True,help='out-of-band expected root SHA-256')
    p.add_argument('--revocations',required=True,type=Path,help='governance signed revocation chain')
    p.add_argument('--expected-head',required=True,help='out-of-band expected revocation chain head')
    p.add_argument('--audit-db',required=True,type=Path,help='local authenticated operator audit store')
    sub=p.add_subparsers(dest='command',required=True)
    run=sub.add_parser('dry-run-import',help='authenticated SOURCE DRY RUN; no import, no posterior')
    run.add_argument('--dossier',required=True,type=Path)
    run.add_argument('--operator-request',required=True,type=Path)
    run.add_argument('--source-file',type=Path,help='explicit local source bytes for hash check; never uploaded')
    sub.add_parser('replay-audit',help='verify local audit chain without performing inference')
    sub.add_parser('serve-loopback',help='local-only WSGI demo, no data ingestion')
    a=p.parse_args(argv)
    try:
        root=json_file(a.root);chain=json_file(a.revocations)
        svc=operator.DryRunOperatorService(root,a.root_sha256,chain,a.expected_head,a.audit_db)
        if a.command=='replay-audit':out=svc.audit_replay()
        elif a.command=='serve-loopback':
            from wsgiref.simple_server import make_server
            # 127.0.0.1 is hardcoded; do not offer an Internet-facing server.
            with make_server('127.0.0.1',8765,operator.wsgi_app(svc,time.time_ns)) as httpd:
                print('FFBBP dry-run-only on loopback 127.0.0.1:8765',file=sys.stderr)
                httpd.serve_forever()
            return 2
        else:
            dossier=json_file(a.dossier);signed_request=json_file(a.operator_request)
            bytes_data=None
            if a.source_file is not None:
                if a.source_file.is_symlink():e.fail('SYMLINK_SOURCE_UNSUPPORTED')
                if not a.source_file.is_file() or a.source_file.stat().st_size>e.MAX_SOURCE_BYTES:
                    e.fail('SOURCE_FILE_UNSUPPORTED_OR_TOO_LARGE')
                bytes_data=a.source_file.read_bytes()
            out=svc.handle(signed_request,dossier,now_ns=time.time_ns(),source_bytes=bytes_data)
        print(json.dumps(out,sort_keys=True,indent=2))
        # A dry-run real-source request always has a non-success admission exit.
        return 2 if a.command=='dry-run-import' else 0
    except (e.Refusal,ValueError,TypeError,KeyError,OSError) as err:
        print(json.dumps({'decision':'REFUSED','reason':getattr(err,'code','UNAVAILABLE_OR_INVALID'),
                          'claim':'PRIVATE_SOFT_ONLY_ABSTAIN'},sort_keys=True))
        return 2

if __name__=='__main__':sys.exit(main())
