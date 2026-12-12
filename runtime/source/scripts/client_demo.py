"""Exercise signed scan ingestion and analysis against an already running local API."""
from pathlib import Path
import argparse,sys,json
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
import httpx
from cryptography.hazmat.primitives import serialization
from ffbbp.observations import load_jsonl
from ffbbp.security import source_signature
from ffbbp.common import write_json

def main():
 p=argparse.ArgumentParser();p.add_argument('--workspace',required=True);p.add_argument('--url',default='http://127.0.0.1:8765');a=p.parse_args();w=Path(a.workspace)
 if not a.url.startswith(('http://127.0.0.1:','https://','http://localhost:')):raise SystemExit('Use loopback HTTP or authenticated TLS.')
 tokens=json.loads((w/'tokens.json').read_text());key=serialization.load_pem_private_key((w/'source-private.pem').read_bytes(),password=None)
 with httpx.Client(base_url=a.url,timeout=180.) as client:
  for scan in load_jsonl(w/'observations.jsonl'):
   r=client.post('/v1/scans',json={'scan':scan.to_dict(),'signature':source_signature(scan,key)},headers={'Authorization':'Bearer '+tokens['ingestor']});r.raise_for_status();print(r.json())
  r=client.post('/v1/analyze',json={},headers={'Authorization':'Bearer '+tokens['analyst']});r.raise_for_status();write_json(w/'signed-result.json',r.json());print('Saved signed diagnostic result')
if __name__=='__main__':main()
