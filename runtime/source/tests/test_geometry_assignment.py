import itertools,math
import numpy as np
import pytest
from scipy.special import logsumexp
from ffbbp.assignment import ranked_assignments
from ffbbp.common import WorkMeter,Refusal,Budget
from ffbbp.geometry import fit_signatures,similarity_graph,spatial_basis_model
from ffbbp.kalman import filter_smooth
from ffbbp import example_model
from ffbbp.field import JointFilter,InferenceConfig
from ffbbp.simulate import simulate

@pytest.mark.parametrize('seed',range(12))
def test_ranked_dp_exact(seed):
 r=np.random.default_rng(seed);opts=[[(-1,float(r.random()),None)]+[(j,float(r.random()),None) for j in range(3)] for _ in range(3)];new=r.random(3)
 brute=[]
 for choices in itertools.product(range(4),repeat=3):
  js=[opts[i][c][0] for i,c in enumerate(choices)];used=[j for j in js if j>=0]
  if len(set(used))!=len(used):continue
  w=sum(math.log(opts[i][c][1]) for i,c in enumerate(choices))+sum(math.log(new[j]) for j in range(3) if j not in used);brute.append(w)
 z,ranked=ranked_assignments(opts,new,5,WorkMeter(100000,10))
 assert z==pytest.approx(float(logsumexp(brute)))
 assert [x[0] for x in ranked]==pytest.approx(sorted(brute,reverse=True)[:5])

def test_metric_train_only():
 records=[{'record_id':str(i),'partition':'TRAIN','features':[float(i),i*i*.1]} for i in range(6)]
 a=fit_signatures(records,dimension=2);records.append({'record_id':'heldout','partition':'CONFIRM','features':[1e10,-1e10]});b=fit_signatures(records,dimension=2)
 assert a==b
 z,c=a.transform([.2,.3],np.eye(2));assert c.shape==(2,2)
 g=similarity_graph([z,z+.1,z-.1],1);assert len(g)==3;assert all(e['authority']=='CANDIDATE_ONLY' for e in g)

def test_metric_pair_boundary():
 r=[{'record_id':str(i),'partition':'TRAIN','features':[i,1]} for i in range(4)]
 with pytest.raises(Refusal):fit_signatures(r,pairs=[{'left':'0','right':'1','similar':1,'partition':'CONFIRM'}])

def test_spatial_gp_live():
 m=spatial_basis_model(example_model(D=3),[[0.],[1.],[2.]],[[0.],[2.]])
 ss,_=simulate(m,4,12);result=JointFilter(m,InferenceConfig(particles=8),Budget(history_lag=2)).run(ss)
 assert np.shape(result['field']['mean'])==(4,2)

def test_rts_against_dense_conditioning():
 T=5;A=.8;Q=.3;R=.4;y=np.arange(T)*.1
 out=filter_smooth(y[:,None],[[A]],[[Q]],[[1.]],[[R]],[0.],[[1.]])
 C=np.zeros((T,T));C[0,0]=1
 for i in range(1,T):
  C[i,:i]=A*C[i-1,:i];C[:i,i]=C[i,:i];C[i,i]=A*A*C[i-1,i-1]+Q
 mu=C@np.linalg.solve(C+np.eye(T)*R,y);P=C-C@np.linalg.solve(C+np.eye(T)*R,C)
 assert out['mean'][:,0]==pytest.approx(mu,abs=1e-12)
 assert out['covariance'][:,0,0]==pytest.approx(np.diag(P),abs=1e-12)
