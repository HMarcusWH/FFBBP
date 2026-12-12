import math
import numpy as np
import pytest
from ffbbp import Model,example_model,Budget,Refusal
from ffbbp.observations import Scan
from ffbbp.reference import likelihood_a,likelihood_b,integrate_finite
from ffbbp.pmbm import PMBM

EXACT=Budget(max_hypotheses=None,history_lag=None,timeout_seconds=60)

def scans(rows):return [Scan(t,float(t),'synthetic',f's{t}',tuple(tuple(y) for y in r)) for t,r in enumerate(rows)]

@pytest.mark.parametrize('rows',[ [[],[],[]],[[[-.2]],[[.4]],[[-.1]]],[[[-.2],[.6]],[],[[.1]]],[[],[[.2]],[]],[[[0.],[0.]],[[.1]]]])
@pytest.mark.parametrize('D',[1,2,3])
def test_three_algorithms(rows,D):
 m=example_model(D=D);ss=scans(rows);f=np.linspace(-.4,.6,len(ss))[:,None]
 a=likelihood_a(m,ss,f,EXACT);b=likelihood_b(m,ss,f,EXACT)
 p=PMBM(m,EXACT)
 for s,z in zip(ss,f):p.update(s,z)
 assert a['log_evidence']==pytest.approx(b['log_evidence'],abs=2e-11)
 assert a['log_evidence']==pytest.approx(p.log_evidence,abs=2e-11)
 su=p.summary();assert sum(su['cardinality_pmf'])==pytest.approx(1,abs=1e-8)
 assert sum(i*x for i,x in enumerate(su['cardinality_pmf']))==pytest.approx(su['expected_live_count'],abs=1e-8)

@pytest.mark.parametrize('seed',range(12))
def test_randomized_reference(seed):
 rng=np.random.default_rng(seed);spec=example_model().to_dict()
 spec['survival']=rng.uniform(.1,.99,2).tolist();spec['detection']=rng.uniform(.05,.95,2).tolist()
 spec['motion_response']=rng.normal(0,.3,(2,2,1)).tolist()
 m=Model(spec);ss=scans([[[rng.normal()]],[[rng.normal()]],[]]);f=rng.normal(size=(3,1))
 a=likelihood_a(m,ss,f,EXACT);b=likelihood_b(m,ss,f,EXACT);p=PMBM(m,EXACT)
 for s,z in zip(ss,f):p.update(s,z)
 assert p.log_evidence==pytest.approx(a['log_evidence'],abs=1e-11)
 assert p.log_evidence==pytest.approx(b['log_evidence'],abs=1e-11)

def test_inactive_not_empty():
 m=example_model();s=Scan(0,0.,'s','a',(),active=False);p=PMBM(m);assert p.update(s,[0.])==pytest.approx(0)
 q=PMBM(m);assert q.update(Scan(0,0.,'s','b',()),[0.])<0

def test_multidimensional():
 m=example_model(D=2,M=2,K=2);ss=scans([[[.1,.2]],[[.4,.3]]]);f=np.array([[.1,.2],[.3,-.2]])
 a=likelihood_a(m,ss,f,EXACT);b=likelihood_b(m,ss,f,EXACT);p=PMBM(m,EXACT)
 for s,z in zip(ss,f):p.update(s,z)
 assert p.log_evidence==pytest.approx(a['log_evidence']);assert p.log_evidence==pytest.approx(b['log_evidence'])

def test_birth_and_zero_limits():
 spec=example_model().to_dict();spec['birth']=[[0.,0.]];spec['clutter_rate']=.4;m=Model(spec)
 ss=scans([[[.2]],[]]);a=likelihood_a(m,ss,[[0.],[0.]],EXACT);p=PMBM(m,EXACT)
 for s in ss:p.update(s,[0.])
 assert p.log_evidence==pytest.approx(a['log_evidence']);assert p.summary()['expected_live_count']==0

def test_exact_finite_integration():
 m=example_model();ss=scans([[[.2]],[[.3]]]);a=integrate_finite(m,ss,'A',EXACT);b=integrate_finite(m,ss,'B',EXACT)
 assert a['log_evidence']==pytest.approx(b['log_evidence']);assert a['field_mean']==pytest.approx(np.asarray(b['field_mean']))

def test_prior_digest():
 a=example_model(finite=False);s=a.to_dict();s['field_prior']['covariance']=[[1.01]];b=Model(s);assert a.digest!=b.digest

def test_truncation_and_checkpoint():
 m=example_model();ss=scans([[[.2]],[[.4]],[[.5]]]);p=PMBM(m,Budget(max_hypotheses=1))
 for s in ss[:2]:p.update(s,[0.])
 assert p.ledger[-1]['discarded_mass_this_update']>0
 q=PMBM.from_state(m,p.state_dict(),p.budget);p.update(ss[2],[.2]);q.update(ss[2],[.2]);assert p.state_dict()==q.state_dict()
