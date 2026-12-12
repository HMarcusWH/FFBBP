"""Independent generative simulator. Oracle truths are a separate return value."""
from __future__ import annotations
import numpy as np
from .observations import Scan
from .common import Refusal,BudgetExceeded


def simulate(model,steps,seed=0,partition='EXPERIMENT',outages=(),max_population=100000):
    if getattr(model,'object_space','finite')=='continuous_gaussian':return simulate_gaussian(model,steps,seed,partition,outages,max_population)
    if type(steps) is not int or steps<1:raise Refusal('simulation horizon')
    rng=np.random.default_rng(seed);live={};fields=[];truth=[];scans=[];prev=None;next_id=0
    # Uses sampling, not PMBM prediction/update code or association probabilities.
    for t in range(steps):
        f=model.sample_field(rng,prev);prev=f;fields.append(f.tolist());active=t not in outages
        beta,survival,Q,detection,means,clutter_rate=model.parameters(t,f,active)
        survived={}
        for oid,x in live.items():
            if rng.random()<survival[x]:survived[oid]=int(rng.choice(model.D,p=Q[x]))
        live=survived
        for x,b in enumerate(beta):
            n=int(rng.poisson(b))
            if len(live)+n>max_population:raise BudgetExceeded('simulator population')
            for _ in range(n):live[next_id]=x;next_id+=1
        marks=[];origins=[]
        for oid,x in live.items():
            if rng.random()<detection[x]:marks.append(tuple(rng.multivariate_normal(means[x],model.covariances[x])));origins.append(oid)
        for _ in range(int(rng.poisson(clutter_rate))):
            c=int(rng.choice(len(model.clutter_weights),p=model.clutter_weights))
            marks.append(tuple(rng.multivariate_normal(model.clutter_means[c],model.clutter_covariances[c])));origins.append(None)
        order=sorted(range(len(marks)),key=lambda j:marks[j]);marks=[marks[j] for j in order];origins=[origins[j] for j in order]
        scans.append(Scan(t,float(t),'simulated-sensor',f'world-{seed}-scan-{t}',tuple(marks),active=active,partition=partition))
        truth.append({'epoch':t,'live_objects':dict(live),'observed_origins':origins})
    return scans,{'field_path':fields,'scans':truth,'generator_seed':seed,'model_digest':model.digest,'oracle_only':True}


def simulate_gaussian(model,steps,seed=0,partition='EXPERIMENT',outages=(),max_population=100000):
    if type(steps) is not int or steps<1:raise Refusal('simulation horizon')
    rng=np.random.default_rng(seed);live={};scans=[];truth=[];fields=[];previous=None;next_id=0
    for t in range(steps):
        f=model.sample_field(rng,previous);previous=f;fields.append(f.tolist());par=model.parameters(t,f,t not in outages)
        alive={}
        for oid,x in live.items():
            if rng.random()<par['survival']:alive[oid]=rng.multivariate_normal(par['A']@x+par['u'],model.process_covariance)
        live=alive
        for j,b in enumerate(par['beta']):
            n=int(rng.poisson(b))
            if len(live)+n>max_population:raise BudgetExceeded('simulation population')
            for _ in range(n):live[next_id]=rng.multivariate_normal(par['birth_means'][j],model.birth_covariances[j]);next_id+=1
        marks=[];origins=[]
        for oid,x in live.items():
            if rng.random()<par['detection']:marks.append(tuple(rng.multivariate_normal(model.observation_matrix@x+par['observation_offset'],model.observation_covariance)));origins.append(oid)
        for _ in range(int(rng.poisson(par['clutter_rate']))):
            j=int(rng.choice(len(model.clutter_weights),p=model.clutter_weights));marks.append(tuple(rng.multivariate_normal(model.clutter_means[j],model.clutter_covariances[j])));origins.append(None)
        order=sorted(range(len(marks)),key=lambda i:marks[i]);marks=[marks[i] for i in order];origins=[origins[i] for i in order]
        scans.append(Scan(t,float(t),'simulated-sensor',f'world-{seed}-scan-{t}',tuple(marks),active=t not in outages,partition=partition))
        truth.append({'epoch':t,'live_objects':{str(i):x.tolist() for i,x in live.items()},'observed_origins':origins})
    return scans,{'field_path':fields,'scans':truth,'generator_seed':seed,'model_digest':model.digest,'oracle_only':True}
