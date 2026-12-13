#!/usr/bin/env python3
"""Dedicated local evaluator; no mutation of the posterior-owner process."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.common import Refusal,digest,write_json
from ffbbp.u08_native_eval import evaluate_bundle

def main():
    if len(sys.argv)!=2:raise Refusal('exactly one request path required')
    request=json.loads(Path(sys.argv[1]).read_text());d=request.pop('content_digest',None)
    if digest(request)!=d or request.get('schema')!='U08_NATIVE_EVALUATION_REQUEST_V1':raise Refusal('request identity')
    result=evaluate_bundle(request['bundle_root'],request['bundle_digest'],request['native_root'],request['lock'],max_similarity_pairs=request['max_similarity_pairs'])
    write_json(request['result_path'],result)
    print(json.dumps({'status':'PASS_LOCAL_NATIVE_TRACKEVAL','bundle_digest':result['bundle_digest'],
        'programme_release':'DENY_FULL_RELEASE'}))

if __name__=='__main__':main()
