from __future__ import annotations
import copy, io, json, os, stat, zipfile
from pathlib import Path
import numpy as np
import pytest
from ffbbp.common import Refusal,BudgetExceeded,digest
from ffbbp.u08_mot_data import Sequence,parse_table,sha256,CheckedArchive,prepare_mot17,verify_bundle
from ffbbp.u08_native_eval import verify_native,load_native,run_native_job
from ffbbp_research_reference.u08_metric_oracle import tiny_oracle,iou

S=Sequence('MOT17-02-SDP',4,200,100,30)
D=b'1,-1,1,2,3,4,-2\n3,-1,-4,3,5,6,7\n'
G=b'1,1,1,2,3,4,1,1,1\n'
T=b'1,0,1,2,3,4,1,-1,-1,-1\n'


def table(raw,role='PUBLIC_DETECTIONS',**kwargs):return parse_table(raw,S,role,expected_sha256=sha256(raw),**kwargs)


@pytest.mark.parametrize('args',[('x',1,10,10,30),('../MOT17-02-SDP',1,10,10,30),
    ('MOT17-02-SDP',0,10,10,30),('MOT17-02-SDP',10001,10,10,30),
    ('MOT17-02-SDP',True,10,10,30),('MOT17-02-SDP',1,0,10,30),
    ('MOT17-02-SDP',1,10,0,30),('MOT17-02-SDP',1,10,10,0)])
def test_sequence_bounds(args):
    with pytest.raises(Refusal):Sequence(*args)


def ini(name=S.name,frames=4):
    return f'[Sequence]\nname={name}\nimDir=img1\nframeRate=30\nseqLength={frames}\nimWidth=200\nimHeight=100\nimExt=.jpg\n'.encode()


def test_metadata_round_trip():assert Sequence.from_ini(ini(),S.name)==S


@pytest.mark.parametrize('raw',[b'x',ini().replace(b'frameRate=30',b'frameRate=nan'),
    ini().replace(b'imDir=img1',b'imDir=../'),ini().replace(b'name=MOT17-02-SDP',b'name=MOT17-04-SDP')])
def test_bad_metadata(raw):
    with pytest.raises(Refusal):Sequence.from_ini(raw,S.name)


def test_worker_frame_gap_and_coordinate_translation():
    v=table(D).worker_view();assert len(v['frames'])==4
    assert v['frames'][1]['detections']==[] and v['frames'][3]['detections']==[]
    assert v['frames'][0]['detections'][0]['xyxy']==[0.,1.,3.,5.]
    assert v['frames'][2]['detections'][0]['xyxy']==[-5.,2.,0.,8.]
    assert v['frames'][2]['nominal_time_seconds']==2/30
    assert v['scope']['detector_score_is_probability'] is False
    assert v['scope']['clock_calibrated'] is False
    assert v['frames'][0]['detections'][0]['detector_score']==-2


def test_identity_major_records_are_grouped_not_retimed():
    v=table(b'3,-1,1,2,3,4,1\n1,-1,5,6,7,8,1\n').worker_view()
    assert v['frames'][0]['detections'][0]['xyxy']==[4.,5.,11.,13.]
    assert v['frames'][1]['detections']==[]


@pytest.mark.parametrize('role,raw',[('REFERENCE_TRACKS',T),('EVALUATOR_TRUTH',G)])
def test_evaluator_roles_cannot_be_worker_input(role,raw):
    with pytest.raises(Refusal):table(raw,role).worker_view()


def test_reference_zero_id_not_rewritten():assert table(T,'REFERENCE_TRACKS').rows[0][1]==0


def test_legacy_ten_column_detections():assert len(table(b'1,-1,1,2,3,4,7,-1,-1,-1\n').rows[0])==10


@pytest.mark.parametrize('raw',[b'0,-1,1,2,3,4,1\n',b'5,-1,1,2,3,4,1\n',b'1.5,-1,1,2,3,4,1\n',
    b'1,1,1,2,3,4,1\n',b'1,-1,nan,2,3,4,1\n',b'1,-1,inf,2,3,4,1\n',
    b'1,-1,1,2,0,4,1\n',b'1,-1,1,2,3,-1,1\n',b'1,-1,1,2,3,4,1,4\n',
    b'1,-1,1,2,3,4,1,3,4,5\n',b'x,-1,1,2,3,4,1\n',b'1,-1,1e9,2,3,4,1\n'])
def test_malformed_detection_refuses(raw):
    with pytest.raises(Refusal):table(raw)


@pytest.mark.parametrize('raw',[G+G,G.replace(b',1,1,1\n',b',3,1,1\n'),
    G.replace(b',1,1,1\n',b',1,14,1\n'),G.replace(b',1,1,1\n',b',1,1,2\n')])
def test_truth_constraints(raw):
    with pytest.raises(Refusal):table(raw,'EVALUATOR_TRUTH')


def test_reference_duplicate_refuses():
    with pytest.raises(Refusal):table(T+T,'REFERENCE_TRACKS')


def test_role_mismatch_and_hash_mutation():
    with pytest.raises(Refusal):parse_table(D,S,'EVALUATOR_TRUTH',expected_sha256=sha256(D))
    with pytest.raises(Refusal):parse_table(D+b'\n',S,'PUBLIC_DETECTIONS',expected_sha256=sha256(D))
    with pytest.raises(Refusal):parse_table(D,S,'unknown',expected_sha256=sha256(D))


@pytest.mark.parametrize('kwargs',[{'max_rows':1},{'max_bytes':3}])
def test_input_budgets(kwargs):
    with pytest.raises(BudgetExceeded):table(D,**kwargs)


def test_empty_detection_file_preserves_all_frames():assert all(not f['detections'] for f in table(b'').worker_view()['frames'])


def zmake(path,entries):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in entries:z.writestr(n,b)
    return CheckedArchive(path,sha256(path.read_bytes()))


@pytest.mark.parametrize('name',['../bad','/bad','a\\b','C:bad'])
def test_unsafe_zip_names(tmp_path,name):
    with pytest.raises(Refusal):zmake(tmp_path/'x.zip',[(name,b'x')])


def test_duplicate_zip_entries(tmp_path):
    with pytest.warns(UserWarning):
        with pytest.raises(Refusal):zmake(tmp_path/'x.zip',[('a',b'1'),('a',b'2')])


def test_zip_symlink(tmp_path):
    p=tmp_path/'x.zip';info=zipfile.ZipInfo('link');info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16
    with zipfile.ZipFile(p,'w') as z:z.writestr(info,'/tmp/x')
    with pytest.raises(Refusal):CheckedArchive(p,sha256(p.read_bytes()))


def test_zip_pin_and_expansion_limit(tmp_path):
    a=zmake(tmp_path/'x.zip',[('a',b'x'*100)])
    with pytest.raises(Refusal):CheckedArchive(a.path,'0'*64)
    with pytest.raises(BudgetExceeded):CheckedArchive(a.path,a.pin,max_member_bytes=5)
    with pytest.raises(BudgetExceeded):CheckedArchive(a.path,a.pin,max_total_bytes=5)
    with pytest.raises(BudgetExceeded):CheckedArchive(a.path,a.pin,max_bytes=5)
    with pytest.raises(Refusal):a.read('absent')


def bundle(tmp,gt=G,tracks=T,det=D,frames=4):
    labels=zmake(tmp/'labels.zip',[(f'train/{S.name}/seqinfo.ini',ini(frames=frames)),
        (f'train/{S.name}/gt/gt.txt',gt),(f'train/{S.name}/det/det.txt',det)])
    pred=zmake(tmp/'tracks.zip',[(S.name+'.txt',tracks)])
    root=tmp/'bundle';m=prepare_mot17(labels,pred,[S.name],root,data_kind='SYNTHETIC_CONTRACT_FIXTURE')
    return root,m


def test_bundle_role_separation_and_metadata(tmp_path):
    root,m=bundle(tmp_path);assert verify_bundle(root,m['content_digest'])==m
    v=json.loads((root/f'worker_input/{S.name}/frames.json').read_text())
    assert 'truth' not in v['frames'][0] and all('id' not in d for f in v['frames'] for d in f['detections'])
    worker_files={str(p.relative_to(root/'worker_input')) for p in (root/'worker_input').rglob('*') if p.is_file()}
    assert worker_files=={f'{S.name}/seqinfo.ini',f'{S.name}/det.txt',f'{S.name}/frames.json'}
    assert m['rights']['commercial_use_authorized'] is False
    assert m['data_kind']=='SYNTHETIC_CONTRACT_FIXTURE'


@pytest.mark.parametrize('target',['worker_input/MOT17-02-SDP/det.txt','worker_input/MOT17-02-SDP/frames.json',
    'evaluator_only/gt/MOT17-02-SDP/gt/gt.txt','evaluator_only/trackers/ARCHIVED_REFERENCE/data/MOT17-02-SDP.txt'])
def test_bound_input_mutation(tmp_path,target):
    root,m=bundle(tmp_path);p=root/target;p.write_bytes(p.read_bytes()+b'\n')
    with pytest.raises(Refusal):verify_bundle(root,m['content_digest'])


def test_unlisted_truth_copy_in_worker_is_refused(tmp_path):
    root,m=bundle(tmp_path);(root/'worker_input/gt.txt').write_bytes(G)
    with pytest.raises(Refusal):verify_bundle(root,m['content_digest'])


def test_manifest_rehash_does_not_authorize_promotion(tmp_path):
    root,m=bundle(tmp_path);m.pop('content_digest');m['rights']['commercial_use_authorized']=True
    m['content_digest']=digest(m);(root/'bundle.json').write_text(json.dumps(m))
    with pytest.raises(Refusal):verify_bundle(root,m['content_digest'])


def test_no_overwrite_and_no_test_truth_invention(tmp_path):
    root,m=bundle(tmp_path)
    l=CheckedArchive(tmp_path/'labels.zip',sha256((tmp_path/'labels.zip').read_bytes()))
    t=CheckedArchive(tmp_path/'tracks.zip',sha256((tmp_path/'tracks.zip').read_bytes()))
    with pytest.raises(Refusal):prepare_mot17(l,t,[S.name],root)
    with pytest.raises(Refusal):prepare_mot17(l,t,['MOT17-01-SDP'],tmp_path/'test')
    assert not (tmp_path/'test').exists()


def test_symlink_replacement_is_refused(tmp_path):
    root,m=bundle(tmp_path);p=root/f'worker_input/{S.name}/det.txt';data=p.read_bytes();p.unlink()
    (tmp_path/'external').write_bytes(data);p.symlink_to(tmp_path/'external')
    with pytest.raises(Refusal):verify_bundle(root,m['content_digest'])


@pytest.fixture(scope='module')
def native_assets(tmp_path_factory):
    archive=Path(os.environ.get('FFBBP_U08_TRACKEVAL_ARCHIVE','/mnt/data/TrackEval-master.zip'))
    lock_path=Path(__file__).resolve().parents[1]/'release/U08_TRACKEVAL_SOURCE_LOCK.json'
    lock=json.loads(lock_path.read_text());a=CheckedArchive(archive,lock['archive_sha256'])
    root=tmp_path_factory.mktemp('native_trackeval')
    for rel in lock['members']:
        b=a.read('TrackEval-master/'+rel);q=root/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
    verify_native(root,lock)
    return root,lock_path,lock


def test_native_source_and_parent_process_boundary(native_assets):
    root,_,lock=native_assets;verify_native(root,lock)
    with pytest.raises(Refusal):load_native(root,lock)
    assert 'float' not in np.__dict__ and 'int' not in np.__dict__


def test_wrong_native_bytes_refused(tmp_path,native_assets):
    root,_,lock=native_assets;bad=copy.deepcopy(lock);bad['members']['Readme.md']='0'*64
    with pytest.raises(Refusal):verify_native(root,bad)


def test_native_missing_member_refused(native_assets):
    root,_,lock=native_assets;bad=copy.deepcopy(lock);bad['members'].pop('Readme.md')
    with pytest.raises(Refusal):verify_native(root,bad)


def rows_text(rows,truth=False):
    return ('\n'.join(','.join(map(str,[*r[:6],1,1,1] if truth else [*r[:6],1,-1,-1,-1])) for r in rows)+'\n').encode() if rows else b''


def scenarios():
    g=[(i,1,10,10,5,5) for i in range(1,5)]
    return {
      'perfect':(g,list(g)),
      'empty':([],[]),
      'miss_all':(g,[]),
      'false_all':([],g),
      'missing_frame':(g,[r for r in g if r[0]!=2]),
      'fragmented_id':(g,[(i,1 if i<3 else 2,10,10,5,5) for i in range(1,5)]),
      'switched_ids':(g+[(i,2,30,30,5,5) for i in range(1,5)],
        [(i,1 if i<3 else 2,10,10,5,5) for i in range(1,5)]+[(i,2 if i<3 else 1,30,30,5,5) for i in range(1,5)]),
      'negative_coordinates':([(i,1,-4,-3,5,5) for i in range(1,5)],[(i,9,-4,-3,5,5) for i in range(1,5)])}


@pytest.mark.parametrize('case',list(scenarios()))
def test_actual_native_against_independent_oracle(tmp_path,native_assets,case):
    native,lock_path,_=native_assets;g,t=scenarios()[case]
    root,m=bundle(tmp_path,rows_text(g,True),rows_text(t))
    source=Path(__file__).resolve().parents[1]
    r=run_native_job(source,root,m['content_digest'],native,lock_path,tmp_path/'run',timeout_seconds=45)
    metrics=r['metrics'][S.name]['pedestrian'];expected=tiny_oracle(g,t,4)
    for key in ('IDF1','IDTP','IDFN','IDFP'):assert metrics['Identity'][key]==pytest.approx(expected[key],abs=1e-12)
    for key in ('HOTA','DetA','AssA'):assert metrics['HOTA'][key]==pytest.approx(expected[key],abs=1e-12)
    assert r['scope']['actual_native_code_executed'] is True and not r['scope']['new_ffbbp_tracking_performance_claim']
    assert r['scope']['data_kind']=='SYNTHETIC_CONTRACT_FIXTURE'
    assert 'float' not in np.__dict__ and 'int' not in np.__dict__


def test_native_mot_distractor_preprocessing(tmp_path,native_assets):
    native,lock_path,_=native_assets
    gt=b'1,1,10,10,5,5,1,1,1\n1,2,30,30,5,5,1,8,1\n'
    pred=b'1,5,10,10,5,5,1,-1,-1,-1\n1,6,30,30,5,5,1,-1,-1,-1\n'
    root,m=bundle(tmp_path,gt,pred)
    r=run_native_job(Path(__file__).resolve().parents[1],root,m['content_digest'],native,lock_path,tmp_path/'run')
    a=r['preprocessing'][0];assert a['raw_truth_rows']==2 and a['evaluated_truth_rows']==1
    assert a['raw_prediction_rows']==2 and a['evaluated_prediction_rows']==1
    assert r['metrics'][S.name]['pedestrian']['Identity']['IDF1']==1.


def test_native_timeout_validation(tmp_path,native_assets):
    root,m=bundle(tmp_path);native,lp,_=native_assets
    with pytest.raises(Refusal):run_native_job(Path(__file__).resolve().parents[1],root,m['content_digest'],native,lp,tmp_path/'run',timeout_seconds=0)


def test_tiny_oracle_refuses_ambiguous_geometry():
    with pytest.raises(Refusal):tiny_oracle([(1,1,0,0,5,5)],[(1,1,0,0,5,5),(1,2,0,0,5,5)],1)


def test_oracle_bounds_and_translation():
    with pytest.raises(Refusal):tiny_oracle([],[],21)
    assert iou([0,0,2,2],[1,0,2,2])==pytest.approx(1/3)
    assert iou([-5,-5,2,2],[-4,-5,2,2])==pytest.approx(1/3)


def test_combined_metrics_not_arithmetic_sequence_average(tmp_path,native_assets):
    native,lp,_=native_assets;other='MOT17-04-SDP'
    g3=b'1,1,1,2,3,4,1,1,1\n2,1,1,2,3,4,1,1,1\n3,1,1,2,3,4,1,1,1\n'
    labels=zmake(tmp_path/'l.zip',[(f'train/{name}/seqinfo.ini',ini(name)) for name in [S.name,other]]+
        [(f'train/{S.name}/gt/gt.txt',G),(f'train/{other}/gt/gt.txt',g3)]+
        [(f'train/{name}/det/det.txt',b'') for name in [S.name,other]])
    pred=zmake(tmp_path/'p.zip',[(S.name+'.txt',T),(other+'.txt',b'')])
    root=tmp_path/'data';m=prepare_mot17(labels,pred,[S.name,other],root,data_kind='SYNTHETIC_CONTRACT_FIXTURE')
    r=run_native_job(Path(__file__).resolve().parents[1],root,m['content_digest'],native,lp,tmp_path/'run')
    assert r['metrics']['COMBINED_SEQ']['pedestrian']['Identity']['IDF1']==pytest.approx(.4)
    assert r['metrics'][S.name]['pedestrian']['Identity']['IDF1']==1.
    assert r['metrics'][other]['pedestrian']['Identity']['IDF1']==0.


def test_work_budget_refusal_has_no_accepted_metrics(tmp_path,native_assets):
    native,lp,_=native_assets;g,t=scenarios()['perfect']
    root,m=bundle(tmp_path,rows_text(g,True),rows_text(t))
    with pytest.raises(Refusal):run_native_job(Path(__file__).resolve().parents[1],root,m['content_digest'],native,lp,tmp_path/'run',max_similarity_pairs=1)
    assert not (tmp_path/'run/result.json').exists()
    assert json.loads((tmp_path/'run/terminal.json').read_text())['exit_code']!=0


def test_invalid_sha_is_refused():
    with pytest.raises(Refusal):parse_table(D,S,'PUBLIC_DETECTIONS',expected_sha256='not-a-hash')


def test_native_metrics_nonfinite_refuse():
    from ffbbp.u08_native_eval import _assert_finite
    with pytest.raises(Refusal):_assert_finite({'metrics':[float('nan')]})
