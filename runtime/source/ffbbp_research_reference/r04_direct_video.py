"""Independent adapter invocation: unchanged RF-DETR and BYTETracker once per process.

Does not call the R04 video bridge; shares upstream algorithms, not an independent
scientific detector or tracking validation. Requires a pinned derived-image manifest.
"""
from pathlib import Path
import hashlib,json
from ffbbp_research_reference.r02_detector_oracle import direct_campaign
from ffbbp_research_reference.u08c_native_oracle import direct_tracker_rows
from ffbbp.u08_mot_native import SequenceInfo,mot_result_bytes
from ffbbp.u08c_bytetrack import ByteTrackConfig,admit_bytetrack

def direct_video(manifest:dict,frames:Path,runtime:Path,checkpoint:Path,out:Path)->dict:
    if out.exists():raise ValueError('FRESH_DIRECT_OUTPUT_REQUIRED')
    out.mkdir(parents=True)
    allimgs=[{'source_id':f"{c['name']}_{f['ordinal']}",'filename':f['filename'],
              'sha256':f['sha256'],'width':f['width'],'height':f['height']}
             for c in manifest['clips'] for f in c['frames']]
    # Exactly one native RF-DETR initialization across both 30-frame clips.
    ref=direct_campaign(runtime,checkpoint,frames,{'threshold':.5,'images':allimgs},out/'detector')
    final=[];offset=0
    for clip in manifest['clips']:
        selected=ref['rows'][offset:offset+len(clip['frames'])];offset+=len(clip['frames'])
        byframe=[];source_row=1
        for image in selected:
            rec=[]
            for det in image['detections']:
                x1,y1,x2,y2=det['xyxy']
                rec.append({'source_row':source_row,'tlwh':[x1,y1,x2-x1,y2-y1], 'score':det['score']})
                source_row+=1
            byframe.append(rec)
        admit_bytetrack(allow_native_research=True)
        info=SequenceInfo(clip['name'],len(byframe),1280,720,30.0)
        rows=direct_tracker_rows(byframe,info,ByteTrackConfig())
        final.append({'name':clip['name'],'frames':len(byframe),'detector_outputs':selected,
                      'native_detections':byframe,'tracking_rows':rows,
                      'tracking_output_sha256':hashlib.sha256(mot_result_bytes(rows,info)).hexdigest()})
    # Large tensor inspection archives are only intermediate diagnostics; the
    # retained raw hash receipts and finite detection outputs are sufficient for parity.
    for x in (out/'detector').glob('*.npz'):x.unlink()
    response={'schema':'FFBBP_R04_INDEPENDENT_ADAPTER_REFERENCE_V1','clips':final,
              'trained_detector_calls':len(allimgs),'single_native_model_init':True,
              'shares_upstream_algorithms':True,'external_confirmation':False,
              'production_authorized':False}
    (out/'DIRECT_NATIVE.json').write_text(json.dumps(response,sort_keys=True,indent=2,allow_nan=False)+'\n')
    return response
