"""Contract and actual native image tests; no monkeypatched detector inference."""
import copy,hashlib,json,os,shutil,sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from ffbbp.r02_detector_core import (ImageRequest,DetectorCore,Refusal,canonical,decode_image,
    load_lock,strict_json,validate_checkpoint,validate_outputs,validate_runtime)
from ffbbp_research_reference.r02_detector_oracle import numpy_prepare,numpy_decode

@pytest.fixture
def lock():return load_lock()

@pytest.fixture
def picture(tmp_path,lock):
 p=tmp_path/'raw.png';Image.new('RGB',(17,11),(24,65,80)).save(p)
 r=ImageRequest('raw',hashlib.sha256(p.read_bytes()).hexdigest(),17,11)
 return p,r

@pytest.mark.parametrize('role',['EVALUATOR_TRUTH','REFERENCE_TRACKS','TRAIN_LABELS','REAL_CALIBRATED'])
def test_roles_refuse(role,picture,lock):
 p,r=picture
 with pytest.raises(Refusal,match='ROLE'):decode_image(p,ImageRequest(r.source_id,r.sha256,17,11,role),lock)

@pytest.mark.parametrize('value',[-1,1.1,float('nan'),float('inf'),True,'0.5'])
def test_threshold_domain(value,picture):
 _,r=picture
 with pytest.raises(Refusal):ImageRequest(r.source_id,r.sha256,17,11,threshold=value).validate()

@pytest.mark.parametrize('width',[0,-1,True,2.5])
def test_dimension_domain(width,picture):
 _,r=picture
 with pytest.raises(Refusal):ImageRequest(r.source_id,r.sha256,width,11).validate()

@pytest.mark.parametrize('field,value',[('truth',1),('calibration',True),('prepared_tensor',[]),('posterior',{})])
def test_unknown_request_authority(field,value,picture):
 _,r=picture;x=vars(r)|{field:value}
 with pytest.raises(Refusal,match='UNKNOWN'):ImageRequest.from_mapping(x)

def test_source_digest_mismatch(picture,lock):
 p,r=picture
 with pytest.raises(Refusal,match='IDENTITY'):decode_image(p,ImageRequest('raw','0'*64,17,11),lock)

def test_bad_digest_shape(picture):
 with pytest.raises(Refusal):ImageRequest('raw','abc',17,11).validate()

def test_shape_mismatch(picture,lock):
 p,r=picture
 with pytest.raises(Refusal,match='SHAPE'):decode_image(p,ImageRequest('raw',r.sha256,18,11),lock)

def test_pixel_cap(picture,lock):
 p,r=picture
 with pytest.raises(Refusal,match='PIXEL_BUDGET'):decode_image(p,ImageRequest('raw',r.sha256,4096,4096),lock)

def test_byte_cap(picture,lock):
 p,r=picture;lock=copy.deepcopy(lock);lock['max_image_bytes']=1
 with pytest.raises(Refusal,match='BYTE_BUDGET'):decode_image(p,r,lock)

def test_image_unchanged(picture,lock):
 p,r=picture;before=p.read_bytes();rgb,s=decode_image(p,r,lock)
 assert p.read_bytes()==before and rgb.size==(17,11) and s['rgb_sha256']==hashlib.sha256(rgb.tobytes()).hexdigest()

def test_symlink_refuses(picture,lock,tmp_path):
 p,r=picture;q=tmp_path/'link.png';q.symlink_to(p)
 with pytest.raises(Refusal,match='REGULAR'):decode_image(q,r,lock)

@pytest.mark.parametrize('mode',['RGBA','P','I'])
def test_unsupported_image_mode(mode,lock,tmp_path):
 p=tmp_path/'bad.png';image=Image.new(mode,(4,3))
 # Pillow 13 no longer implicitly converts mode I when saving a PNG. Keep
 # the same unsupported integer-image refusal, with explicit PNG encoding.
 if mode=='I':image=image.convert('I;16')
 image.save(p);r=ImageRequest('bad',hashlib.sha256(p.read_bytes()).hexdigest(),4,3)
 with pytest.raises(Refusal,match='MODE'):decode_image(p,r,lock)

def test_gray_is_explicit_rgb(lock,tmp_path):
 p=tmp_path/'g.png';Image.new('L',(4,3),59).save(p);r=ImageRequest('g',hashlib.sha256(p.read_bytes()).hexdigest(),4,3)
 im,s=decode_image(p,r,lock);a=np.asarray(im);assert s['encoded_mode']=='L' and a.shape==(3,4,3) and np.all(a==59)

def test_exif_orientation_refuses(lock,tmp_path):
 p=tmp_path/'o.jpg';im=Image.new('RGB',(4,3));ex=Image.Exif();ex[274]=6;im.save(p,exif=ex)
 r=ImageRequest('o',hashlib.sha256(p.read_bytes()).hexdigest(),4,3)
 with pytest.raises(Refusal,match='ORIENTATION'):decode_image(p,r,lock)

def test_animated_png_refuses(lock,tmp_path):
 p=tmp_path/'a.png';Image.new('RGB',(4,3)).save(p,save_all=True,append_images=[Image.new('RGB',(4,3),'white')],duration=100)
 r=ImageRequest('a',hashlib.sha256(p.read_bytes()).hexdigest(),4,3)
 with pytest.raises(Refusal,match='ANIMATED'):decode_image(p,r,lock)

def test_non_image_refuses(lock,tmp_path):
 p=tmp_path/'bad.png';p.write_bytes(b'not an image');r=ImageRequest('x',hashlib.sha256(p.read_bytes()).hexdigest(),4,3)
 with pytest.raises(Refusal,match='DECODE'):decode_image(p,r,lock)

@pytest.mark.parametrize('text',['{"a":1,"a":2}','{"a":NaN}','{"a":Infinity}','{broken'])
def test_strict_json_refuses(text):
 with pytest.raises(Refusal):strict_json(text)

@pytest.mark.parametrize('field',['full_facade_qualified','real_source_admission','benchmark_qualified','posterior_authority'])
def test_false_promotion_lock_refuses(field,lock,tmp_path):
 lock[field]=True;p=tmp_path/'l.json';p.write_text(json.dumps(lock))
 with pytest.raises(Refusal):load_lock(p)

@pytest.mark.parametrize('which',['score','label','order','box','nan','shape'])
def test_malformed_output_refuses(which):
 x={'scores':np.array([.9,.8]),'labels':np.array([1,17]),'boxes':np.array([[0.,0.,5.,6.],[1.,1.,7.,8.]])}
 if which=='score':x['scores'][0]=1.1
 elif which=='label':x['labels'][0]=91
 elif which=='order':x['scores']=x['scores'][::-1]
 elif which=='box':x['boxes'][0,0]=-1
 elif which=='nan':x['boxes'][0,0]=np.nan
 else:x['boxes']=np.zeros((2,3))
 with pytest.raises(Refusal):validate_outputs(x,10,10,.5)

def test_output_empty_preserved():
 assert validate_outputs({'scores':np.array([]),'labels':np.array([],dtype=int),'boxes':np.zeros((0,4))},10,10,.5)==[]

def test_threshold_is_strict():
 x={'scores':np.array([.5],dtype=np.float32),'labels':np.array([1]),'boxes':np.array([[0,0,1,1]])}
 with pytest.raises(Refusal):validate_outputs(x,10,10,.5)

def test_primitive_decoder_ties_clipping_and_threshold():
 logits=np.full((1,300,91),-100.,dtype=np.float32);logits[0,0,1]=2.;logits[0,0,2]=2.
 boxes=np.zeros((1,300,4),dtype=np.float32);boxes[0,0]=[.5,.5,2.,2.]
 r=numpy_decode(logits,boxes,10,20,.5)
 assert r['labels'].tolist()==[1,2] and r['boxes'].tolist()==[[0,0,10,20]]*2

def test_constant_resize_reference():
 x=numpy_prepare(np.full((7,11,3),127,dtype=np.uint8))
 expected=(127/255-np.array([.485,.456,.406]))/np.array([.229,.224,.225])
 assert np.max(np.abs(x-expected[None,:,None,None]))<1e-12

@pytest.fixture(scope='module')
def actual():
 for k in ['R02_NATIVE_ROOT','R02_CHECKPOINT','R02_IMAGE_ROOT']:
  assert os.environ.get(k),f'Genuine native fixture required: {k}; do not skip'
 return DetectorCore(os.environ['R02_NATIVE_ROOT'],os.environ['R02_CHECKPOINT'])

def test_real_runtime_and_strict_checkpoint(actual):
 assert actual.load_receipt['state_entries']==488 and actual.load_receipt['all_loaded_tensors_equal']
 assert not actual.load_receipt['public_package_initializer_executed']
 assert 'deprecate' not in sys.modules and 'supervision' not in sys.modules

@pytest.mark.parametrize('name',['chelsea.png','coffee.png','astronaut.png','camera.png'])
def test_real_image_native_and_numpy(actual,name):
 path=Path(os.environ['R02_IMAGE_ROOT'])/name
 with Image.open(path) as im:w,h=im.size;rgb=np.array(im.convert('RGB'))
 req=ImageRequest(name,hashlib.sha256(path.read_bytes()).hexdigest(),w,h)
 result,t=actual.predict(path,req,tensors=True);ref=numpy_decode(t['pred_logits'],t['pred_boxes'],w,h,.5)
 assert [r['logit_slot'] for r in result['detections']]==ref['labels'].tolist()
 assert np.max(np.abs(numpy_prepare(rgb)-t['preprocessed']))<5e-5
 assert all(v is False for v in result['claims'].values())
 if result['detections']:
  assert np.max(np.abs(np.array([r['score'] for r in result['detections']])-ref['scores']))<=5e-7
  assert np.max(np.abs(np.array([r['xyxy'] for r in result['detections']])-ref['boxes']))<=.001

def test_runtime_substitution_refuses(lock,tmp_path):
 source=Path(os.environ['R02_NATIVE_ROOT']);root=tmp_path/'r';shutil.copytree(source,root)
 (root/'rfdetr/models/postprocess.py').write_text('# not the pinned module\n')
 with pytest.raises(Refusal,match='MEMBERSHIP'):validate_runtime(root,lock)

def test_extra_runtime_source_refuses(lock,tmp_path):
 root=tmp_path/'r';shutil.copytree(Path(os.environ['R02_NATIVE_ROOT']),root);(root/'unexpected.py').write_text('')
 with pytest.raises(Refusal,match='MEMBERSHIP'):validate_runtime(root,lock)

def test_checkpoint_substitution_refuses(lock,tmp_path):
 p=tmp_path/'c.pth';p.write_bytes(b'not the pretrained checkpoint')
 with pytest.raises(Refusal,match='IDENTITY'):validate_checkpoint(p,lock)

def test_actual_image_repeat_is_exact(actual):
 p=Path(os.environ['R02_IMAGE_ROOT'])/'chelsea.png'
 with Image.open(p) as im:w,h=im.size
 req=ImageRequest('repeat',hashlib.sha256(p.read_bytes()).hexdigest(),w,h)
 a=actual.predict(p,req);b=actual.predict(p,req);assert canonical(a)==canonical(b)

def test_changed_in_memory_model_refuses(actual):
 import torch
 p=Path(os.environ['R02_IMAGE_ROOT'])/'chelsea.png'
 with Image.open(p) as im:w,h=im.size
 req=ImageRequest('tampered',hashlib.sha256(p.read_bytes()).hexdigest(),w,h)
 tensor=next(actual.model.parameters());saved=tensor.detach().clone()
 try:
  with torch.no_grad():tensor.reshape(-1)[0].add_(1.)
  with pytest.raises(Refusal,match='MODEL_STATE_CHANGED'):actual.predict(p,req)
 finally:
  with torch.no_grad():tensor.copy_(saved)
 assert actual.state_identity()==actual._state_identity


def test_source_profile_cannot_be_changed(picture,lock):
 p,r=picture
 with pytest.raises(Refusal,match='PROFILE'):decode_image(p,ImageRequest('raw',r.sha256,17,11,profile='R8_POSTERIOR'),lock)
