"""R04 declared public-demo-video fixed-window and source-provenance checks.

These are contract tests, not MOT17 accuracy, real camera-clock calibration,
identity inference or hostile-worker qualification.
"""
import copy, json, hashlib
from pathlib import Path
import pytest
from ffbbp.r04_video_pipeline import (SCHEMA,ROLE,Refusal,validate_manifest,
                                      MAX_FRAMES,CLIP_COUNT,FRAMES_PER_CLIP)

_MANIFEST=Path(__file__).resolve().parents[1]/'release/R04_DEVELOPMENT_VIDEO_PROTOCOL.json'

def fresh(): return json.loads(_MANIFEST.read_text())

def test_frozen_manifest_valid():
    m=fresh();assert validate_manifest(m,Path('/does/not/need/frames'),verify_bytes=False)==m

def test_real_video_scope_is_declared():
    m=fresh();assert m['role']==ROLE;assert m['posterior_authority'] is False
    assert m['production_authorized'] is False and m['calibrated'] is False
    assert len(m['clips'])==CLIP_COUNT and sum(map(lambda x:len(x['frames']),m['clips']))==MAX_FRAMES

def test_two_clip_timelines_are_bounded():
    m=fresh(); assert [(x['start_frame'],x['frames'][-1]['source_frame']) for x in m['clips']]==[(1,30),(151,180)]
    assert all(len(x['frames'])==FRAMES_PER_CLIP for x in m['clips'])
    assert len({f['rgb_sha256'] for c in m['clips'] for f in c['frames']}) == 60

def test_time_semantics_are_nominal_not_calibrated():
    m=fresh();assert m['video']['fps_numerator']==30 and m['video']['fps_denominator']==1
    for c in m['clips']:
        for f in c['frames']:
            assert f['pts_ms_nominal'] == ((f['source_frame']-1)*1000)//30

@pytest.mark.parametrize('key,value',[
    ('schema','wrong'),('role','MOT17'),('posterior_authority',True),
    ('calibrated',True),('production_authorized',True)])
def test_top_level_authority_refused(key,value):
    m=fresh();m[key]=value
    with pytest.raises(Refusal):validate_manifest(m,Path('/tmp'),verify_bytes=False)

@pytest.mark.parametrize('extra_key', ['ground_truth','camera_world_coordinates','sensor_serial','person_identity','private_source','calibrated_likelihood'])
def test_extra_manifest_keys_refused(extra_key):
    m=fresh();m[extra_key]=1
    with pytest.raises(Refusal):validate_manifest(m,Path('/tmp'),verify_bytes=False)

@pytest.mark.parametrize('key,value',[
    ('filename','other.mp4'),('sha256','0'*64),('source_archive_sha256','bad'),
    ('fps_numerator',60),('fps_denominator',2),('frames',330),('width',640),('height',719)])
def test_video_metadata_refused(key,value):
    m=fresh();m['video'][key]=value
    with pytest.raises(Refusal):validate_manifest(m,Path('/tmp'),verify_bytes=False)

@pytest.mark.parametrize('field,value',[
    ('name','Not_Palace'),('start_frame',3),('role','REAL_OPERATIONAL_VIDEO'),
    ('frames',[]),('frames',None)])
def test_clip_shape_refused(field,value):
    m=fresh();m['clips'][0][field]=value
    with pytest.raises(Refusal):validate_manifest(m,Path('/tmp'),verify_bytes=False)

@pytest.mark.parametrize('field,value',[
    ('ordinal',0),('ordinal',2),('source_frame',0),('source_frame',151),
    ('pts_ms_nominal',2),('filename','../escape.png'),('filename','other.png'),
    ('sha256','bad'),('rgb_sha256','bad'),('width',640),('height',0)])
def test_frame_provenance_refused(field,value):
    m=fresh();m['clips'][0]['frames'][0][field]=value
    with pytest.raises(Refusal):validate_manifest(m,Path('/tmp'),verify_bytes=False)

@pytest.mark.parametrize('mode', ['missing_clip','duplicate_clip','duplicate_source_frame',
                                 'duplicate_rgb','extra_frame','missing_frame','duplicate_source_key'])
def test_consistency_refusal(mode):
    m=fresh();cs=m['clips']
    if mode=='missing_clip':cs.pop()
    elif mode=='duplicate_clip':cs.append(copy.deepcopy(cs[0]))
    elif mode=='duplicate_source_frame':cs[1]['frames'][0]['source_frame']=1
    elif mode=='duplicate_rgb':cs[1]['frames'][0]['rgb_sha256']=cs[0]['frames'][0]['rgb_sha256']
    elif mode=='extra_frame':cs[0]['frames'].append(copy.deepcopy(cs[0]['frames'][-1]))
    elif mode=='missing_frame':cs[0]['frames'].pop()
    elif mode=='duplicate_source_key':cs[0]['frames'][0]['nonsense']=False
    with pytest.raises(Refusal):validate_manifest(m,Path('/tmp'),verify_bytes=False)

def test_source_frame_bytes_required(tmp_path):
    m=fresh()
    with pytest.raises(Refusal,match='FRAME_BYTES'):validate_manifest(m,tmp_path,verify_bytes=True)

def test_cannot_change_manifest_to_unbounded_profile():
    m=fresh();m['clips'][0]['frames']*=3
    with pytest.raises(Refusal):validate_manifest(m,Path('/tmp'),verify_bytes=False)

@pytest.mark.parametrize('where,key,value',[
    ('video','fps_numerator',True),
    ('video','fps_denominator',1.0),
    ('video','frames',329.0),
    ('video','height',True),
    ('clip','start_frame',1.0),
    ('frame','source_frame',1.0),
])
def test_numeric_type_substitution_refused(where,key,value):
    m=fresh()
    container={'video':m['video'],'clip':m['clips'][0],
               'frame':m['clips'][0]['frames'][0]}[where]
    container[key]=value
    with pytest.raises(Refusal):validate_manifest(m,Path('/tmp'),verify_bytes=False)
