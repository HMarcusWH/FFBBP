"""R04 bounded public-demo-video research comparator. No identity or posterior authority.

Preserves the original video digest, frame ordinals, nominal clock, derived PNG
bytes, RF-DETR native output slots, ByteTrack source-row ancestry and native tracks.
The RF-DETR and ByteTrack implementations are from R02/R03 unchanged.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any
import hashlib, json, math, re
from .r02_detector_core import DetectorCore, ImageRequest, sha256
from .r03_scene_pipeline import boxes_to_native
from .u08_mot_native import SequenceInfo, mot_result_bytes
from .u08c_bytetrack import ByteTrackConfig, run_bytetrack

SCHEMA='FFBBP_R04_BOUNDED_DEVELOPMENT_VIDEO_V1'
ROLE='PUBLIC_DEMO_VIDEO_DEVELOPMENT_NOT_BENCHMARK'
CLIP_COUNT=2
FRAMES_PER_CLIP=30
MAX_FRAMES=60
VIDEO_SHA256='4bbe5bf11fe8967b28a900fd2add4949aba89b62076eaa03d0c55cdf7dd41397'
ARCHIVE_SHA256='052929d14fceb3f1fe0db52d635a01b4a0638b212c64fca527423d6b6fda31d1'
# SHA-256 of canonical JSON for the independently retained R04 release protocol.
PROTOCOL_SHA256='9951dd4d0b8af3157d1d6e6e8f915f6db183654f33b1fab798402a7a9214867c'
class Refusal(ValueError): pass

def _dig(p:Path)->str: return sha256(p.read_bytes())

def validate_manifest(manifest:Any, image_dir:Path, *, verify_bytes:bool=True)->dict:
    """Fail closed on schema and video ancestry; accepts only frozen 2x30 shape."""
    if not isinstance(manifest,dict) or set(manifest)!={'schema','role','video','clips','posterior_authority','calibrated','production_authorized'}:
        raise Refusal('MANIFEST_SCHEMA')
    if manifest['schema']!=SCHEMA or manifest['role']!=ROLE or any(manifest[k] is not False for k in ('posterior_authority','calibrated','production_authorized')):
        raise Refusal('MANIFEST_AUTHORITY')
    v=manifest['video']
    if not isinstance(v,dict) or set(v)!={'filename','sha256','source_archive_sha256','fps_numerator','fps_denominator','frames','width','height'}:
        raise Refusal('VIDEO_SCHEMA')
    if v['filename']!='palace.mp4' or v['sha256'] != VIDEO_SHA256 or v['source_archive_sha256'] != ARCHIVE_SHA256:
        raise Refusal('VIDEO_IDENTITY')
    if any(type(v[k]) is not int for k in ('fps_numerator','fps_denominator','frames','width','height')) or (v['fps_numerator'],v['fps_denominator'],v['frames'],v['width'],v['height']) != (30,1,329,1280,720):
        raise Refusal('VIDEO_DECLARATION')
    if not isinstance(manifest['clips'],list) or len(manifest['clips'])!=CLIP_COUNT:
        raise Refusal('CLIP_COUNT')
    seen=set();allrgb=set()
    for name,start,clip in zip(('Palace_A','Palace_B'),(1,151),manifest['clips']):
        if not isinstance(clip,dict) or set(clip)!={'name','start_frame','frames','role'} or clip['name']!=name or type(clip['start_frame']) is not int or clip['start_frame']!=start or clip['role']!=ROLE:
            raise Refusal('CLIP_SCHEMA')
        fs=clip['frames']
        if not isinstance(fs,list) or len(fs)!=FRAMES_PER_CLIP: raise Refusal('CLIP_BUDGET')
        for i,f in enumerate(fs,1):
            if not isinstance(f,dict) or set(f)!={'ordinal','source_frame','pts_ms_nominal','filename','sha256','rgb_sha256','width','height'}: raise Refusal('FRAME_SCHEMA')
            fr=start+i-1
            if type(f['ordinal']) is not int or f['ordinal']!=i or type(f['source_frame']) is not int or f['source_frame']!=fr:
                raise Refusal('CONTIGUOUS_SOURCE_FRAMES')
            if type(f['pts_ms_nominal']) is not int or f['pts_ms_nominal'] != ((fr-1)*1000)//30:
                raise Refusal('NOMINAL_TIME')
            expected=f'{name}_frame_{fr:06d}.png'
            if f['filename']!=expected or type(f['filename']) is not str or f['width']!=1280 or f['height']!=720 or type(f['width']) is not int or type(f['height']) is not int:
                raise Refusal('FRAME_DIMENSIONS_OR_PATH')
            if any(not isinstance(f[k],str) or not re.fullmatch(r'[0-9a-f]{64}',f[k]) for k in ('sha256','rgb_sha256')):
                raise Refusal('FRAME_HASH')
            if f['source_frame'] in seen or f['rgb_sha256'] in allrgb: raise Refusal('DUPLICATE_FRAME_OR_PIXELS')
            seen.add(fr);allrgb.add(f['rgb_sha256'])
            if verify_bytes:
                p=Path(image_dir)/expected
                if p.is_symlink() or not p.is_file() or p.stat().st_size>16_777_216 or _dig(p)!=f['sha256']:
                    raise Refusal('FRAME_BYTES')
    if len(seen)!=MAX_FRAMES:raise Refusal('TOTAL_FRAME_BUDGET')
    raw=json.dumps(manifest,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    if sha256(raw)!=PROTOCOL_SHA256:
        raise Refusal('PROTOCOL_IDENTITY')
    return manifest

def stage_video(video:Path,archive_digest:str,out:Path)->dict:
    """Decode exactly the pinned windows, publish hashed source-derived PNG frames."""
    import cv2
    video=Path(video);out=Path(out)
    if out.exists() or video.is_symlink() or not video.is_file() or video.stat().st_size>10_000_000:
        raise Refusal('STAGING_LOCATION_OR_SIZE')
    b=video.read_bytes();video_digest=sha256(b)
    if len(b)!=5909113 or video_digest!=VIDEO_SHA256 or archive_digest!=ARCHIVE_SHA256:raise Refusal('PINNED_VIDEO_SOURCE')
    cap=cv2.VideoCapture(str(video))
    if not cap.isOpened():raise Refusal('DECODE_FAILED')
    try:
        if (int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),round(cap.get(cv2.CAP_PROP_FPS))) != (329,1280,720,30):
            raise Refusal('VIDEO_METADATA')
        out.mkdir(parents=True)
        allframes={}; frameidx=0
        for num in range(1,181):
            ok,bgr=cap.read()
            if not ok or bgr is None:raise Refusal('VIDEO_TRUNCATED')
            frameidx+=1
            if num<=30 or 151<=num<=180:
                name='Palace_A' if num<=30 else 'Palace_B'
                png=f'{name}_frame_{num:06d}.png'
                success,encoded=cv2.imencode('.png',bgr,[cv2.IMWRITE_PNG_COMPRESSION,3])
                if not success:raise Refusal('ENCODE_FAILED')
                data=bytes(encoded)
                (out/png).write_bytes(data)
                rgb=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
                allframes[num]={
                    'ordinal':num if num<=30 else num-150,'source_frame':num,
                    'pts_ms_nominal':((num-1)*1000)//30,'filename':png,'sha256':sha256(data),
                    'rgb_sha256':sha256(rgb.tobytes()),'width':1280,'height':720}
        clips=[{'name':name,'start_frame':start,'role':ROLE,'frames':[allframes[i] for i in range(start,start+30)]}
               for name,start in (('Palace_A',1),('Palace_B',151))]
        manifest={'schema':SCHEMA,'role':ROLE,'video':{'filename':'palace.mp4','sha256':video_digest,
                  'source_archive_sha256':archive_digest,'fps_numerator':30,'fps_denominator':1,
                  'frames':329,'width':1280,'height':720},'clips':clips,'posterior_authority':False,
                  'calibrated':False,'production_authorized':False}
        validate_manifest(manifest,out)
        return manifest
    finally:cap.release()

def execute_video(manifest:dict,frames:Path,detector:DetectorCore,*,validate:bool=True)->dict:
    if validate is not True:
        raise Refusal('PROTOCOL_VALIDATION_REQUIRED')
    validate_manifest(manifest,frames)
    if type(detector) is not DetectorCore:raise Refusal('GENUINE_DETECTOR_REQUIRED')
    results=[]
    for clip in manifest['clips']:
        input_receipts=[];native=[];ancestry=[];source_row=1
        for f in clip['frames']:
            req=ImageRequest(f"{clip['name']}_{f['ordinal']}",f['sha256'],1280,720,threshold=.5)
            output=detector.predict(Path(frames)/f['filename'],req)
            if output['source']['rgb_sha256']!=f['rgb_sha256']:raise Refusal('DECODE_PROVENANCE')
            data=boxes_to_native(output['detections'],1280,720,source_row,.5)
            for j,d in enumerate(data):
                ancestry.append({'source_row':d['source_row'],'source_frame':f['source_frame'],
                                 'encoded_sha256':f['sha256'],'category_slot':output['detections'][j]['logit_slot'],
                                 'score_is_calibrated':False})
            source_row+=len(data);native.append(data)
            input_receipts.append({'frame':f['source_frame'],'ordinal':f['ordinal'],
               'encoded_sha256':f['sha256'],'rgb_sha256':f['rgb_sha256'],
               'detections':output['detections'],'preprocessed_sha256':output['preprocessed_sha256'],
               'raw_logits_sha256':output['raw_logits_sha256'],'raw_boxes_sha256':output['raw_boxes_sha256']})
        info=SequenceInfo(clip['name'],len(native),1280,720,30.0)
        tracker=run_bytetrack(native,info,ByteTrackConfig(),allow_native_research=True)
        rows=tracker.pop('output_rows')
        results.append({'name':clip['name'],'start_frame':clip['start_frame'],
                        'frames':len(native),'input_receipts':input_receipts,'native_detections':native,
                        'detection_ancestry':ancestry,'tracking_rows':rows,
                        'tracking_output_sha256':sha256(mot_result_bytes(rows,info)),
                        'frame_trace':tracker['frame_trace'],
                        'state_reset_between_clips':True})
    return {'schema':SCHEMA+'_RESULT','video_sha256':manifest['video']['sha256'],
            'clips':results,'detection_calls':60,'real_video_pixels':True,'nominal_clock_only':True,
            'ground_truth_opened':False,'posterior_authority':False,'calibration_qualified':False,
            'external_accuracy_validated':False,'identity_authority':False,'production_authorized':False}
