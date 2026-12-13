"""N22 independently recompute source-ordered first-live q2 means with Fraction.

NO imports from N22 producer. Follows the original transition_row ordinal source,
uses Fraction arithmetic on all sealed factor tape products and emitted W floats,
then independently emulates D4 nested math.fsum and posterior divisions.
"""
from __future__ import annotations
import hashlib,json,math,struct,zipfile
from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path
import sys
from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood

INDEX_HASH='df887a81008c3b8620d1a656e70670e3058ec7fcad4aac48169863d0b68204e5'
N21_SHA='f0303b3f2cdfff1c75c116855d46677e81069daf761619fbc8ec76f8c3a09a8b'
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
PREFIX='FFBBP_B017_BUILD3I3_EXPLICIT_INDEX_2026-10-24/SOURCE/evidence/b017_build3i3_indexed_q2/'
SHA_LOCK={
 'ffbbp/e7_e3g_d4_two_epoch_reference.py':'5452c34166ef6102c51886826ec8342758412e6dbca59c069b281d0902bd9b19',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'ffbbp/e7_e3g_selected_gaussian.py':'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601',
 'ffbbp/b017_build3_source_bounds.py':'3a2985f8713edb2c35b45a019cc0192cb0ee3eca47b9f9cccb15560965a4858e',
 'evidence/b017_n21/N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json':'2fc1564d47dd279bfed4888c5a47cb4624092a1d53ee7260084ae6359ac16080',
 'evidence/b017_n21/N21_ORIGINAL_D4_NATIVE_REPLAY.json':'b280cd353f561faaf48cce26d6dec10883d622fa923450eb960c2263f43d37e8',
 'evidence/b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json':'480d7ea913bb98fee4eec339d8ea7a4a0652af6b4e938e5f1e4f1543a3cc91ec',
 'evidence/b017_n20/N20_NATIVE_SELECTED_JANOSSY_CERTIFICATE.json':'e08b5b2c12d7874ffbcf1f7cad1dc1b1084f17d026c5e7e30cbc02b1c3eb3d90',
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':'fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0',
}
SCHEMA='FFBBP_B017_N22_INDEPENDENT_FRACTION_FIRST_LIVE_REVIEW_V1'

def can(d):return (json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()

def validate_claim(cert):
 if cert.get('schema')!='FFBBP_B017_N22_ORIGINAL_D4_FIRST_LIVE_W_MEANS_ISSUED_Q2_V1' or cert.get('status')!='PASS_SCOPED_ONLY' or cert.get('classification')!='PRIVATE' or cert.get('claim')!='SOFT_ONLY':
  raise ValueError('N22 false source claim or certificate status')
 must_false=('general_native_runtime_error_guarantee','full_joint_posterior_TV_certified','continuous_Beta_integration_certified','q2_ideal_vs_issued_Beta_node_error_composed','actor_identification_or_operational_permission')
 for k in must_false:
  if cert.get(k) is not False:raise ValueError('N22 false unsupported claim: '+k)
 if cert.get('first_live_W_mean_certified_under_frozen_model_and_issued_nodes') is not True or cert.get('source_issued_q2_W_nodes_only') is not True:
  raise ValueError('N22 false source-conditional W scope')
 if cert.get('N21_parent_release_sha256')!=N21_SHA or cert.get('original_separate_index_zip_sha256')!=INDEX_HASH or set(cert.get('cases',{}))!=set(CASES):
  raise ValueError('N22 parent/case identity mismatch')


def verify(root,indexed_zip,certificate):
 root=Path(root);indexed_zip=Path(indexed_zip);cert=json.loads(Path(certificate).read_bytes())
 validate_claim(cert)
 for key,expected in SHA_LOCK.items():
  if not (root/key).is_file() or sha((root/key).read_bytes())!=expected:
   raise ValueError('N22 independent inherited source identity failure '+key)
 if not indexed_zip.is_file() or sha(indexed_zip.read_bytes())!=INDEX_HASH:
  raise ValueError('N22 independent original indexed factor tape changed')
 n21=json.loads((root/'evidence/b017_n21/N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json').read_bytes())
 native=json.loads((root/'evidence/b017_n21/N21_ORIGINAL_D4_NATIVE_REPLAY.json').read_bytes())
 tr=json.loads((root/'evidence/b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json').read_bytes())
 em=json.loads((root/'evidence/b017_n20/N20_NATIVE_SELECTED_JANOSSY_CERTIFICATE.json').read_bytes())
 eps=Q(tr['conservative_complete_native_transition_l1_upper_exact'])
 delta=Q(em['global_emission_max_absolute_error_upper'])
 u=Q(1,2**53)
 independent_mass_bound=(eps+delta)*(2+eps+delta)+(2*u+u*u)*(1+eps)**2
 if independent_mass_bound!=Q(n21['source_unormalized_path_mass_delta_upper_exact']) or independent_mass_bound!=Q(cert['source_issued_q2_nonnegative_unnormalized_path_l1_error_upper_exact']):
  raise ValueError('N22 total unnormalized source error reused or miscomputed')
 scenarios={}
 for case in CASES:
  _,model,profile,epochs=admitted_case(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',case)
  scenarios[case]=(model,profile,epochs)
 ref_model,ref_profile,ref_epochs=scenarios[CASES[0]]
 first=transition_row(ref_model,None,2)
 if len(first)!=1058:raise ValueError('N22 first world source support changed')
 output={'schema':SCHEMA,'claim':'SOFT_ONLY','status':'PASS_SCOPED_ONLY','classification':'PRIVATE',
  'producer_imported':False,'independent_Fraction_source_ordinal_accumulation':True,
  'source_witness_tape_composition_only':True,
  'original_source_first_live_conditioning_preserved':True,
  'N19_N20_bounds_composed_once_not_reproved_from_first_principles':True,
  'general_joint_or_continuous_beta_proof':False,'total_path_records':0,'cases':{}}
 with zipfile.ZipFile(indexed_zip) as z:
  names=z.namelist()
  if len(names)!=len(set(names)) or z.testzip():raise ValueError('N22 indexed ZIP path/CRC failure')
  for name in names:
   if name.startswith('/') or '..' in Path(name).parts:raise ValueError('N22 unsafe indexed archive path')
  maps={};raws={};at={c:0 for c in CASES}
  for case in CASES:
   m=json.loads(z.read(PREFIX+case+'.indexed_q2_manifest.json'))
   raw=z.read(PREFIX+case+'.indexed_q2.bin')
   if len(raw)!=1153156*9 or len(m['rows'])!=1058 or m['arcs']!=1153156 or m['record_bytes']!=9 or m['scale_bits']!=1200 or sha(raw)!=m['data_sha256']:
    raise ValueError('N22 incomplete source index or changed binary')
   if m['model_sha256']!=n21['model_sha256'] or m['profile_sha256']!=n21['profile_sha256'] or m['observations_sha256']!=n21['cases'][case]['observation_sha256']:
    raise ValueError('N22 frozen source observation identity mismatch')
   maps[case]=m;raws[case]=raw
  accum={c:{'all':Q(),'alive':Q(),'N':[Q(),Q()], 'round_al':[], 'round_x':[], 'round_y':[], 'round_ev':[], 'records':0} for c in CASES}
  for ix,(old,source_initial) in enumerate(first):
   source_likelihood0=selected_epoch_likelihood(ref_model,old,ref_epochs[0],ref_profile,'A')
   rows=transition_row(ref_model,old,2)
   grouper={case:defaultdict(lambda:Q()) for case in CASES}
   float_branch={case:{'ev':[],'al':[],'x':[],'y':[]} for case in CASES}
   for case in CASES:
    m=maps[case]['rows'][ix]
    if m['start']!=at[case] or m['count']!=len(rows) or float.fromhex(m['p0_hex'])!=(source_initial*source_likelihood0):
     raise ValueError('N22 first-world probability or source row order mismatch')
   for j,(child,trj) in enumerate(rows):
    n=len(child[0][2]);group=int(any(len(v)==2 for v in child[0][3]));fld=child[0][0]
    expect=4*n+2*group+fld
    w=(child[0][2][0][2] if n else None)
    if w is not None and (len(w)!=2 or not all(type(s) is float and math.isfinite(s) and 0<s<1 for s in w)):
     raise ValueError('N22 invalid original source first-live ordinal/weight')
    for case in CASES:
     code,src_z=struct.unpack_from('<Bd',raws[case],(at[case]+j)*9)
     if code!=expect or not math.isfinite(src_z) or src_z<2**-1022:
      raise ValueError('N22 independent source path category/factor changed')
     grouper[case][w]+=Q(src_z)
     sub=float_branch[case]
     sub['ev'].append(src_z)
     sub['al'].append(src_z if n else 0.0)
     sub['x'].append(src_z*w[0] if n else 0.0)
     sub['y'].append(src_z*w[1] if n else 0.0)
   for case in CASES:
    acc=accum[case];p=Q(float.fromhex(maps[case]['rows'][ix]['p0_hex']))
    for w,subtotal in grouper[case].items():
     val=p*subtotal
     acc['all']+=val
     if w is not None:
      acc['alive']+=val
      acc['N'][0]+=val*Q(w[0]);acc['N'][1]+=val*Q(w[1])
    vals=float_branch[case];source_p=float(p)
    acc['round_ev'].append(source_p*math.fsum(vals['ev']))
    acc['round_al'].append(source_p*math.fsum(vals['al']))
    acc['round_x'].append(source_p*math.fsum(vals['x']))
    acc['round_y'].append(source_p*math.fsum(vals['y']))
    at[case]+=len(rows);acc['records']+=len(rows)
  for case in CASES:
   a=accum[case];man=maps[case];s=cert['cases'][case];frozen=native['cases'][case]['native']
   if a['records']!=1153156 or a['all']!=Q(int(man['normalizer_mass_scaled']),2**1200) or a['all']!=Q(s['exact_source_indexed_q2_evidence']):
    raise ValueError('N22 complete indexed rational normalization mismatch')
   if not a['alive']>independent_mass_bound or not 0<=a['N'][0]<=a['alive'] or not 0<=a['N'][1]<=a['alive']:
    raise ValueError('N22 invalid strict positive conditional first-live source denominator')
   if a['alive']!=Q(s['exact_positive_first_live_unnormalized_denominator']) or a['alive']-independent_mass_bound!=Q(s['strict_positive_first_live_denominator_lower']):
    raise ValueError('N22 certified first-live denominator floor false')
   if a['alive']/a['all']!=Q(n21['cases'][case]['marginals']['posterior_live_binary64']['indexed_q2_exact_probability']):
    raise ValueError('N22 original N21 count projection mismatch')
   native_alive=math.fsum(a['round_al']);replay_evidence=math.fsum(a['round_ev'])
   if replay_evidence.hex()!=frozen['joint_T2_event_density_binary64'].hex() or (native_alive/replay_evidence).hex()!=frozen['posterior_live_binary64'].hex():
    raise ValueError('N22 actual D4 row order/float evidence replay mismatch')
   reviews=[]
   for j,(name) in enumerate(('round_x','round_y')):
    source_mean=math.fsum(a[name])/native_alive
    if source_mean.hex()!=frozen['posterior_W_first_live_means_binary64'][j].hex():
     raise ValueError('N22 original D4 first-live float not bit-identical')
    exact=a['N'][j]/a['alive'];reduction=abs(Q(source_mean)-exact)
    perturb=2*independent_mass_bound/(a['alive']-independent_mass_bound);bound=reduction+perturb
    given=s['posterior_W_first_live_means_issued_q2'][j]
    if given['source_native_D4_first_live_W_hex']!=source_mean.hex() or Q(given['exact_indexed_q2_first_live_W_mean'])!=exact or Q(given['exact_original_D4_vs_indexed_reduction_error'])!=reduction or Q(given['issued_W_q2_exact_real_ratio_perturbation_upper'])!=perturb or Q(given['native_D4_to_exact_real_issued_W_q2_bound'])!=bound:
     raise ValueError('N22 independent exact W ratio or numeric error upper mismatch')
    if bound>=Q(1,10**6):raise ValueError('N22 scoped bound precision beyond permitted target')
    reviews.append({'axis':j,'native_D4_first_live_hex':source_mean.hex(),'certified_exact_issued_W_mean':str(exact),
      'exact_D4_to_indexed_mean_abs_error':str(reduction),
      'source_issued_q2_W_mean_perturbation_upper':str(perturb),
      'total_N22_error_upper':str(bound),'total_N22_error_upper_display':float(bound)})
   output['cases'][case]={'complete_indexed_arcs':a['records'],
    'actual_original_D4_binary64_nested_replay':True,
    'first_live_positive_denominator':str(a['alive']),
    'source_native_float_reduction_exact_rational_crosscheck':True,
    'two_means':reviews,
    'max_error_bound_display':max(x['total_N22_error_upper_display'] for x in reviews)}
   output['total_path_records']+=a['records']
 if output['total_path_records']!=2306312:raise ValueError('N22 source tape not fully enumerated')
 return output

if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--indexed-archive',required=True);a.add_argument('--certificate',required=True);a.add_argument('--out',required=True);opts=a.parse_args()
 r=verify(opts.root,opts.indexed_archive,opts.certificate)
 Path(opts.out).write_bytes(can(r));print('N22 independent scoped rational audit',r['total_path_records'],flush=True)
