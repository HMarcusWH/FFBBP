"""Unmodified source finite q2 complete late-two-newborn comparison, diagnostic only."""
import argparse,json
from pathlib import Path
from math import fsum
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from scripts.e7_e3g_d16_freeze import load


def compute(root):
 m,p,epochs=load(root)
 previous=[(w,pr) for w,pr in transition_row(m,None,2) if not w[0][2]]
 if len(previous)!=2:raise ValueError('D17 expected two empty first-epoch field states')
 contributions=[];n=0
 for old,pr in previous:
  a=pr*selected_epoch_likelihood(m,old,epochs[0],p,'A')
  for nxt,tp in transition_row(m,old,2):
   if len(nxt[0][2])==2:
    n+=1
    contributions.append(a*tp*selected_epoch_likelihood(m,nxt,epochs[1],p,'A'))
 if n!=2048:raise ValueError(f'D17 unexpected q2 histories {n}')
 return {'schema':'FFBBP_D17_UNMODIFIED_SOURCE_Q2_COMPLETE_LATE_PAIR_V1',
   'claim':'SOFT_ONLY','decision':'ABSTAIN_NUMERIC_DIAGNOSTIC_ONLY',
   'model_sha256':m.model_digest,'total_two_newborn_source_q2':fsum(contributions),
   'number_finite_grid_contributing_paths':n,'source_inference_interface_unchanged':True,
   'not_a_quadrature_error_certificate':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 args=a.parse_args();result=compute(Path(args.root))
 Path(args.out).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print('PASS D17 q2 source',result['total_two_newborn_source_q2'])
