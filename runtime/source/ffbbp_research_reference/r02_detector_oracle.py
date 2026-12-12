"""Separate pixel conversion and postprocessing checks for R02.

No import of ffbbp.r02_detector_core. Direct inference calls the SAME native
network; it verifies adapter equivalence, not an independent detector algorithm.
NumPy resize/normalization and stable top-k decoding are separately implemented.
"""
from __future__ import annotations
import hashlib
import importlib.machinery
import json
import sys
import types
from pathlib import Path
import numpy as np


def numpy_prepare(rgb: np.ndarray) -> np.ndarray:
    """Half-pixel bilinear 512-square resize (no antialias), then normalization."""
    h, w, c = rgb.shape
    if c != 3 or rgb.dtype != np.uint8:
        raise ValueError("expected uint8 RGB")
    # Independent high-precision arithmetic comparator, not a certified bound.
    y = np.maximum((np.arange(512, dtype=np.float64) + .5) * h / 512 - .5, 0)
    x = np.maximum((np.arange(512, dtype=np.float64) + .5) * w / 512 - .5, 0)
    y0 = np.floor(y).astype(np.int64); x0 = np.floor(x).astype(np.int64)
    y1 = np.minimum(y0 + 1, h - 1); x1 = np.minimum(x0 + 1, w - 1)
    dy = (y - y0)[:, None, None]; dx = (x - x0)[None, :, None]
    pixels = rgb.astype(np.float64) / 255
    a = pixels[y0[:, None], x0[None, :]] * (1-dx) + pixels[y0[:, None], x1[None, :]] * dx
    b = pixels[y1[:, None], x0[None, :]] * (1-dx) + pixels[y1[:, None], x1[None, :]] * dx
    resized = a * (1-dy) + b * dy
    result = (resized - np.array([.485,.456,.406])) / np.array([.229,.224,.225])
    return result.transpose(2,0,1)[None]


def numpy_decode(logits: np.ndarray, boxes: np.ndarray, width: int, height: int, threshold: float) -> dict:
    """Independent stable descending score/index selection and box conversion."""
    a = np.asarray(logits, dtype=np.float64).reshape(-1)
    prob = np.empty_like(a)
    pos = a >= 0
    prob[pos] = 1 / (1 + np.exp(-a[pos]))
    e = np.exp(a[~pos]); prob[~pos] = e / (1+e)
    # Compare float32 scores because the native path's ranking/threshold is fp32.
    prob = prob.astype(np.float32)
    order = np.argsort(-prob, kind="stable")[:300]
    order = order[prob[order] > np.float32(threshold)]
    query, labels = order // 91, order % 91
    b = np.asarray(boxes, dtype=np.float64).reshape(300,4)[query]
    xyxy = np.column_stack((b[:,0]-.5*b[:,2],b[:,1]-.5*b[:,3],b[:,0]+.5*b[:,2],b[:,1]+.5*b[:,3]))
    xyxy *= np.array([width,height,width,height])
    xyxy = np.clip(xyxy, 0, [width,height,width,height])
    return {"labels":labels,"scores":prob[order],"boxes":xyxy}


def _native_import(root: Path):
    if "rfdetr" in sys.modules:
        raise RuntimeError("reference requires a new native process")
    p = types.ModuleType("rfdetr"); p.__package__="rfdetr";p.__path__=[str(root/'rfdetr')]
    p.__spec__=importlib.machinery.ModuleSpec("rfdetr",loader=None,is_package=True)
    p.__spec__.submodule_search_locations=p.__path__;sys.modules['rfdetr']=p
    from rfdetr.config import RFDETRSmallConfig
    from rfdetr.models import build_model_from_config
    from rfdetr.models.postprocess import PostProcess
    from rfdetr._prediction.core import PredictionContext,_prepare_batch
    return RFDETRSmallConfig,build_model_from_config,PostProcess,PredictionContext,_prepare_batch


def direct_campaign(runtime: Path, checkpoint: Path, inputs: Path, protocol: dict, out: Path) -> dict:
    import torch
    from PIL import Image
    torch.set_num_threads(1)
    config_type, build, PP, Context, prepare = _native_import(runtime)
    config=config_type(device='cpu',pretrain_weights=str(checkpoint),compile=False,amp=False)
    model=build(config)
    with torch.serialization.safe_globals([types.SimpleNamespace]): ck=torch.load(checkpoint,weights_only=True,map_location='cpu')
    model.load_state_dict(ck['model'],strict=True);model.eval();pp=PP(num_select=300)
    context=Context(config,torch.device('cpu'),(512,512),[.485,.456,.406],[.229,.224,.225],[],{},90,[],pp,model,{})
    rows=[];out.mkdir(parents=True,exist_ok=False)
    for entry in protocol['images']:
        path=inputs/entry['filename'];data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=entry['sha256']:raise ValueError('source identity')
        with Image.open(path) as image:rgb=image.convert('RGB').copy()
        with torch.inference_mode():
            batch=prepare(lambda:context,rgb,protocol['threshold'],None,None,False,False)
            raw=model(batch.batch_tensor);post=pp(raw,batch.target_sizes,score_threshold=protocol['threshold'])[0]
        record={'source_id':entry['source_id'],'detections':[{'logit_slot':int(label),'score':float(score),'xyxy':[float(v) for v in box]} for label,score,box in zip(post['labels'],post['scores'],post['boxes'])],
                'preprocessed_sha256':hashlib.sha256(batch.batch_tensor.numpy().tobytes()).hexdigest(),
                'raw_logits_sha256':hashlib.sha256(raw['pred_logits'].numpy().tobytes()).hexdigest(),
                'raw_boxes_sha256':hashlib.sha256(raw['pred_boxes'].numpy().tobytes()).hexdigest()}
        np.savez_compressed(out/(entry['source_id']+'.npz'),preprocessed=batch.batch_tensor.numpy(),pred_logits=raw['pred_logits'].numpy(),pred_boxes=raw['pred_boxes'].numpy())
        rows.append(record)
    report={'schema':'FFBBP_R02_DIRECT_NATIVE_V1','rows':rows,'uses_same_native_network':True,'independent_scientific_validation':False}
    (out/'DIRECT_NATIVE.json').write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n')
    return report
