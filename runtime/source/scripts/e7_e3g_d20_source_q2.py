"""Unmodified B017 q2 N0=2 -> both survive diagnostic (NOT certificate)."""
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
    model,profile,epochs=load(Path(root));b=model.group.base
    first=[(state,p) for state,p in transition_row(model,None,2) if len(state[0][2])==2]
    if len(first)!=1024:raise Refusal('D20 expected original initial-pair q2 support 1024')
    @lru_cache(maxsize=12000)
    def mark(f,sites,exts,w0,w1):
        core=(f,2,((0,sites[0],w0),(1,sites[1],w1)),((0,),(1,)))
        return selected_epoch_likelihood(model,(core,((0,exts[0]),(1,exts[1]))),epochs[1],profile,'A')
    nterms=0;parts=[];events={};minp=1
    for parent,p in first:
        core,oldext=parent
        op=selected_epoch_likelihood(model,parent,epochs[0],profile,'A')
        pop=b.population_kernel(_base_stub(model.group,core))
        p2=[v for s,k,v in pop if s==(0,1) and k==0]
        if len(p2)!=1:raise Refusal('D20 missing both-survivor event')
        p2=p2[0];minp=min(p2,minp)
        row=b.group_kernel(_base_stub(model.group,core),(0,1))
        q0=beta_quantiles(model,parent,0,2);q1=beta_quantiles(model,parent,1,2)
        for f1,fp in enumerate(b.field_transition[core[0]]):
            for ev,groups,gp in row:
                for (w0,wp0),(w1,wp1) in product(q0,q1):
                    spatial=model.group.spatial_kernel(core,(0,1),groups,f1,(w0,w1))
                    for sites,sp in spatial:
                        new_core=(f1,2,((0,sites[0],w0),(1,sites[1],w1)),groups)
                        erows=model.extent_rows(parent,new_core)
                        for extvals in product(*(tuple(enumerate(x)) for x in erows)):
                            exts=(extvals[0][0],extvals[1][0]);ep=extvals[0][1]*extvals[1][1]
                            v=p*op*p2*fp*gp*wp0*wp1*sp*ep*mark(f1,sites,exts,w0,w1)
                            parts.append(v);nterms+=1;events[ev]=events.get(ev,0)+1
    return {'schema':'FFBBP_D20_UNMODIFIED_SOURCE_Q2_PAIR_BOTH_SURVIVE_DIAGNOSTIC_V1',
      'claim':'SOFT_ONLY','decision':'ABSTAIN_DIAGNOSTIC_ONLY',
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([x.to_dict() for x in epochs]),
      'first_pair_q2_states':len(first),'second_epoch_full_pair_paths':nterms,
      'group_event_path_counts':events,'smallest_source_double_survival_probability':minp,
      'emission_source_cache_entries':mark.cache_info().currsize,
      'source_q2_likelihood_contribution_binary64':fsum(parts),
      'unchanged_source_group_spatial_extent_population_and_likelihood_functions':True,
      'not_a_continuous_integral_numerical_error_or_posterior_certificate':True,
      'mandatory_abstention':True}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True);z=a.parse_args()
 out=compute(z.root);Path(z.out).parent.mkdir(parents=True,exist_ok=True)
 Path(z.out).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
 print('D20 source q2',out['source_q2_likelihood_contribution_binary64'],out['second_epoch_full_pair_paths'])
