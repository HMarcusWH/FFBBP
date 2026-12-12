"""Create a runnable local signed-source demo; NEVER ships pre-generated secrets."""
from pathlib import Path
import argparse,sys,json,secrets,os
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from ffbbp.security import CustodyKeys,b64
from ffbbp.gaussian_model import gaussian_example
from ffbbp.simulate import simulate
from ffbbp.observations import write_jsonl
from ffbbp.common import write_json
from ffbbp.api import token_digest

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();d=Path(a.out)
 if d.exists():raise SystemExit('Choose a NEW workspace; existing keys are never overwritten.')
 d.mkdir(parents=True,mode=0o700);keys=CustodyKeys.generate();keys.save(d/'custody.keys')
 source=Ed25519PrivateKey.generate();pem=source.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption());path=d/'source-private.pem';path.write_bytes(pem);path.chmod(0o600)
 pub=source.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw);tokens={r:secrets.token_urlsafe(32) for r in ['ingestor','analyst','auditor','admin']}
 auth={'credentials':{token_digest(t):{'role':r,**({'sources':['simulated-sensor']} if r=='ingestor' else {})} for r,t in tokens.items()},'source_public_keys':{'simulated-sensor':b64(pub)}}
 write_json(d/'auth.json',auth);write_json(d/'tokens.json',tokens);(d/'tokens.json').chmod(0o600)
 m=gaussian_example();write_json(d/'model.json',m.to_dict());ss,_=simulate(m,6,101);write_jsonl(d/'observations.jsonl',ss)
 print('Created PRIVATE local workspace:',d)
 print(f'python -m ffbbp serve --model "{d}/model.json" --database "{d}/events.sqlite" --keys "{d}/custody.keys" --auth-config "{d}/auth.json"')
 print(f'python scripts/client_demo.py --workspace "{d}"')
if __name__=='__main__':main()
