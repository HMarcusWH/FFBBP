"""U06B small finite support proposal parity and matched-particle reference study."""
from __future__ import annotations
import json,time,math,pathlib
from ffbbp.u05_joint import demo_model,JointEpoch,CountOpportunity,OperatorOpportunity
from ffbbp.multisensor_group import PhysicalEpoch,ObservationOpportunity
from ffbbp.common import digest
from ffbbp.u06b_u05_bridge import finite_b016_joint_proposal
from ffbbp.u06b_native_adapters import environment_report

def epoch():
    h=ObservationOpportunity('A','h-campaign','ACTIVE',(1,),source_sha256=digest('u06b-h'))
    c=CountOpportunity('C','c-campaign','ACTIVE',1,.7,digest('u06b-c'))
    o=OperatorOpportunity('O','o-campaign','ACTIVE',.4,.5,digest('u06b-o'))
    return JointEpoch(PhysicalEpoch(0,0.,(h,)),c,o)

def run():
    model=demo_model(continuous=False,max_live=1,max_ever_born=1)
    ep=epoch()
    rows=[];exact=None
    for n in (100,300,1200,5000):
        for style in ('uniform','population_prior'):
            logit=None
            if style=='population_prior':
                states=list(model.group.transition_events(None))
                logit=[math.log(max(p,1e-15)) for state,e,p in states]
            runs=[]
            for seed in (11,23,41,67):
                t=time.perf_counter();r=finite_b016_joint_proposal(model,ep,
                            proposal_logits=logit,seed=seed,particles=n)
                elapsed=time.perf_counter()-t
                if exact is None:exact=r['exact_expected_population']
                runs.append({'seed':seed,'seconds':elapsed,
                    'population_error':abs(r['sampled_expected_population']-exact),
                    'ess':r['finite_sample_ess']})
            rows.append({'particles':n,'proposal':style,
                'mean_abs_population_error':math.fsum(q['population_error'] for q in runs)/len(runs),
                'mean_ess':math.fsum(q['ess'] for q in runs)/len(runs),
                'mean_seconds':math.fsum(q['seconds'] for q in runs)/len(runs)})
    return {'schema':'U06B_EXACT_FINITE_SUPPORT_MATCHED_PARTICLE_CAMPAIGN',
       'target':'U05_NEW_SHARED_LATENT_HGCO_B016_ONE_STEP','expected_population':exact,
       'runs_per_setting':4,'rows':rows,
       'environment':environment_report(),
       'limitations':{'native_PyG_proposal':False,'native_GPyTorch':False,
           'proposal_trained':False,'error_envelope_certified':False,'real_source':False,
           'measure':'conditional one-transition population mean','method':'self-normalized finite IS'}}

if __name__=='__main__':
    import sys
    output=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else None
    obj=run();s=json.dumps(obj,sort_keys=True,indent=2)
    if output:output.write_text(s+'\n')
    else:print(s)
