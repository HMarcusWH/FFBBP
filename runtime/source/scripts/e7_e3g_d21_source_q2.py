"""Unmodified pinned B017 q2 numerical diagnostics for both D21 mixed branches."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from math import fsum
from collections import Counter
from ffbbp.common import Refusal,digest
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from scripts.e7_e3g_d16_freeze import load

SCHEMA='FFBBP_D21_UNMODIFIED_SOURCE_Q2_MIXED_BIRTH_DIAGNOSTIC_V1'

def compute(root):
    model,profile,epochs=load(Path(root))
    first=[(world,p) for world,p in transition_row(model,None,2)
           if len(world[0][2])==1 and world[0][1]==1]
    if len(first)!=32:raise Refusal(f'D21 initial q2 singleton support changed: {len(first)}')
    chunks={'replacement':[],'survive_newborn':[]}; counts=Counter();parentmass=[]
    for parent,p in first:
        obs0=selected_epoch_likelihood(model,parent,epochs[0],profile,'A')
        row=transition_row(model,parent,2)
        for new,tr in row:
            core=new[0]
            if core[1]!=2:continue
            ids=tuple(v[0] for v in core[2]);key=None
            if ids==(1,):key='replacement'
            elif ids==(0,1):key='survive_newborn'
            if key is None:raise Refusal('D21 unexpected new-born support')
            obs1=selected_epoch_likelihood(model,new,epochs[1],profile,'A')
            chunks[key].append(p*obs0*tr*obs1);counts[key]+=1
        parentmass.append(fsum(v for _,v in row))
    if not all(c>0 for c in counts.values()):raise Refusal('D21 incomplete source q2 paths')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_NUMERIC_DIAGNOSTIC_NOT_CERTIFICATE',
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([e.to_dict() for e in epochs]),
      'first_singleton_q2_states':len(first),'complete_mixed_source_paths':dict(counts),
      'replacement_q2_source_binary64':fsum(chunks['replacement']),
      'survive_newborn_q2_source_binary64':fsum(chunks['survive_newborn']),
      'maximum_source_row_mass_error':max(abs(x-1) for x in parentmass),
      'source_functions_unchanged':True,
      'not_a_continuous_W_quadrature_or_posterior_certificate':True,'mandatory_abstention':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 z=a.parse_args();v=compute(z.root)
 p=Path(z.out);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
 print(v['complete_mixed_source_paths'],v['replacement_q2_source_binary64'],v['survive_newborn_q2_source_binary64'])
