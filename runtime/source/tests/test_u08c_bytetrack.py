"""Source-specific native comparator, admission, semantics and offline replay checks."""
import copy, hashlib, json, os, sys, threading, types, zipfile
from pathlib import Path
from dataclasses import replace, asdict
import numpy as np
import pytest
from ffbbp.common import Refusal, BudgetExceeded
from ffbbp.u08_mot_native import SequenceInfo, public_detections, mot_result_bytes
from ffbbp.u08c_bytetrack import ByteTrackConfig, validate_frames, admit_bytetrack, run_bytetrack, check_native_tree, LOCK_PATH
from ffbbp_research_reference.u08c_native_oracle import direct_tracker_rows, inclusive_overlap, brute_assignment_objective
from scripts.u08c_stage_dependencies import stage


def det(i=1, x=10., score=.9, w=20., h=40.):
    return {'source_row':i,'tlwh':[x,10.,w,h],'score':score}
def info(n=3):return SequenceInfo('synthetic_primitive_only',n,640,480,30.)
def run(frames,config=None):return run_bytetrack(frames,info(len(frames)),config or ByteTrackConfig(),allow_native_research=True)


@pytest.mark.parametrize('key,value',[
    ('track_thresh',.1),('track_thresh',.91),('track_thresh',True),('track_thresh',float('nan')),
    ('match_thresh',0),('match_thresh',1.01),('minimum_box_area',-1),('maximum_aspect_ratio',0),
    ('track_buffer',0),('track_buffer',True),('max_track_pool',8193),('max_output_rows',1.5),
    ('max_frame_pair_budget',0),('max_detections_per_frame',4097)])
def test_config_refuses_invalid(key,value):
    with pytest.raises(Refusal):ByteTrackConfig(**{key:value})


def test_config_default_and_nondefault():
    assert ByteTrackConfig().track_thresh==.5
    assert ByteTrackConfig(track_thresh=.7,track_buffer=2).track_buffer==2


@pytest.mark.parametrize('bad',[
    {'source_row':True,'tlwh':[1,2,3,4],'score':.9},
    {'source_row':0,'tlwh':[1,2,3,4],'score':.9},
    {'source_row':1,'tlwh':[1,2,3],'score':.9},
    {'source_row':1,'tlwh':[1,2,0,4],'score':.9},
    {'source_row':1,'tlwh':[1,2,3,-4],'score':.9},
    {'source_row':1,'tlwh':[1,2,float('inf'),4],'score':.9},
    {'source_row':1,'tlwh':[1,2,3,4],'score':float('nan')},
    {'source_row':1,'tlwh':[1,2,3,4],'score':1.1},
    {'source_row':1,'tlwh':[1,2,3,4],'score':-.1},
    {'source_row':1,'tlwh':[1,2,3,4],'score':True},
    {'source_row':1,'tlwh':[1,2,3,4],'score':.9,'identity':42},
    {'source_row':1,'tlwh':[1,2,3,4]},
    {'source_row':1,'tlwh':[1e7,2,3,4],'score':.9}])
def test_invalid_public_detection(bad):
    with pytest.raises(Refusal):validate_frames([[bad]],info(1),ByteTrackConfig())


@pytest.mark.parametrize('frames', [[],[[]],None,[[det()],[],[det()]]])
def test_opportunity_and_duplicate_refusal(frames):
    with pytest.raises(Refusal):validate_frames(frames,info(3),ByteTrackConfig())


def test_typed_configuration_required():
    with pytest.raises(Refusal):validate_frames([[]],{},ByteTrackConfig())
    with pytest.raises(Refusal):validate_frames([[]],info(1),{})


def test_per_frame_detection_budget():
    with pytest.raises(BudgetExceeded):validate_frames([[det(),det(2)]],info(1),ByteTrackConfig(max_detections_per_frame=1))


def test_gt_rows_not_public_detections():
    raw=b'1,3,10,10,20,40,1,1,1\n'
    with pytest.raises(Refusal):public_detections(raw,info(1),hashlib.sha256(raw).hexdigest())


def test_score_range_checked_after_legacy_parser():
    raw=b'1,-1,10,10,20,40,5,-1,-1,-1\n'
    frames=public_detections(raw,info(1),hashlib.sha256(raw).hexdigest())
    with pytest.raises(Refusal):validate_frames(frames,info(1),ByteTrackConfig())


def test_admission_requires_explicit_permission():
    for v in (False,1,'yes',None):
        with pytest.raises(Refusal):admit_bytetrack(allow_native_research=v)


def test_admission_requires_worker_environment(monkeypatch):
    monkeypatch.delenv('U08C_NATIVE_PROCESS',raising=False)
    with pytest.raises(Refusal):admit_bytetrack(allow_native_research=True)


def test_admission_refuses_background_thread():
    results=[]
    def call():
        try:admit_bytetrack(allow_native_research=True)
        except Refusal as e:results.append(str(e))
    t=threading.Thread(target=call);t.start();t.join()
    assert results==['U08C_DEDICATED_SEQUENTIAL_PROCESS_REQUIRED']


def test_admission_missing_root(monkeypatch):
    monkeypatch.delenv('U08C_LAP_ROOT',raising=False)
    with pytest.raises(Refusal):admit_bytetrack(allow_native_research=True)


def test_native_receipt_and_actual_extensions():
    r=admit_bytetrack(allow_native_research=True)
    import cython_bbox,lap,thop
    assert r['lap']=='0.5.14' and r['cython_bbox']=='0.1.5'
    assert cython_bbox.__file__.endswith('.so')
    assert r['original_yolox_initializer_executed'] and thop.profile.__module__=='thop.profile'
    assert not r['image_detector_executed'] and not r['production_authorized']


def test_preloaded_vendor_substitution_refused(monkeypatch):
    fake=types.ModuleType('lap.counterfeit');fake.__file__='/tmp/not_admitted.py'
    monkeypatch.setitem(sys.modules,'lap.counterfeit',fake)
    with pytest.raises(Refusal,match='SUBSTITUTION'):admit_bytetrack(allow_native_research=True)


def test_runtime_version_lock(monkeypatch,tmp_path):
    import ffbbp.u08c_bytetrack as mod
    lock=json.loads(LOCK_PATH.read_text());lock['numpy_version']='0.0.counterfeit'
    path=tmp_path/'lock.json';path.write_text(json.dumps(lock));monkeypatch.setattr(mod,'LOCK_PATH',path)
    with pytest.raises(Refusal,match='RUNTIME_LOCK'):admit_bytetrack(allow_native_research=True)


@pytest.mark.parametrize('change',['bytes','extra','missing','symlink','rootlink'])
def test_tree_substitutions(tmp_path,change):
    root=tmp_path/'root';root.mkdir();p=root/'a.py';p.write_bytes(b'original')
    expected={'a.py':hashlib.sha256(b'original').hexdigest()}
    assert check_native_tree(root,expected)
    if change=='bytes':p.write_bytes(b'new')
    if change=='extra':(root/'extra.py').write_text('x')
    if change=='missing':p.unlink()
    if change=='symlink':(root/'link').symlink_to(p)
    if change=='rootlink':
        link=tmp_path/'alias';link.symlink_to(root,target_is_directory=True);root=link
    with pytest.raises(Refusal):check_native_tree(root,expected)


def test_empty_gap_and_reappearance_preserve_identity():
    frames=[[det()],[],[det(2,x=11.)]];saved=copy.deepcopy(frames)
    r=run(frames);assert r['output_rows'][0][1]==r['output_rows'][-1][1]==1
    assert [x['frame'] for x in r['frame_trace']]==[1,2,3]
    assert r['frame_trace'][1]['empty_observation'] and r['frame_trace'][1]['emitted_tracks']==0
    assert frames==saved and r['posterior_authority'] is False


def test_all_empty_sequence_still_advances():
    r=run([[],[],[]]);assert not r['output_rows']
    assert len(r['frame_trace'])==3 and all(x['empty_observation'] for x in r['frame_trace'])


@pytest.mark.parametrize('score,emits',[(.1,False),(.1001,False),(.5,False),(.5001,False),(.5999,False),(.6,True),(.9,True)])
def test_native_new_track_threshold_boundaries(score,emits):
    r=run([[det(score=score)]]);assert bool(r['output_rows'])==emits


def test_low_score_second_association_is_used():
    r=run([[det()],[det(2,score=.2,x=10.5)],[det(3,score=.9,x=11.)]])
    assert len(r['output_rows'])==3 and {x[1] for x in r['output_rows']}=={1}
    assert r['frame_trace'][1]['low_score_rows']==1


def test_exact_primary_threshold_not_reclassified():
    r=run([[det()],[det(2,score=.5)]])
    assert [x[0] for x in r['output_rows']]==[1]
    assert r['frame_trace'][1]['low_score_rows']==r['frame_trace'][1]['high_score_rows']==0


def test_delayed_new_track_requires_confirmation():
    r=run([[],[det()],[det(2,x=10.2)]])
    assert [x[0] for x in r['output_rows']]==[3]


def test_configuration_and_sequence_ids_isolated():
    first=run([[det()]])
    high=run([[det(score=.7)]],ByteTrackConfig(track_thresh=.8))
    third=run([[det()]])
    assert first['output_rows']==third['output_rows'] and not high['output_rows']


def test_native_global_counter_and_dtype_spellings_restored():
    admit_bytetrack(allow_native_research=True)
    from yolox.tracker.basetrack import BaseTrack
    old=BaseTrack._count;BaseTrack._count=117
    aliases={n:np.__dict__.get(n) for n in ('float','int')};present={n:n in np.__dict__ for n in aliases}
    try:
        assert run([[det()]])['output_rows'][0][1]==1
        assert BaseTrack._count==117
        for n in aliases:
            assert (n in np.__dict__)==present[n]
            if present[n]:assert np.__dict__[n] is aliases[n]
    finally:BaseTrack._count=old


@pytest.mark.parametrize('config',[
    ByteTrackConfig(max_output_rows=1),ByteTrackConfig(max_frame_pair_budget=1),ByteTrackConfig(max_track_pool=1)])
def test_native_budget_refuses_without_input_mutation(config):
    admit_bytetrack(allow_native_research=True)
    from yolox.tracker.basetrack import BaseTrack
    saved_count=BaseTrack._count
    frames=[[det(),det(2,x=150.)],[det(3),det(4,x=150.)]];saved=copy.deepcopy(frames)
    with pytest.raises(BudgetExceeded):run(frames,config)
    assert frames==saved and BaseTrack._count==saved_count


@pytest.mark.parametrize('seed',[5,17,91])
def test_direct_native_whole_sequence_exact_parity(seed):
    rng=np.random.default_rng(seed);frames=[];row=0
    for frame in range(12):
        records=[]
        for entity in range(3):
            if rng.random()<.2:continue
            row+=1;records.append(det(row,x=20+100*entity+frame+rng.uniform(-.2,.2),score=float(rng.uniform(.1,1))))
        frames.append(records)
    r=run(frames);direct=direct_tracker_rows(frames,info(12),ByteTrackConfig())
    assert mot_result_bytes(r['output_rows'],info(12))==mot_result_bytes(direct,info(12))


@pytest.mark.parametrize('n,m',[(0,5),(5,0),(1,1),(5,7),(17,19)])
def test_compiled_overlap_matches_independent_inclusive_reference(n,m):
    admit_bytetrack(allow_native_research=True);import cython_bbox
    rng=np.random.default_rng(n*100+m);b=rng.uniform(-10,10,(n,4));q=rng.uniform(-10,10,(m,4))
    b[:,2:]=b[:,:2]+rng.uniform(.1,10,(n,2));q[:,2:]=q[:,:2]+rng.uniform(.1,10,(m,2))
    assert np.allclose(cython_bbox.bbox_overlaps(b,q),inclusive_overlap(b,q),rtol=0,atol=1e-12)


@pytest.mark.parametrize('n,m',[(1,1),(1,3),(3,1),(2,3),(4,4)])
def test_native_lap_partial_assignment_objective(n,m):
    admit_bytetrack(allow_native_research=True);import lap
    a=np.random.default_rng(n*10+m).uniform(0,2,(n,m));limit=.8
    _,x,y=lap.lapjv(a,extend_cost=True,cost_limit=limit)
    chosen=[(i,j) for i,j in enumerate(x) if j>=0]
    assert len({j for i,j in chosen})==len(chosen)
    assert all(y[j]==i for i,j in chosen)
    value=sum(a[i,j] for i,j in chosen)+(n+m-2*len(chosen))*limit/2
    assert abs(value-brute_assignment_objective(a,limit))<1e-12


def test_offline_stage_exact_runtime(tmp_path):
    archive=Path(os.environ['U08C_RUNTIME_ARCHIVE']);dest=tmp_path/'staged'
    r=stage(archive,dest);assert r['files']==182 and not r['binary_rebuilt_by_staging']
    lock=json.loads(LOCK_PATH.read_text())
    for name,mapping in lock['root_manifests'].items():assert check_native_tree(dest/name,mapping)
    with pytest.raises(ValueError):stage(archive,dest)


def test_offline_stage_rejects_wrong_archive(tmp_path):
    p=tmp_path/'bad.zip';p.write_bytes(b'not the archive')
    with pytest.raises(ValueError,match='identity'):stage(p,tmp_path/'out')
    assert not (tmp_path/'out').exists()


@pytest.mark.parametrize('case',['extra','corrupt','unsafe','duplicate','symlink'])
def test_stage_checks_members_beyond_archive_digest(tmp_path,case):
    # A deliberately altered LOCAL test lock admits a forged outer digest only;
    # exact members, content and safe extraction checks must still reject it.
    archive=Path(os.environ['U08C_RUNTIME_ARCHIVE']);lock=json.loads(LOCK_PATH.read_text())
    new=tmp_path/'mutant.zip'
    with zipfile.ZipFile(archive) as src,zipfile.ZipFile(new,'w',zipfile.ZIP_DEFLATED) as dst:
        for j,i in enumerate(src.infolist()):
            raw=src.read(i)
            if j==0 and case=='corrupt':raw+=b'changed'
            if j==0 and case=='symlink':i.external_attr=(0o120777<<16)
            dst.writestr(i,raw)
        if case=='extra':dst.writestr('extra.py',b'x')
        if case=='duplicate':
            # The duplicate is deliberate fixture construction. Assert its exact
            # warning so -W error still reaches the independent staging refusal.
            with pytest.warns(UserWarning,match="^Duplicate name: 'bbox/LICENSE'$"):
                dst.writestr(src.namelist()[0],src.read(src.namelist()[0]))
        if case=='unsafe':
            dst.writestr('../escape',b'x');lock['root_manifests']['..']={'escape':hashlib.sha256(b'x').hexdigest()}
    lock['runtime_archive_sha256']=hashlib.sha256(new.read_bytes()).hexdigest()
    lp=tmp_path/'lock.json';lp.write_text(json.dumps(lock))
    with pytest.raises(ValueError):stage(new,tmp_path/'out',lp)
    assert not (tmp_path/'out').exists() and not (tmp_path/'escape').exists()


def test_authentic_namespace_repeat_is_admitted():
    admit_bytetrack(allow_native_research=True)
    assert sys.modules['yolox.tracker'].__file__ is None
    assert admit_bytetrack(allow_native_research=True)['lap']=='0.5.14'


def test_fileless_fake_namespace_refused(monkeypatch):
    fake=types.ModuleType('yolox.counterfeit');fake.__path__=['/tmp/untrusted']
    monkeypatch.setitem(sys.modules,'yolox.counterfeit',fake)
    with pytest.raises(Refusal,match='SUBSTITUTION'):admit_bytetrack(allow_native_research=True)
