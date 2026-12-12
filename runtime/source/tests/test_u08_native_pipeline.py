"""Native source locks, explicit input roles, pixel semantics and evaluator parity."""
from pathlib import Path
from dataclasses import replace
import copy,json,os
import numpy as np
import pytest
from ffbbp.common import Refusal,BudgetExceeded
from ffbbp.u08_mot_native import (SequenceInfo,ComparatorConfig,public_detections,sha256,run_stonesoup,
    native_root,mot_result_bytes,evaluate_trackeval,numpy_legacy_dtypes)

LOCKS=json.loads((Path(__file__).parents[1]/'release/U08_NATIVE_SOURCE_LOCKS.json').read_text())
def native(name):
    variable='U08_'+name.upper()+'_ROOT'
    path=os.environ.get(variable)
    if not path:raise RuntimeError(variable+' is required for actual native execution; no simulated pass')
    return path,LOCKS[name]['manifest']

def info(n=5):return SequenceInfo('SYNTHETIC',n,640,480,10.)
def parse(text,i=None):
    b=text.encode();return public_detections(b,i or info(),sha256(b))

def test_frames_row_order_coordinates_and_empty_opportunities():
    f=parse('3,-1,-2,4,10,20,.7\n1,-1,10,20,30,40,.9\n3,-1,9,2,3,4,.8\n')
    assert [len(x) for x in f]==[1,0,2,0,0]
    assert f[2][0]['tlwh']==[-2.,4.,10.,20.]  # no clipping or extra origin translation
    assert f[2][1]['source_row']==3

@pytest.mark.parametrize('text',[
 '0,-1,1,2,3,4,.5','6,-1,1,2,3,4,.5','1.5,-1,1,2,3,4,.5','1,1,1,2,3,4,.5',
 '1,-1,1,2,0,4,.5','1,-1,1,2,3,-4,.5','1,-1,1,2,3,4,nan','1,-1,1,2,3,4,inf',
 '1,2,1,2,3,4,1,1,1','1,-1,1,2,3,4','1,-1,1,2,3,4,.5,0','bad'])
def test_invalid_observations_and_truth_refused(text):
    with pytest.raises(Refusal):parse(text)

@pytest.mark.parametrize('kw',[{'frames':0},{'width':False},{'fps':0},{'fps':float('nan')},{'name':'../truth'},{'frames':10001}])
def test_bad_sequence_information_refused(kw):
    with pytest.raises(Refusal):replace(info(),**kw)

def test_input_hash_budget_and_score_semantics():
    b=b'1,-1,1,2,3,4,-2\n2,-1,1,2,3,4,.8\n'
    with pytest.raises(Refusal):public_detections(b,info(),'0'*64)
    with pytest.raises(BudgetExceeded):public_detections(b,info(),sha256(b),max_rows=1)
    assert public_detections(b,info(),sha256(b))[0][0]['score']==-2.  # DPM score not forced into probabilities

def test_native_source_substitution_refused():
    root,m=native('stonesoup');bad=dict(m);bad[next(iter(bad))]='0'*64
    with pytest.raises(Refusal):native_root(root,'stonesoup',bad)

def test_actual_stonesoup_single_track_matches_independent_matrix_update():
    i=info(3);f=parse('1,-1,10,10,20,20,.9\n2,-1,11,10,20,20,.9\n3,-1,12,10,20,20,.9',i)
    cfg=ComparatorConfig();r=run_stonesoup(f,i,cfg,*native('stonesoup'));rows=r['output_rows']
    assert len(rows)==3 and {x[1] for x in rows}=={1}
    dt=1/i.fps;F=np.array([[1,dt,0,0],[0,1,0,0],[0,0,1,dt],[0,0,0,1.]])
    block=np.array([[dt**3/3,dt**2/2],[dt**2/2,dt]])*cfg.diffusion
    Q=np.zeros((4,4));Q[:2,:2]=block;Q[2:,2:]=block
    H=np.array([[1,0,0,0],[0,0,1,0]]);R=np.eye(2)*cfg.position_variance
    x=np.array([20.,0,20.,0]);P=np.diag([25.,100.,25.,100.])
    for k,z in enumerate(([21.,20.],[22.,20.]),1):
        x=F@x;P=F@P@F.T+Q;K=P@H.T@np.linalg.inv(H@P@H.T+R);x=x+K@(np.asarray(z)-H@x);P=P-K@H@P
        assert rows[k][2:4]==pytest.approx([x[0]-10,x[2]-10],abs=1e-10)
    assert not r['scope']['measurement_noise_calibrated']

def test_native_empty_frames_birth_retirement_and_deterministic_replay():
    i=info(5);f=parse('1,-1,10,10,20,20,.9\n2,-1,11,10,20,20,.9\n5,-1,50,20,20,20,.9',i)
    c=ComparatorConfig(maximum_missed_frames=1)
    r=run_stonesoup(f,i,c,*native('stonesoup'));s=run_stonesoup(f,i,c,*native('stonesoup'))
    assert r==s;assert [x[0] for x in r['output_rows']]==[1,2,5]
    assert r['output_rows'][-1][1]==2
    assert r['frame_trace'][3]['retired']==1
    assert r['frame_trace'][2]['empty_observation']

def test_native_budget_failure_not_partial_success():
    f=parse('1,-1,10,10,20,20,.9\n1,-1,100,100,20,20,.9')
    with pytest.raises(BudgetExceeded):run_stonesoup(f,info(),ComparatorConfig(maximum_active_tracks=1),*native('stonesoup'))

def tiny_eval(tmp_path,kind):
    i=info(4);g=tmp_path/'truth'/i.name/'gt';g.mkdir(parents=True)
    gt='1,1,10,10,20,20,1,1,1\n2,1,11,10,20,20,1,1,1\n4,1,13,10,20,20,1,1,1\n'
    (g/'gt.txt').write_text(gt)
    rows=[[f,1,9+f,10,20,20,1.,-1,-1,-1] for f in (1,2,4)]
    if kind=='switch':rows[-1][1]=2
    if kind=='empty':rows=[]
    dest=tmp_path/'trackers'/'stonesoup'/'data';dest.mkdir(parents=True)
    (dest/(i.name+'.txt')).write_bytes(mot_result_bytes(rows,i))
    return evaluate_trackeval(*native('trackeval'),tmp_path/'truth',tmp_path/'trackers',[i])

@pytest.mark.parametrize('kind',['perfect','switch','empty'])
def test_native_trackeval_known_answers_and_truth_role(tmp_path,kind):
    r=tiny_eval(tmp_path,kind);m=r['sequences']['SYNTHETIC'];c=r['counts']['SYNTHETIC']
    assert c['num_timesteps']==4 and c['num_gt_dets']==3
    if kind=='perfect':
        assert np.array(m['HOTA']['HOTA'])==pytest.approx(np.ones(19));assert m['CLEAR']['MOTA']==1.;assert m['Identity']['IDF1']==1.
    elif kind=='switch':assert m['Identity']['IDF1']<1 and m['CLEAR']['IDSW']==1
    else:assert m['HOTA']['HOTA']==[0.]*19 and m['CLEAR']['CLR_FN']==3
    assert r['combined']['HOTA']['HOTA']==m['HOTA']['HOTA']

def test_result_duplicate_frame_identity_rejected():
    row=[1,1,1,1,10,10,1.,-1,-1,-1]
    with pytest.raises(Refusal):mot_result_bytes([row,row],info())

def test_dtype_compatibility_restored():
    before={k:np.__dict__.get(k) for k in ('float','int')}
    with numpy_legacy_dtypes():assert np.float is float and np.int is int
    assert {k:np.__dict__.get(k) for k in ('float','int')}==before
