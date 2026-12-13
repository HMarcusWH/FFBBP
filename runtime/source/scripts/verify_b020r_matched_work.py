#!/usr/bin/env python3
"""Diagnostic, not a prospective matched-CPU benchmark; compare draw counts explicitly."""
from __future__ import annotations
import json,math,sys,argparse,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.common import write_json
from ffbbp.interacting_group_reference import independent_forward
from ffbbp.interacting_group_smc import JointGParticleFilter
from ffbbp.interacting_group_rejuvenated import JointGResampleMoveFilter
from verify_e4_interacting import draw
from verify_b020r_rejuvenation import tv,mass

def main():
 p=argparse.ArgumentParser();p.add_argument('--cases',type=int,default=16)
 p.add_argument('--particles',type=int,default=500);p.add_argument('--out',required=True);a=p.parse_args()
 if not 1<=a.cases<=48 or not 100<=a.particles<=2000:raise SystemExit('budget')
 rows=[];start=time.monotonic()
 for j in range(a.cases):
  seed=20261012+j*4
  while seed%31==0:seed+=4
  m,epochs,_=draw(seed)
  if len(epochs)!=2 or m.n>3:continue
  ref=independent_forward(m,epochs,max_terms=600000,max_worlds=800)
  boost=3 if j%2 else 1.5
  xs=[]
  for name,count,pool,moves in (('baseline_same_particles',a.particles,1,0),
                                ('new_pool_move',a.particles,3,2),
                                ('baseline_5x_particles',a.particles*5,1,0)):
   if pool==1 and moves==0:
    f=JointGParticleFilter(m,particles=count,seed=seed+991,event_boost=boost)
   else:f=JointGResampleMoveFilter(m,particles=count,seed=seed+991,event_boost=boost,
             candidate_pool=pool,move_sweeps=moves,max_suffix_depth=2)
   t=time.monotonic();r=f.run(epochs)
   xs.append({'arm':name,'particles':count,'tv':tv(mass(f.particle_state),ref['posterior']),
              'abs_log_error':abs(r['log_evidence_estimate']-ref['log_evidence']),
              'transition_rejection_draws':(f.sampler.draws if not hasattr(f,'move_sampler')
                     else f.sampler.draws+f.move_sampler.draws),'runtime_seconds':time.monotonic()-t})
  rows.append({'seed':seed,'arms':xs})
 mean=lambda name,key:math.fsum(next(a[key] for a in r['arms'] if a['arm']==name) for r in rows)/len(rows)
 result={'schema':'FFBBP_B020R_MATCHED_PROPOSAL_WORK_DIAGNOSTIC_V1','cases':len(rows),
         'means':{name:{key:mean(name,key) for key in ('tv','abs_log_error','transition_rejection_draws','runtime_seconds')}
             for name in ('baseline_same_particles','new_pool_move','baseline_5x_particles')},
         'all_results':rows,'elapsed':time.monotonic()-start,
         'claim':'SOFT_ONLY','not_equal_compute_guarantee':True,'preserve_unfavorable_results':True}
 write_json(a.out,result)
 print(json.dumps(result['means'],indent=2))
if __name__=='__main__':main()
