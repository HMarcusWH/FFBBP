"""Separate direct-native orchestration over the SAME RF-DETR and BYTETracker.

No FFBBP R03 bridge is used; this is adapter parity, not independent tracking
science. All input scenes are still-image development controls.
"""
from __future__ import annotations
from pathlib import Path
import hashlib,json
from ffbbp_research_reference.r02_detector_oracle import direct_campaign
from ffbbp_research_reference.u08c_native_oracle import direct_tracker_rows
from ffbbp.u08_mot_native import SequenceInfo, mot_result_bytes
from ffbbp.u08c_bytetrack import ByteTrackConfig, admit_bytetrack


def direct_reference(scenes,images:Path,runtime:Path,checkpoint:Path,out:Path):
    if out.exists(): raise ValueError('fresh result directory required')
    out.mkdir(parents=True)
    all_images=[]
    for scene in scenes:
        all_images.extend({'source_id':f'{scene.name}_{f.frame}', 'filename':f.filename,
                           'sha256':f.source_sha256,'width':f.width,'height':f.height} for f in scene.frames)
    # Genuine R02 low-level detector is bootstrapped only once per clean Python
    # process. The independent path then splits its returned rows per scene.
    detector=direct_campaign(runtime,checkpoint,images,{'threshold':.5,'images':all_images},out/'detector')
    final=[];offset=0
    for scene in scenes:
        selected=detector['rows'][offset:offset+len(scene.frames)]
        offset+=len(scene.frames)
        byframe=[];source_row=1
        for image in selected:
            records=[]
            for d in image['detections']:
                x1,y1,x2,y2=d['xyxy']
                records.append({'source_row':source_row,'tlwh':[x1,y1,x2-x1,y2-y1], 'score':d['score']})
                source_row+=1
            byframe.append(records)
        config=ByteTrackConfig()
        # This is the native import and association, not the R03 adapter.
        admit_bytetrack(allow_native_research=True)
        info=SequenceInfo(scene.name,len(byframe),scene.frames[0].width,scene.frames[0].height,scene.fps)
        rows=direct_tracker_rows(byframe,info,config)
        final.append({'scene':scene.name,'detector_outputs':selected,'native_detections':byframe,
                      'tracking_rows':rows,'tracking_output_sha256':hashlib.sha256(mot_result_bytes(rows,info)).hexdigest(),
                      'same_upstream_models':True,'independent_scientific_validation':False})
    payload={'schema':'FFBBP_R03_DIRECT_NATIVE_V1','scenes':final,'trained_detector':True,
             'same_upstream_models':True,'production_authorized':False}
    (out/'DIRECT_NATIVE.json').write_text(json.dumps(payload,sort_keys=True,indent=2,allow_nan=False)+'\n')
    return payload
