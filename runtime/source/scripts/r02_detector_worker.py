#!/usr/bin/env python3
"""Bounded offline raw-image worker; never accepts a URL or posterior result."""
import argparse,json,os,sys,tempfile
from pathlib import Path
from ffbbp.r02_detector_core import DetectorCore,ImageRequest,Refusal,strict_json

def main():
 p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--checkpoint',required=True);p.add_argument('--images',required=True);p.add_argument('--request',required=True);p.add_argument('--out',required=True)
 a=p.parse_args();out=Path(a.out)
 if out.exists():raise Refusal('OUTPUT_ALREADY_EXISTS')
 request=strict_json(Path(a.request).read_bytes())
 if set(request)!={'images'} or not isinstance(request['images'],list) or not 1<=len(request['images'])<=8:raise Refusal('BATCH_SCHEMA_OR_BUDGET')
 root=Path(a.images).resolve();pairs=[]
 for row in request['images']:
  if not isinstance(row,dict) or set(row)!={'filename','request'}:raise Refusal('BATCH_ROW_SCHEMA')
  name=row['filename']
  if not isinstance(name,str) or Path(name).name!=name or name in ('','.','..'):raise Refusal('IMAGE_PATH')
  path=root/name
  if path.is_symlink():raise Refusal('IMAGE_SYMLINK')
  pairs.append((path,ImageRequest.from_mapping(row['request'])))
 if len({r.source_id for _,r in pairs})!=len(pairs):raise Refusal('DUPLICATE_SOURCE_ID')
 detector=DetectorCore(a.runtime,a.checkpoint)
 values=[detector.predict(path,request) for path,request in pairs]
 payload={'schema':'FFBBP_R02_WORKER_RESULT_V1','results':values,'full_facade_executed':False,'posterior_authority':False}
 out.parent.mkdir(parents=True,exist_ok=True)
 fd,name=tempfile.mkstemp(dir=out.parent,prefix='.r02-',suffix='.tmp')
 try:
  with os.fdopen(fd,'w') as f:json.dump(payload,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
  os.replace(name,out)
 finally:
  if Path(name).exists():Path(name).unlink()
 print(json.dumps({'result':'PASS_RAW_IMAGE_CORE_EXECUTION','images':len(values),'detections':sum(len(v['detections']) for v in values)}))
 return 0

if __name__=='__main__':
 try:sys.exit(main())
 except Refusal as e:print(json.dumps({'result':'REFUSE','reason':str(e)}));sys.exit(2)
