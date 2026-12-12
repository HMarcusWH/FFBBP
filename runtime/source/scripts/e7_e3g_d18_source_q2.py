"""Diagnostic, not proof: unchanged source initial-pair q2 and population extinction.

Uses original transition_row(None,2), source selected_epoch_likelihood and
B016 population_kernel on each actual parent core. Checks a few full t1 source
transition rows for consistency, without altering Phase B refusals.
"""
import argparse,json
from pathlib import Path
from math import fsum
from ffbbp.common import Refusal,digest
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from ffbbp.continuous_influence import _base_stub
from scripts.e7_e3g_d16_freeze import load


def calculate(root):
    model,profile,epochs=load(Path(root))
    initial=transition_row(model,None,2)
    pairs=[(w,p) for w,p in initial if len(w[0][2])==2]
    if len(pairs)!=1024:raise Refusal(f'D18 expected 1024 first-pair quadrature states, got {len(pairs)}')
    empty=((0,2,(),()),())
    t1=selected_epoch_likelihood(model,empty,epochs[1],profile,'A')
    terms=[];structural=[];witness=[]
    for index,(world,prob) in enumerate(pairs):
        row=model.group.base.population_kernel(_base_stub(model.group,world[0]))
        none=[p for survivors,k,p in row if not survivors and k==0]
        if len(none)!=1:raise Refusal('D18 no-survivor no-birth B016 row support missing')
        ph=none[0]
        fields=fsum(model.group.base.field_transition[world[0][0]])
        terms.append(prob*selected_epoch_likelihood(model,world,epochs[0],profile,'A')*ph*fields*t1)
        if index in (0,101,202,301,511,723,911,1023):
            rows=transition_row(model,world,2)
            real=fsum(p for nxt,p in rows if len(nxt[0][2])==0)
            if abs(real-ph*fields)>1e-12:raise Refusal('D18 full unchanged t1 transition disagrees with selected population row')
            witness.append({'source_index':index,'structural_probability':real,'population_kernel_probability':ph})
    return {'schema':'FFBBP_D18_UNMODIFIED_SOURCE_Q2_INITIAL_TWO_EXTINCT_DIAGNOSTIC_V1',
       'claim':'SOFT_ONLY','decision':'ABSTAIN_DIAGNOSTIC_ONLY',
       'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
       'observations_sha256':digest([e.to_dict() for e in epochs]),
       'first_pair_grid_worlds':len(pairs),
       'implied_first_pair_second_empty_arcs':2*len(pairs),
       't1_full_row_witnesses':witness,
       'two_epoch_initial_two_both_extinct_source_q2_numeric':fsum(terms),
       'no_source_program_or_quadrature_error_certification':True,
       'unchanged_source_used':True}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();r=calculate(a.root)
    Path(a.out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
    print('PASS D18 source q2',r['two_epoch_initial_two_both_extinct_source_q2_numeric'])
