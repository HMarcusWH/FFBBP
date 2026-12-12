import numpy as np,math
import pytest
from ffbbp.gaussian_model import gaussian_example,GaussianModel
from ffbbp.gaussian_pmbm import GaussianPMBM
from ffbbp.field import JointFilter,InferenceConfig
from ffbbp.common import Budget
from ffbbp.observations import Scan
from ffbbp.comparison import model_bank,compare_models

B=Budget(max_hypotheses=None,history_lag=None)

def ss():return [Scan(0,0.,'s','a',((-.2,),)),Scan(1,1.,'s','b',((.4,),))]

@pytest.mark.parametrize('seed',range(8))
def test_gaussian_two_scan_independent_janossy(seed):
 rng=np.random.default_rng(seed);m=gaussian_example(X=2);f=rng.normal(size=(2,1));scans=ss();p0=m.parameters(0,f[0]);p1=m.parameters(1,f[1]);H=m.observation_matrix;R=m.observation_covariance;A=p1['A'];Q=m.process_covariance
 mean=p0['birth_means'][0];C=m.birth_covariances[0];mean1=A@mean+p1['u'];C1=A@C@A.T+Q
 obs0=H@mean+p0['observation_offset'];obs1=H@mean1+p1['observation_offset']
 block=np.block([[H@C@H.T+R,H@C@A.T@H.T],[H@A@C@H.T,H@C1@H.T+R]])
 y0=np.array(scans[0].marks[0]);y1=np.array(scans[1].marks[0]);d0=p0['detection'];d1=p1['detection'];s=p1['survival'];b0=p0['beta'][0];b1=p1['beta'][0]
 w0=b0*d0*m.density(y0,obs0,H@C@H.T+R)*(1-s*d1)
 w1=b0*(1-d0)*s*d1*m.density(y1,obs1,H@C1@H.T+R)+b1*d1*m.density(y1,H@p1['birth_means'][0]+p1['observation_offset'],H@m.birth_covariances[0]@H.T+R)
 pair=b0*d0*s*d1*m.density(np.r_[y0,y1],np.r_[obs0,obs1],block)
 void=b0*(d0+(1-d0)*s*d1)+b1*d1+p0['clutter_rate']+p1['clutter_rate']
 expected=-void+math.log((w0+m.clutter_density(y0,p0['clutter_rate']))*(w1+m.clutter_density(y1,p1['clutter_rate']))+pair)
 filt=GaussianPMBM(m,B)
 for scan,z in zip(scans,f):filt.update(scan,z)
 assert filt.log_evidence==pytest.approx(expected,abs=1e-11)
 su=filt.summary();assert sum(su['cardinality_pmf'])==pytest.approx(1,abs=1e-8)
 assert sum(i*p for i,p in enumerate(su['cardinality_pmf']))==pytest.approx(su['expected_live_count'],abs=1e-8)

def test_gaussian_joint_and_recovery():
 m=gaussian_example(finite=True);j=JointFilter(m,InferenceConfig(engine='finite'),B);j.update(ss()[0]);q=JointFilter.from_state(m,j.state_dict());j.update(ss()[1]);q.update(ss()[1])
 assert j.result()==q.result();assert j.result()['tracking']['kind']=='continuous_gaussian'
 for tr in j.result()['tracking']['tracks']:
  for c in tr['trajectory_components']:
   assert np.linalg.eigvalsh(c['covariance']).min()>0

def test_gaussian_particle_multidimensional():
 m=gaussian_example(X=4,M=2,K=2);scans=[Scan(t,float(t),'s',str(t),((.1*t,.2*t),)) for t in range(5)]
 j=JointFilter(m,InferenceConfig(particles=10,seed=4),Budget(max_hypotheses=8,history_lag=3)).run(scans)
 assert len(j['field']['mean'])==5;assert j['tracking']['expected_live_count']>0
 assert all(len(c['mean'])<=12 for tr in j['tracking']['tracks'] for c in tr['trajectory_components'])

def test_gaussian_alternative_bank():
 m=gaussian_example();b=model_bank(m);r=compare_models(b,ss(),{x.id:1/7 for x in b},InferenceConfig(particles=4),Budget(max_hypotheses=4))
 assert len(r['ranking'])==7;assert sum(x['posterior_bank_probability'] for x in r['ranking'])==pytest.approx(1)

@pytest.mark.parametrize('rows',[[[[-.2]],[[.4]],[[-.1]]],[[[.2],[.6]],[],[[.5]]],[[],[],[]]])
def test_general_gaussian_references(rows):
 from ffbbp.gaussian_reference import likelihood_a,likelihood_b
 m=gaussian_example();scans=[Scan(t,float(t),'s',str(t),tuple(map(tuple,r))) for t,r in enumerate(rows)];f=np.array([[-.3],[.5],[.2]])
 a=likelihood_a(m,scans,f,B);b=likelihood_b(m,scans,f,B);p=GaussianPMBM(m,B)
 for s,z in zip(scans,f):p.update(s,z)
 assert a['log_evidence']==pytest.approx(b['log_evidence'],abs=1e-11)
 assert a['log_evidence']==pytest.approx(p.log_evidence,abs=1e-11)

def test_gaussian_integrated_reference():
 from ffbbp.reference import integrate_finite
 m=gaussian_example(finite=True);a=integrate_finite(m,ss(),'A',B);b=integrate_finite(m,ss(),'B',B);j=JointFilter(m,InferenceConfig(engine='finite'),B).run(ss())
 assert a['log_evidence']==pytest.approx(b['log_evidence']);assert j['log_evidence']==pytest.approx(a['log_evidence'])
 assert np.array(j['field']['mean'])==pytest.approx(np.array(a['field_mean']))

def test_frozen_models():
 from ffbbp import Refusal,example_model
 for m in (example_model(finite=False),gaussian_example()):
  with pytest.raises(Refusal):m.digest='pretend'
  p=m.field_prior;p['covariance'][0][0]=100
  assert m.field_prior['covariance'][0][0]!=100
