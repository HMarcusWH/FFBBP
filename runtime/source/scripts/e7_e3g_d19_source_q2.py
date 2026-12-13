"""Unmodified B017 source q=2 numeric diagnostic for D19 EXACTLY ONE survivor.

NOT a proof of the source's floating point accuracy or continuous-W bias.
Enumerates all 1024 original first-pair states and source conditional rows.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from itertools import product
from math import fsum
from functools import lru_cache
from ffbbp.common import Refusal,digest
from ffbbp.e7_e3g_population_quadrature import transition_row,beta_quantiles
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from ffbbp.continuous_influence import _base_stub
from scripts.e7_e3g_d16_freeze import load


def compute(root):
    model,profile,ep=load(Path(root));b=model.group.base
    pairs=[(w,p) for w,p in transition_row(model,None,2) if len(w[0][2])==2]
    if len(pairs)!=1024:raise Refusal('D19 expected complete 1024 q2 initial-pair states')
    paths=0;terms=[];survivor_counts=[0,0]
    @lru_cache(maxsize=8192)
    def likelihood(state):
        return selected_epoch_likelihood(model,state,ep[1],profile,'A')
    for parent,prior in pairs:
        obs0=selected_epoch_likelihood(model,parent,ep[0],profile,'A')
        oldworld=parent[0];pop=b.population_kernel(_base_stub(model.group,oldworld))
        for survivor in (0,1):
            probrows=[p for ids,k,p in pop if ids==(survivor,) and k==0]
            if len(probrows)!=1:raise Refusal('D19 population singleton row absent')
            pp=probrows[0]
            grow=b.group_kernel(_base_stub(model.group,oldworld),(survivor,))
            if len(grow)!=1 or grow[0][1]!=((survivor,),):raise Refusal('D19 unexpected one-survivor group partition')
            gp=grow[0][2]
            for f1,fp in enumerate(b.field_transition[oldworld[0]]):
                for child_w,wp in beta_quantiles(model,parent,survivor,2):
                    spatial=model.group.spatial_kernel(oldworld,(survivor,),((survivor,),),f1,(child_w,))
                    for sites,sp in spatial:
                        nextcore=(f1,2,((survivor,sites[0],child_w),),((survivor,),))
                        extrow=model.extent_rows(parent,nextcore)
                        if len(extrow)!=1:raise Refusal('D19 survivor extent row missing')
                        for e1,ex in enumerate(extrow[0]):
                            nextworld=(nextcore,((survivor,e1),))
                            terms.append(prior*obs0*pp*gp*fp*wp*sp*ex*likelihood(nextworld))
                            paths+=1;survivor_counts[survivor]+=1
    return {'schema':'FFBBP_D19_UNMODIFIED_SOURCE_Q2_INITIAL_PAIR_SINGLETON_SURVIVOR_DIAGNOSTIC_V1',
      'claim':'SOFT_ONLY','decision':'ABSTAIN_DIAGNOSTIC_ONLY',
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([x.to_dict() for x in ep]),
      'initial_two_birth_states':1024,'second_epoch_complete_singleton_paths':paths,
      'per_survivor_id_path_counts':survivor_counts,
      'numeric_q2_stratum_contribution':fsum(terms),
      'source_transition_kernel_and_selected_likelihood_unchanged':True,
      'no_floating_point_or_continuous_W_quadrature_certification':True,
      'mandatory_abstention':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 z=a.parse_args();r=compute(Path(z.root));Path(z.out).write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
 print('PASS D19 source q2',r['numeric_q2_stratum_contribution'],r['second_epoch_complete_singleton_paths'])
