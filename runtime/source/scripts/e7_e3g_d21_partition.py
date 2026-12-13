"""Independent standard-library Fraction assembly of all ten D21 physical classes.

Does not run, trust, or replace any posterior inference implementation. It reads
SHA-locked historical exact-rational stratum intervals and a newly frozen D21
mixed-birth interval, then applies exhaustive capped-count partition algebra.
"""
from __future__ import annotations
import json,hashlib
from pathlib import Path
from fractions import Fraction as Q
from ffbbp.common import Refusal,digest
from ffbbp.e7_e3g_d16_late_birth import _pre
from ffbbp.e7_e3g_d4_two_epoch_reference import fixed_world_any_epoch_binary64_subcertificate
from scripts.e7_e3g_d16_freeze import load
from ffbbp.e7_e3g_d_gaussian_interval import val,mul,_rat

SCHEMA='FFBBP_D21_EXHAUSTIVE_CAPPED_T2_STRUCTURAL_HISTORY_FRACTION_BOUNDS_V1'
DATA={
 '0_births_0_late':(0,None,None),
 '0_births_1_late':(1,'D16_LATE_8_3.json',('single_continuous_W_density_lower_exact','single_continuous_W_density_upper_exact')),
 '0_births_2_late':(2,'D17_FULL_TWO_NEWBORNS_GRID_3.json',('continuous_density_lower_exact','continuous_density_upper_exact')),
 '1_births_extinct_no_late':(0,'D14_ADAPTIVE_LEAVES_64.json',('continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_lower_exact','continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_upper_exact')),
 '1_births_survive_no_late':(1,'D15_CHEB_4_1_RADIUS_1_3.json',('continuous_W_survivor_stratum_density_lower_exact','continuous_W_survivor_stratum_density_upper_exact')),
 '1_births_extinct_1_late':(1,'D21_MIXED_G2_MOMENTS.json',('replacement_density_lower_exact','replacement_density_upper_exact')),
 '1_births_survive_1_late':(2,'D21_MIXED_G2_MOMENTS.json',('survive_plus_newborn_density_lower_exact','survive_plus_newborn_density_upper_exact')),
 '2_births_extinct_no_late':(0,'D18_INITIAL_PAIR_EXTINCT_GRID_3.json',('continuous_density_lower_exact','continuous_density_upper_exact')),
 '2_births_one_survive_no_late':(1,'D19_INITIAL_PAIR_SINGLETON_G2_MOMENTS.json',('continuous_density_lower_exact','continuous_density_upper_exact')),
 '2_births_two_survive_no_late':(2,'D20_PAIR_G2_FULL_MIX_MOMENTS.json',('continuous_density_lower_exact','continuous_density_upper_exact')),
}


def _sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def compute(root):
 root=Path(root);model,profile,epochs=load(root)
 b=model.group.base
 if not (b.max_live==2 and b.max_ever_born==2 and b.max_births_per_epoch==2 and len(epochs)==2):
  raise Refusal('D21 exhaustive partition valid only for frozen two-ordinal T2 cap')
 ids=(model.model_digest,digest(profile.to_dict()),digest([e.to_dict() for e in epochs]))
 pre=_pre(model,profile,epochs)
 empty=((0,0,(),()),())
 a=fixed_world_any_epoch_binary64_subcertificate(model,epochs[0],profile,empty)
 z=fixed_world_any_epoch_binary64_subcertificate(model,epochs[1],profile,empty)
 field=sum((_rat(b.field_initial[f0])*sum(map(_rat,b.field_transition[f0])) for f0 in (0,1)),Q(0))
 emptyiv=mul(mul(pre['pnone'],pre['pnone']),mul(
  val(field),(Q(a['true_fixed_binary_W_density_lower_exact'])*Q(z['true_fixed_binary_W_density_lower_exact']),
              Q(a['true_fixed_binary_W_density_upper_exact'])*Q(z['true_fixed_binary_W_density_upper_exact']))))
 if not 0<emptyiv[0]<=emptyiv[1]:raise Refusal('D21 exact zero-birth interval unavailable')
 hist={}; filehashes={}; grouped={k:[Q(0),Q(0)] for k in (0,1,2)}
 for key,(live,name,cols) in DATA.items():
  if name is None:ll,uu=emptyiv;origin='D21_DIRECT_ZERO_BIRTH'
  else:
   # D21 in its own research evidence dir; all other stages read only frozen parents.
   di=21 if name.startswith('D21_') else int(name.split('_')[0][1:])
   folder=root/f'evidence/e7_e3g_d{di}_research';path=folder/name
   if di<=20:
    locked=json.loads((folder/f'D{di}_FROZEN_CONTENT_HASHES.json').read_text())
    if locked.get('sha256_by_name',{}).get(name)!=_sha(path):raise Refusal('D21 inherited stage digest mismatch')
   d=json.loads(path.read_text());origin=f'D{di}'
   if tuple(d.get(k) for k in ('model_sha256','profile_sha256','observations_sha256'))!=ids or d.get('claim')!='SOFT_ONLY':
    raise Refusal('D21 historical stage or source identity changed')
   if d.get('mandatory_abstention') is not True or d.get('full_continuous_W_posterior_error_certified') is True:
    raise Refusal('D21 forbidden promotion of inherited stage')
   if di==21 and (d.get('replacement_complete') is not True or d.get('survive_plus_newborn_complete') is not True):
    raise Refusal('D21 mixed histories not certified completely')
   ll,uu=Q(d[cols[0]]),Q(d[cols[1]])
   filehashes[name]=_sha(path)
  if not 0<ll<=uu:raise Refusal('D21 structural history has invalid interval')
  grouped[live][0]+=ll;grouped[live][1]+=uu
  hist[key]={'live':live,'lower_exact':str(ll),'upper_exact':str(uu),'lower_display':float(ll),
    'upper_display':float(uu),'proof_origin':origin}
 if len(hist)!=10 or sorted([p['live'] for p in hist.values()])!=[0,0,0,1,1,1,1,2,2,2]:
  raise Refusal('D21 capped-history enumeration is not exhaustive')
 full_lo=sum((v[0] for v in grouped.values()),Q(0));full_hi=sum((v[1] for v in grouped.values()),Q(0))
 if not 0<full_lo<=full_hi:raise Refusal('D21 invalid full-observation likelihood')
 post={}
 for n in (0,1,2):
  numlo,numhi=grouped[n];otherlo=sum((grouped[k][0] for k in (0,1,2) if k!=n),Q(0))
  otherhi=sum((grouped[k][1] for k in (0,1,2) if k!=n),Q(0))
  low=numlo/(numlo+otherhi);high=numhi/(numhi+otherlo)
  post[str(n)]={'lower_exact':str(low),'upper_exact':str(high),'lower_display':float(low),'upper_display':float(high)}
 atleast_lo=(grouped[1][0]+grouped[2][0])/(grouped[1][0]+grouped[2][0]+grouped[0][1])
 atleast_hi=(grouped[1][1]+grouped[2][1])/(grouped[1][1]+grouped[2][1]+grouped[0][0])
 d20=json.loads((root/'evidence/e7_e3g_d20_research/D20_FINAL_MATHEMATICAL_CERTIFICATE.json').read_text())
 prior=Q(d20['new_full_observation_evidence_lower_exact'])
 if full_lo<prior:raise Refusal('D21 full floor unexpectedly drops prior lower bound')
 return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_GLOBAL_Q2_BIAS_AND_NUMERIC_POSTERIOR_QUALIFICATION_OPEN',
   'model_sha256':ids[0],'profile_sha256':ids[1],'observations_sha256':ids[2],
   'exact_source_field_row_mass':str(field),'exact_empty_history_density_lower_exact':str(emptyiv[0]),
   'exact_empty_history_density_upper_exact':str(emptyiv[1]),
   'ten_exhaustive_disjoint_structural_classes':hist,
   'inherited_frozen_strata_sha256':filehashes,
   'complete_structural_history_partition_proven':True,
   'full_evidence_density_lower_exact':str(full_lo),'full_evidence_density_upper_exact':str(full_hi),
   'full_evidence_density_lower_display':float(full_lo),'full_evidence_density_upper_display':float(full_hi),
   'historical_D20_lower_exact':str(prior),'lower_bound_increase_over_D20_exact':str(full_lo-prior),
   'event_posteriors_conditional_on_exact_continuous_W_model':{'N2_live_'+k:v for k,v in post.items()},
   'P_at_least_one_alive_lower_exact':str(atleast_lo),'P_at_least_one_alive_upper_exact':str(atleast_hi),
   'P_at_least_one_alive_lower_display':float(atleast_lo),'P_at_least_one_alive_upper_display':float(atleast_hi),
   'finite_q2_source_output_error_from_continuous_W_certified':False,
   'full_posterior_distribution_or_q2_bias_certified':False,
   'external_physical_or_operational_claim_allowed':False,
   'mandatory_abstention':True}

if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 z=a.parse_args();out=compute(z.root)
 p=Path(z.out);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
 print('D21 full evidence interval',out['full_evidence_density_lower_display'],out['full_evidence_density_upper_display'])
 print('D21 N2 posterior', {k:(v['lower_display'],v['upper_display']) for k,v in out['event_posteriors_conditional_on_exact_continuous_W_model'].items()})
