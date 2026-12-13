"""R03 development-role and native parity tests. No claimed real-motion science."""
import copy, hashlib, json, os
from pathlib import Path
import pytest
from ffbbp.r03_scene_pipeline import (
    Frame, Scene, Refusal, ROLE, SCHEMA, parse_protocol, boxes_to_native,
    scene_detections, run_scene,
)
from ffbbp.r02_detector_core import DetectorCore
from ffbbp.u08c_bytetrack import ByteTrackConfig

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture
def protocol():
    return json.loads((ROOT/'release/R03_CONTROLLED_SCENES.json').read_text())

@pytest.fixture
def frame(protocol):
    return copy.deepcopy(protocol['scenes'][0]['frames'][0])

@pytest.fixture
def scene(protocol):
    return copy.deepcopy(protocol['scenes'][0])

@pytest.fixture
def detection():
    return {'logit_slot':17,'score':.91,'xyxy':[2.,3.,12.,14.]}

@pytest.mark.parametrize('value',[0,-1,9,True,1.5,'1'])
def test_invalid_frame_number(frame,value):
    frame['frame']=value
    with pytest.raises(Refusal,match='FRAME_NUMBER'):Frame.parse(frame)

@pytest.mark.parametrize('value',['../chelsea.png','Chelsea.png','chelsea.jpg','/tmp/chelsea.png',None,12])
def test_invalid_filename(frame,value):
    frame['filename']=value
    with pytest.raises(Refusal,match='FRAME_FILENAME'):Frame.parse(frame)

@pytest.mark.parametrize('value',['abc','A'*64,'0'*63,0,None])
def test_bad_frame_digest(frame,value):
    frame['source_sha256']=value
    with pytest.raises(Refusal,match='FRAME_DIGEST'):Frame.parse(frame)

@pytest.mark.parametrize('value',[0,-2,1.5,True,5000])
def test_invalid_width(frame,value):
    frame['width']=value
    with pytest.raises(Refusal,match='FRAME_DIMENSIONS'):Frame.parse(frame)

@pytest.mark.parametrize('change', ['extra','missing','tuple'])
def test_frame_schema(frame,change):
    if change=='extra':frame['posterior']=1
    elif change=='missing':del frame['source_sha256']
    else:frame=tuple(frame.items())
    with pytest.raises(Refusal,match='FRAME_FIELDS'):Frame.parse(frame)

@pytest.mark.parametrize('change',['extra','missing','tuple'])
def test_scene_schema(scene,change):
    if change=='extra':scene['truth']='leak'
    elif change=='missing':del scene['fps']
    else:scene['frames']=tuple(scene['frames'])
    with pytest.raises(Refusal,match='SCENE_FIELDS|SCENE_FRAME_ARRAY'):Scene.parse(scene)

@pytest.mark.parametrize('role',['EVALUATOR_TRUTH','MOT17_REAL_VIDEO','REFERENCE_TRACK','PRODUCTION','TRAINING'])
def test_scene_role_refusal(scene,role):
    scene['role']=role
    with pytest.raises(Refusal,match='SCENE_DATA_ROLE'):Scene.parse(scene)

@pytest.mark.parametrize('value',[0,True,'30',float('nan'),61])
def test_scene_nominal_fps_refusal(scene,value):
    scene['fps']=value
    with pytest.raises(Refusal,match='SCENE_NOMINAL_FPS'):Scene.parse(scene)

@pytest.mark.parametrize('change',['name','empty','noncontiguous','different_size','different_image'])
def test_scene_repeated_still_scope(scene,change):
    if change=='name':scene['name']='a/b'
    elif change=='empty':scene['frames']=[]
    elif change=='too_many':scene['frames']=scene['frames']*5
    elif change=='noncontiguous':scene['frames'][1]['frame']=4
    elif change=='different_size':scene['frames'][1]['width']+=1
    elif change=='different_image':scene['frames'][1]['filename']='camera.png'
    elif change=='different_hash':scene['frames'][1]['source_sha256']='0'*64
    with pytest.raises(Refusal):Scene.parse(scene)

@pytest.mark.parametrize('change',['schema','role','posterior','motion','threshold','empty','duplicate'])
def test_protocol_refusal(protocol,change):
    if change=='schema':protocol['schema']='BAD'
    elif change=='role':protocol['role']='REAL_VIDEO'
    elif change=='posterior':protocol['posterior_authority']=True
    elif change=='motion':protocol['real_motion_qualified']=True
    elif change=='threshold':protocol['detector_threshold']=.4
    elif change=='extra':protocol['security_authority']=True
    elif change=='missing':del protocol['real_motion_qualified']
    elif change=='empty':protocol['scenes']=[]
    elif change=='duplicate':protocol['scenes']=[protocol['scenes'][0], protocol['scenes'][0]]
    with pytest.raises(Refusal):parse_protocol(protocol)

@pytest.mark.parametrize('change',['extra','category','score_low','nan','bad_box','degenerate','outside'])
def test_native_detection_refusal(detection,change):
    x=copy.deepcopy(detection)
    if change=='extra':x['posterior']=1
    elif change=='category':x['logit_slot']=91
    elif change=='score_low':x['score']=.5
    elif change=='score_high':x['score']=1.01
    elif change=='nan':x['score']=float('nan')
    elif change=='bad_box':x['xyxy']=[0,1,2]
    elif change=='degenerate':x['xyxy']=[3.,3.,3.,5.]
    elif change=='outside':x['xyxy']=[-1.,0.,2.,3.]
    elif change=='empty_coordinate':x['xyxy']=[None,1,2,3]
    with pytest.raises(Refusal):boxes_to_native([x],100,100,1)

@pytest.mark.parametrize('change',['width_zero','row_zero','rows_not_list','too_many'])
def test_native_control_refusal(detection,change):
    rows=[detection];width=100;height=100;start=1;threshold=.5
    if change=='width_zero':width=0
    elif change=='height_bool':height=True
    elif change=='row_zero':start=0
    elif change=='threshold':threshold=.4
    elif change=='rows_not_list':rows=(detection,)
    else:rows=[detection]*129
    with pytest.raises(Refusal):boxes_to_native(rows,width,height,start,threshold)

def test_native_coordinate_conversion(detection):
    r=boxes_to_native([detection],100,100,14)
    assert r==[{'source_row':14,'tlwh':[2.,3.,10.,11.],'score':.91}]

def test_native_empty_frame():
    assert boxes_to_native([],100,100,2)==[]

def test_native_source_row_order(detection):
    a=boxes_to_native([detection,detection],100,100,3)
    assert [x['source_row'] for x in a]==[3,4]

def test_protocol_parses_exact_seven_frames(protocol):
    a=parse_protocol(protocol)
    assert len(a)==2 and sum(len(s.frames) for s in a)==7 and a[0].frames[0].filename=='chelsea.png'

def test_no_fake_detector_admission(protocol):
    a=parse_protocol(protocol)[0]
    with pytest.raises(Refusal,match='GENUINE_R02_DETECTOR_REQUIRED'):
        scene_detections(a,Path('/tmp'),object())

@pytest.fixture(scope='module')
def native():
    for key in ('R02_NATIVE_ROOT','R02_CHECKPOINT','R02_IMAGE_ROOT','U08C_NATIVE_PROCESS'):
        assert os.environ.get(key),f'required true native profile environment {key}'
    return DetectorCore(os.environ['R02_NATIVE_ROOT'],os.environ['R02_CHECKPOINT'])

@pytest.mark.parametrize('idx',[0,1])
def test_real_trained_image_to_native_tracker(native,idx):
    protocol=json.loads((ROOT/'release/R03_CONTROLLED_SCENES.json').read_text())
    scene=parse_protocol(protocol)[idx]
    result=run_scene(scene,Path(os.environ['R02_IMAGE_ROOT']),native,ByteTrackConfig())
    assert result['scene']['name']==scene.name
    assert len(result['input_receipts'])==len(scene.frames)
    assert all(r['detector_schema']=='FFBBP_R02_CANDIDATES_V1' for r in result['input_receipts'])
    assert len(result['tracker_trace'])==len(scene.frames)
    assert all(r['frame']==i for i,r in enumerate(result['tracker_trace'],1))
    assert len(result['detection_ancestry'])==sum(len(r) for r in result['native_detections'])
    assert all(not result[x] for x in ('real_motion_qualified','posterior_authority','privacy_qualified','production_authorized'))
    assert result['tracking_output_sha256'] and result['identity']=='SEQUENCE_LOCAL_TRACK_IDS_ONLY'
