#!/usr/bin/env python3
"""Extract the exact declared wheel and checkpoint; no network or dependency shims."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,zipfile
from ffbbp.r02_detector_core import load_lock,Refusal,validate_runtime,validate_checkpoint

def stage(artifact,checkpoint_artifact,out):
 lock=load_lock();out=Path(out)
 if out.exists():raise Refusal('OUTPUT_ALREADY_EXISTS')
 for p,key in [(Path(artifact),'vendor_artifact_sha256'),(Path(checkpoint_artifact),'checkpoint_artifact_sha256')]:
  if hashlib.sha256(p.read_bytes()).hexdigest()!=lock[key]:raise Refusal('PROVIDER_ARCHIVE_DIGEST')
 with zipfile.ZipFile(artifact) as z:
  matches=[n for n in z.namelist() if n.endswith('.whl')]
  if len(matches)!=1:raise Refusal('WHEEL_SELECTION')
  wheel=z.read(matches[0])
 if hashlib.sha256(wheel).hexdigest()!=lock['wheel_sha256']:raise Refusal('WHEEL_DIGEST')
 import io
 with zipfile.ZipFile(io.BytesIO(wheel)) as z:
  names=[i.filename for i in z.infolist() if not i.is_dir()]
  if len(names)!=len(set(names)) or set(names)!=set(lock['runtime_members']):raise Refusal('WHEEL_MEMBERS')
  contents={}
  for name in names:
   p=PurePosixPath(name)
   if p.is_absolute() or '..' in p.parts:raise Refusal('UNSAFE_MEMBER')
   b=z.read(name)
   if hashlib.sha256(b).hexdigest()!=lock['runtime_members'][name]:raise Refusal('WHEEL_MEMBER_DIGEST')
   contents[name]=b
 with zipfile.ZipFile(checkpoint_artifact) as z:
  if z.namelist()!=['checkpoint_v1.8.pth']:raise Refusal('CHECKPOINT_MEMBERS')
  checkpoint=z.read('checkpoint_v1.8.pth')
 if hashlib.sha256(checkpoint).hexdigest()!=lock['checkpoint_sha256']:raise Refusal('CHECKPOINT_DIGEST')
 out.mkdir(parents=True,exist_ok=False)
 for name,b in contents.items():p=out/'runtime'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 (out/'checkpoint.pth').write_bytes(checkpoint)
 validate_runtime(out/'runtime',lock);validate_checkpoint(out/'checkpoint.pth',lock)
 result={'runtime':str((out/'runtime').resolve()),'checkpoint':str((out/'checkpoint.pth').resolve()),'profile':lock['profile'],'full_facade_executed':False}
 (out/'ENVIRONMENT.json').write_text(json.dumps(result,indent=2)+'\n');return result

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--artifact',required=True);p.add_argument('--checkpoint-artifact',required=True);p.add_argument('--out',required=True);a=p.parse_args();print(json.dumps(stage(a.artifact,a.checkpoint_artifact,a.out)))
