from ffbbp import example_model,Budget
from ffbbp.field import InferenceConfig
from ffbbp.fidelity import FidelityPlan,adaptive_analyze
from ffbbp.runtime import analyze
from ffbbp.observations import Scan


def scans():return [Scan(t,float(t),'s',f'e{t}',((.1,),(.25,))) for t in range(3)]

def test_actual_escalation_keeps_law_and_input():
 m=example_model();spec=m.digest;ss=scans()
 out=adaptive_analyze(m,ss,InferenceConfig(engine='finite'),Budget(max_hypotheses=1),plan=FidelityPlan(max_attempts=3,local_mass_tolerance=1e-12))
 assert m.digest==spec;assert len(out['fidelity']['attempts'])==3
 assert [a['budget']['max_hypotheses'] for a in out['fidelity']['attempts']]==[1,4,16]
 assert out['decision']['status']=='SOFT_ONLY';assert out['fidelity']['global_error_certificate'] is False
 assert out['fidelity']['attempts'][-1]['max_local_discarded_mass']<out['fidelity']['attempts'][0]['max_local_discarded_mass']


def test_no_unnecessary_replay_when_exact_finite():
 m=example_model();ss=[Scan(0,0.,'s','x',((.1,),))]
 out=analyze(m,ss,InferenceConfig(engine='finite'),Budget(max_hypotheses=None),adaptive=True)
 assert len(out['fidelity']['attempts'])==1
 assert out['fidelity']['status']=='LOCAL_COMPUTE_CRITERIA_MET'
 assert out['result']['assurance']['global_posterior_error_bound'] is None
