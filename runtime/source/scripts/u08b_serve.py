#!/usr/bin/env python3
"""Serve the bounded research broker on IPv4 loopback only."""
import argparse
from pathlib import Path
from wsgiref.simple_server import make_server
from ffbbp.u08b_broker_wsgi import BrokerApplication
from ffbbp.u08_co_journal import private_file


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True,help='Private owner/catalog directory, mode 0700')
    parser.add_argument('--token-file',required=True,help='Existing private mode-0600 regular file with bearer token')
    parser.add_argument('--port',type=int,default=8087)
    args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error('port must be 1024..65535')
    path=private_file(Path(args.token_file))
    if path.stat().st_size>1024:parser.error('token file too large')
    app=BrokerApplication(args.root,path.read_text().strip())
    with make_server('127.0.0.1',args.port,app) as server:
        print('Research broker listening on 127.0.0.1:'+str(args.port)+'; DENY_FULL_RELEASE',flush=True)
        server.serve_forever()

if __name__=='__main__':main()
