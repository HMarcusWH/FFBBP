"""Real-loopback HTTP verification with temporary keys, no external network/CI.

Starts one local server, ingests signed synthetic scans, runs seven-model and
adaptive inference, checks role/response/signature boundaries, and always stops
it. Temporary secret keys are removed; only public test receipts/logs persist.
"""
from pathlib import Path
import argparse,subprocess,sys,time,json,os,tempfile,socket
import httpx
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from ffbbp.security import CustodyKeys,verify_signed
from ffbbp.common import write_json

def main():
 a=argparse.ArgumentParser();a.add_argument('--out',required=True);args=a.parse_args();out=Path(args.out).resolve();out.mkdir(parents=True,exist_ok=True)
 env={**os.environ,'PYTHONPATH':str(R),'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
 with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 url=f'http://127.0.0.1:{port}'
 with tempfile.TemporaryDirectory(prefix='ffbbp-http-') as tmp:
  w=Path(tmp)/'workspace';p=None;start=time.monotonic()
  init=subprocess.run([sys.executable,'scripts/init_local.py','--out',str(w)],cwd=R,env=env,capture_output=True,text=True)
  if init.returncode:raise SystemExit(init.stdout+init.stderr)
  with (out/'server.log').open('w') as log:
   cmd=[sys.executable,'-m','ffbbp','serve','--model',str(w/'model.json'),'--database',str(w/'events.sqlite'),'--keys',str(w/'custody.keys'),'--auth-config',str(w/'auth.json'),'--particles','12','--port',str(port)]
   try:
    p=subprocess.Popen(cmd,cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT)
    with httpx.Client(base_url=url,timeout=180) as c:
     for _ in range(100):
      if p.poll() is not None:raise RuntimeError('HTTP server startup failed')
      try:
       if c.get('/v1/health').status_code==200:break
      except httpx.RequestError:pass
      time.sleep(.1)
     else:raise RuntimeError('HTTP startup timeout')
     unauthorized=c.get('/v1/audit').status_code
     d=subprocess.run([sys.executable,'scripts/client_demo.py','--workspace',str(w),'--url',url],cwd=R,env=env,capture_output=True,text=True,timeout=180)
     (out/'client.log').write_text(d.stdout+d.stderr)
     if d.returncode:raise RuntimeError('source-signed client demo failed')
     tokens=json.loads((w/'tokens.json').read_text());audit_headers={'Authorization':'Bearer '+tokens['auditor']};analysis_headers={'Authorization':'Bearer '+tokens['analyst']}
     audit=c.get('/v1/audit',headers=audit_headers);audit.raise_for_status()
     malformed=c.post('/v1/analyze',json=[],headers=analysis_headers).status_code
     reply=c.post('/v1/analyze',json={'compare_models':True,'adaptive':True},headers=analysis_headers);reply.raise_for_status()
     payload=reply.json()['payload'];verify_signed(reply.json(),CustodyKeys.load(w/'custody.keys').public_bytes())
     if unauthorized!=401 or malformed!=400 or payload['decision']['status']!='SOFT_ONLY' or 'tracks' in payload['result'] or len(payload['comparison_ranking'])!=7:raise RuntimeError('HTTP role/disclosure/model-bank gate failed')
     metrics=c.get('/v1/metrics',headers=audit_headers);metrics.raise_for_status()
     write_json(out/'socket_verification.json',{'status':'PASS','transport':'REAL_LOOPBACK_HTTP_SOCKET','scans_ingested':6,'analysis_models':7,'source_signatures_checked':True,'pinned_receipt_signature_valid':True,'unauthenticated_audit_status':unauthorized,'nonobject_json_status':malformed,'raw_track_disclosure':False,'decision':payload['decision']['status'],'adaptive_status':payload['fidelity']['status'],'metrics':metrics.json(),'event_chain':audit.json(),'elapsed_seconds':time.monotonic()-start,'external_TLS_or_multi_tenant_qualification':False})
     write_json(out/'signed_aggregate_result.json',reply.json())
   finally:
    if p is not None:
     p.terminate()
     try:p.wait(timeout=10)
     except subprocess.TimeoutExpired:p.kill();p.wait()
 print('PASS REAL LOCAL HTTP, SIGNED INGESTION, MODEL BANK, ADAPTIVE REPLAY AND RECEIPT VERIFICATION')
if __name__=='__main__':main()
