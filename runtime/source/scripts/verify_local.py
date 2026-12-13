"""Offline local verification. Writes new receipts outside immutable evidence/.

Use --frozen-b16 to rebuild and rerun the independent MPFR reference from an
untouched archive. No GitHub Actions and no Lean are invoked.
"""
from pathlib import Path
import argparse,sys,subprocess,json,time,tempfile,zipfile,hashlib,os
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from ffbbp.common import write_json

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--http',action='store_true');p.add_argument('--benchmark',action='store_true');p.add_argument('--frozen-b16',action='store_true');a=p.parse_args();out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
 if R/'evidence'==out or R/'evidence' in out.parents:raise SystemExit('Do not overwrite immutable packaged evidence')
 files=sorted(list((R/'ffbbp').glob('*.py'))+list((R/'tests').glob('*.py'))+list((R/'scripts').glob('*.py')));source={str(p.relative_to(R)):sha(p) for p in files};gates=[]
 env=os.environ.copy();env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONHASHSEED='0')
 def run(name,cmd,cwd=R):
  log=out/(name+'.log');start=time.monotonic()
  with log.open('w') as f:r=subprocess.run(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
  gates.append({'name':name,'exit_code':r.returncode,'seconds':time.monotonic()-start,'log_sha256':sha(log)})
  print(name,'PASS' if r.returncode==0 else 'FAIL',flush=True)
  if r.returncode:raise SystemExit(log.read_text()[-8000:])
 run('tests',[sys.executable,'-m','pytest','-q','tests','--junitxml',str(out/'tests.xml')])
 run('doctor',[sys.executable,'-m','ffbbp','doctor'])
 if a.http:run('http_socket',[sys.executable,'scripts/verify_http.py','--out',str(out/'http')])
 if a.benchmark:run('benchmark',[sys.executable,'scripts/benchmark.py','--out',str(out/'benchmark.json')])
 if a.frozen_b16:
  archive=next((R/'frozen').glob('*MPFR256*.zip'));original=sha(archive)
  with tempfile.TemporaryDirectory(prefix='ffbbp-b16-verify-') as d:
   with zipfile.ZipFile(archive) as z:
    for member in z.infolist():
     q=Path(d)/member.filename
     if not q.resolve().is_relative_to(Path(d).resolve()):raise SystemExit('unsafe archive path')
    z.extractall(d)
   b=Path(d)/'FFBBP_B16_JANOSSY_MPFR256';run('b16_mpfr',[sys.executable,'scripts/run_local_verification.py'],cwd=b)
   for name in ['mpfr_256_n18_final.json','verification_manifest.json']:(out/('b16_'+name)).write_bytes((b/'results'/name).read_bytes())
  if sha(archive)!=original:raise SystemExit('frozen archive mutated')
 for path,h in source.items():
  if sha(R/path)!=h:raise SystemExit('source changed during local verification')
 write_json(out/'LOCAL_RUN_RECEIPT.json',{'status':'PASS','gates':gates,'source_sha256':source,'frozen_b16_requested':a.frozen_b16,'benchmark_requested':a.benchmark,'real_http_requested':a.http,'CI':False,'Lean':False,'operational_qualification':False})
 print('PASS LOCAL VERIFICATION',out)
if __name__=='__main__':main()
