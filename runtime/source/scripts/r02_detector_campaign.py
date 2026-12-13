#!/usr/bin/env python3
"""Execute the frozen development pixel study; no accuracy benchmark promotion."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys,time
from datetime import datetime,timezone
import numpy as np
from ffbbp.r02_detector_core import DetectorCore,ImageRequest,canonical,load_lock,strict_json,Refusal
from ffbbp_research_reference.r02_detector_oracle import numpy_prepare,numpy_decode


def write(path,obj):
 Path(path).write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+'\n')


def main():
 p=argparse.ArgumentParser();p.add_argument('--runtime',type=Path,required=True);p.add_argument('--checkpoint',type=Path,required=True);p.add_argument('--images',type=Path,required=True);p.add_argument('--protocol',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
 protocol=strict_json(a.protocol.read_bytes());lock=load_lock()
 if protocol['profile']!=lock['profile'] or not 1<=len(protocol['images'])<=lock['max_images']:raise Refusal('PROTOCOL')
 from PIL import Image
 start=datetime.now(timezone.utc).isoformat();clock=time.perf_counter()
 core=DetectorCore(a.runtime,a.checkpoint);primary=[];checks=[]
 for entry in protocol['images']:
  image=a.images/entry['filename']
  request=ImageRequest(entry['source_id'],entry['sha256'],entry['width'],entry['height'],entry['role'],protocol['threshold'])
  result,tensors=core.predict(image,request,tensors=True);primary.append(result)
  np.savez_compressed(a.out/(entry['source_id']+'.npz'),**tensors)
  with Image.open(image) as im:rgb=np.array(im.convert('RGB'),dtype=np.uint8)
  independent=numpy_prepare(rgb)
  pre_error=float(np.max(np.abs(independent-tensors['preprocessed'])))
  ref=numpy_decode(tensors['pred_logits'],tensors['pred_boxes'],entry['width'],entry['height'],protocol['threshold'])
  rows=result['detections'];ids=[r['logit_slot'] for r in rows]
  same_ids=ids==ref['labels'].tolist()
  score_error=float(np.max(np.abs(np.array([r['score'] for r in rows])-ref['scores']))) if rows and same_ids else (0. if not rows and same_ids else None)
  box_error=float(np.max(np.abs(np.array([r['xyxy'] for r in rows])-ref['boxes']))) if rows and same_ids else (0. if not rows and same_ids else None)
  ok=bool(same_ids and pre_error<=protocol['preprocess_atol'] and score_error<=protocol['scores_atol'] and box_error<=protocol['boxes_atol_pixels'])
  checks.append({'source_id':entry['source_id'],'detections':len(rows),'preprocess_max_abs':pre_error,'same_ids_and_order':same_ids,'scores_max_abs':score_error,'boxes_max_abs_pixels':box_error,'accepted':ok})
 write(a.out/'ADAPTER_RESULTS.json',{'results':primary});write(a.out/'NUMPY_CHECKS.json',checks)
 # A completely separate interpreter calls native low-level modules directly,
 # without importing this adapter. It is the same network and same checkpoint.
 code='from pathlib import Path;import json;from ffbbp_research_reference.r02_detector_oracle import direct_campaign;direct_campaign(Path(%r),Path(%r),Path(%r),json.load(open(%r)),Path(%r))'%(str(a.runtime),str(a.checkpoint),str(a.images),str(a.protocol),str(a.out/'direct'))
 command=[sys.executable,'-B','-c',code];dstart=datetime.now(timezone.utc).isoformat()
 with (a.out/'direct.stdout').open('wb') as so,(a.out/'direct.stderr').open('wb') as se:
  r=subprocess.run(command,stdout=so,stderr=se,env=os.environ.copy(),timeout=180)
 write(a.out/'DIRECT_PROCESS.json',{'argv':command,'exit_code':r.returncode,'start_utc':dstart,'end_utc':datetime.now(timezone.utc).isoformat(),'timeout':False})
 if r.returncode:raise RuntimeError('direct native campaign failed')
 direct=strict_json((a.out/'direct/DIRECT_NATIVE.json').read_bytes())
 comparisons=[]
 for primary_row,direct_row in zip(primary,direct['rows']):
  comparisons.append({'source_id':direct_row['source_id'],'matched':all(primary_row[k]==direct_row[k] for k in ['detections','preprocessed_sha256','raw_logits_sha256','raw_boxes_sha256'])})
 if len(primary)!=len(direct['rows']):raise Refusal('REFERENCE_IMAGE_COVERAGE')
 # Actual documented worker entrypoint, not merely calls to an internal function.
 req={'images':[{'filename':e['filename'],'request':{k:e[k] for k in ['source_id','sha256','width','height','role']}|{'threshold':protocol['threshold']}} for e in protocol['images']]}
 write(a.out/'WORKER_REQUEST.json',req)
 cmd=[sys.executable,'-B',str(Path(__file__).with_name('r02_detector_worker.py')),'--runtime',str(a.runtime),'--checkpoint',str(a.checkpoint),'--images',str(a.images),'--request',str(a.out/'WORKER_REQUEST.json'),'--out',str(a.out/'WORKER_RESULT.json')]
 wstart=datetime.now(timezone.utc).isoformat()
 with (a.out/'worker.stdout').open('wb') as so,(a.out/'worker.stderr').open('wb') as se:r=subprocess.run(cmd,stdout=so,stderr=se,timeout=180,env=os.environ.copy())
 write(a.out/'WORKER_PROCESS.json',{'argv':cmd,'exit_code':r.returncode,'start_utc':wstart,'end_utc':datetime.now(timezone.utc).isoformat(),'timeout':False})
 if r.returncode:raise RuntimeError('actual worker CLI failed')
 worker=strict_json((a.out/'WORKER_RESULT.json').read_bytes())
 same_worker=worker['results']==primary
 # Uniform synthetic controls are retained regardless of detector response.
 controls=[]
 for name,value in [('solid_black',0),('solid_midgray',127)]:
  path=a.out/(name+'.png');Image.new('RGB',(64,64),(value,)*3).save(path)
  req=ImageRequest(name,hashlib.sha256(path.read_bytes()).hexdigest(),64,64,threshold=protocol['threshold'])
  controls.append(core.predict(path,req))
 write(a.out/'SYNTHETIC_CONTROLS.json',controls)
 report={'schema':'FFBBP_R02_NATIVE_IMAGE_ACCEPTANCE_V1','profile':lock['profile'],'accepted':all(x['accepted'] for x in checks) and all(x['matched'] for x in comparisons) and same_worker,
   'real_sample_photos':len(primary),'synthetic_controls':len(controls),'total_photo_detections':sum(len(r['detections']) for r in primary),
   'strict_checkpoint_entries':core.load_receipt['state_entries'],'native_direct_comparisons':comparisons,'worker_results_equal':same_worker,
   'max_preprocess_difference':max(x['preprocess_max_abs'] for x in checks),'max_score_difference':max(x['scores_max_abs'] for x in checks),'max_box_difference_pixels':max(x['boxes_max_abs_pixels'] for x in checks),
   'semantic_results_sha256':hashlib.sha256(canonical(primary)).hexdigest(),'start_utc':start,'end_utc':datetime.now(timezone.utc).isoformat(),'elapsed_seconds':time.perf_counter()-clock,
   'newly_trained':False,'uses_upstream_pretrained_checkpoint':True,'public_RFDETR_predict_executed':False,'benchmark_accuracy_qualified':False,'MOT17_raw_images_executed':False,'calibrated_observations':False,'posterior_authority':False,'independent_scientific_validation':False,'programme_release':'DENY_FULL_RELEASE'}
 write(a.out/'ACCEPTANCE.json',report);print(json.dumps(report,indent=2));return 0 if report['accepted'] else 1

if __name__=='__main__':sys.exit(main())
