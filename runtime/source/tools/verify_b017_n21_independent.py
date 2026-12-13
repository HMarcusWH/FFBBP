"""N21 independent exact-Fraction 2,306,312-record review. Stdlib only.

No imports of N21 producer, Build3I3 exporter or legacy D4. This checker
reads the frozen original Build3I3 9-byte source-factor tape and independently
reconstructs each source-rounded positive indexed law via Fraction arithmetic.
"""
from __future__ import annotations
import argparse,hashlib,json,math,struct,sys,zipfile
from fractions import Fraction as Q
from pathlib import Path

SCHEMA='FFBBP_B017_N21_INDEPENDENT_DYADIC_PARENTS_AND_NORM_REVIEW_V1'
ARCHIVE_SHA='df887a81008c3b8620d1a656e70670e3058ec7fcad4aac48169863d0b68204e5'
PARENT_HASHES={
 'ffbbp/e7_e3g_d4_two_epoch_reference.py':'5452c34166ef6102c51886826ec8342758412e6dbca59c069b281d0902bd9b19',
 'evidence/b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json':'480d7ea913bb98fee4eec339d8ea7a4a0652af6b4e938e5f1e4f1543a3cc91ec',
 'evidence/b017_n20/N20_NATIVE_SELECTED_JANOSSY_CERTIFICATE.json':'e08b5b2c12d7874ffbcf1f7cad1dc1b1084f17d026c5e7e30cbc02b1c3eb3d90',
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':'fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0',
}
OBS={'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a',
 'C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161'}
MOD='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PRO='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'

def h(b):return hashlib.sha256(b).hexdigest()
def can(d):return (json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()

def independent_review(root,archive,certificate):
 root=Path(root);archive=Path(archive)
 for k,v in PARENT_HASHES.items():
  if not (root/k).is_file() or h((root/k).read_bytes())!=v:raise ValueError('N21 independent parent source changed: '+k)
 if h(archive.read_bytes())!=ARCHIVE_SHA:raise ValueError('N21 original external independent-index ZIP changed')
 a=json.loads((root/'evidence/b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json').read_text())
 b=json.loads((root/'evidence/b017_n20/N20_NATIVE_SELECTED_JANOSSY_CERTIFICATE.json').read_text())
 cert=json.loads(Path(certificate).read_bytes())
 if cert.get('schema')!='FFBBP_B017_N21_ORIGINAL_D4_Q2_NATIVE_EVENT_MARGINAL_CERT_V1' or cert.get('status')!='PASS_SCOPED_ONLY' or cert.get('claim')!='SOFT_ONLY' or cert.get('classification')!='PRIVATE':
  raise ValueError('N21 unsupported proof/claim status')
 for key in ('first_live_W_mean_certified','full_joint_trajectory_group_field_TV_certified','continuous_Beta_integration_certified','source_independent_scientific_calibration','native_fsum_guarantee_outside_exact_frozen_cases'):
  if cert.get(key) is not False:raise ValueError('N21 false unsupported claim promotion '+key)
 u=Q(1,2**53);ke=Q(a['conservative_complete_native_transition_l1_upper_exact']);se=Q(b['global_emission_max_absolute_error_upper'])
 if cert['N19_raw_transition_l1_upper_exact']!=str(ke) or cert['N20_absolute_emission_upper_exact']!=str(se) or Q(cert['binary64_nearest_u_exact'])!=u:
  raise ValueError('N21 source bound substitution')
 # Four-stage L1/absolute-likelihood telescoping, plus two independently
 # correctly-rounded NORMAL binary64 products b=fl(p*l0), z=fl(k*l1).
 bound=ke*(1+ke)+se*(1+ke)+ke*(1+se)+se*(1+se)+(2*u+u*u)*(1+ke)**2
 if bound!=Q(cert['source_unormalized_path_mass_delta_upper_exact']) or not 0<bound<Q(1,10**10):raise ValueError('N21 error budget algebra invalid')
 result={'schema':SCHEMA,'status':'PASS_SCOPED_ONLY','claim':'SOFT_ONLY','classification':'PRIVATE',
  'scope':'ORIGINAL_D4_4_EVENT_MARGINALS_ISSUED_Q2_W_ONLY',
  'negative_claim_promotion_refused':True,'source_emission_and_group_error_counts_once':True,
  'N19_N20_parent_certificates_pinned_not_reproved_from_first_principles':True,
  'indexed_law_recomputed_as_exact_fractions_not_N21_integer_lattice':True,
  'case_reviews':{},'total_independent_indexed_branch_records':0}
 with zipfile.ZipFile(archive) as z:
  names=z.namelist()
  if len(names)!=len(set(names)) or z.testzip():raise ValueError('N21 original index archive unsafe/CRC error')
  for name in names:
   if name.startswith('/') or '..' in Path(name).parts:raise ValueError('unsafe original zip path')
  prefix='FFBBP_B017_BUILD3I3_EXPLICIT_INDEX_2026-10-24/SOURCE/evidence/b017_build3i3_indexed_q2/'
  for case in OBS:
   manifest=json.loads(z.read(prefix+case+'.indexed_q2_manifest.json'))
   tape=z.read(prefix+case+'.indexed_q2.bin')
   if manifest['case_id']!=case or manifest['model_sha256']!=MOD or manifest['profile_sha256']!=PRO or manifest['observations_sha256']!=OBS[case] or manifest['record_bytes']!=9 or manifest['scale_bits']!=1200:
    raise ValueError('source-index observation measure mismatch')
   if len(manifest['rows'])!=1058 or manifest['arcs']!=1153156 or len(tape)!=1153156*9 or h(tape)!=manifest['data_sha256']:
    raise ValueError('source-index path count/byte identity mismatch')
   sums=[Q() for _ in range(12)];at=0;minpositive=None
   for parent in manifest['rows']:
    if parent['start']!=at//9:raise ValueError('N21 source parent index offset changed')
    p=Q(float.fromhex(parent['p0_hex']))
    if p<Q.from_float(2**-1022):raise ValueError('N21 normal parent multiplier premise')
    for j in range(parent['count']):
     cat,zf=struct.unpack_from('<Bd',tape,at);at+=9
     if cat>=12 or not math.isfinite(zf) or zf<2**-1022:raise ValueError('N21 normal child multiplier premise')
     sums[cat]+=p*Q(zf)
     if minpositive is None or zf<minpositive:minpositive=zf
   if at!=len(tape):raise ValueError('N21 not all original indexed arcs independently checked')
   denom=sum(sums,Q())
   if denom<=bound:raise ValueError('N21 posterior positive evidence floor failed')
   exact_ints=[Q(int(k),2**1200) for k in manifest['implicit_joint_mass_scaled']]
   if sums!=exact_ints or denom!=Q(int(manifest['normalizer_mass_scaled']),2**1200):
    raise ValueError('N21 independent fraction source-index masses differ')
   if Q(cert['cases'][case]['exact_indexed_positive_evidence'])!=denom or Q(cert['cases'][case]['real_source_comparator_strict_positive_evidence_floor'])!=denom-bound:
    raise ValueError('N21 denominator/evidence tampered')
   if cert['cases'][case]['original_D4_binary64_evidence_hex']!=manifest['d4_source_emitted_evidence_hex']:
    raise ValueError('N21 D4 output did not match immutable source indexed evidence')
   classifications={
    'posterior_live_binary64':lambda j:j//4>0,
    'posterior_two_binary64':lambda j:j//4==2,
    'posterior_grouped_binary64':lambda j:(j//2)%2==1,
    'posterior_field1_binary64':lambda j:j%2==1,
   }
   maxbound=Q(); reductions=[];by=[]
   for k,yes in classifications.items():
    entry=cert['cases'][case]['marginals'][k]
    p=sum((v for j,v in enumerate(sums) if yes(j)),Q())/denom
    old=Q(float.fromhex(entry['original_native_hex']))
    difference=abs(old-p)
    if Q(entry['indexed_q2_exact_probability'])!=p or Q(entry['exact_absolute_source_D4_vs_indexed_rounding_error'])!=difference:
     raise ValueError('N21 direct actual-D4-vs-indexed exact rational mismatch')
    # Independent ratio perturbation: for numerator n and total Z both
    # perturbed by <= bound, |(n+dn)/(Z+dZ)-n/Z| <= 2bound/(Z-bound).
    ratio=2*bound/(denom-bound); total=ratio+difference
    if Q(entry['source_q2_exact_real_error_upper'])!=ratio or Q(entry['native_to_exact_real_issued_W_q2_upper'])!=total:
     raise ValueError('N21 claimed native-to-math posterior bound invalid')
    if total>=Q(1,10**6):raise ValueError('N21 unsupported posterior error precision')
    maxbound=max(maxbound,total);reductions.append(float(difference));by.append(k)
   if Q(cert['cases'][case]['worst_reported_4_marginal_error_bound'])!=maxbound:raise ValueError('N21 false global event-margin bound')
   result['case_reviews'][case]={'indexed_probabilities_normalized_exactly':True,
    'all_indexed_arcs':manifest['arcs'],'denominator_positive_exact':True,
    'source_native_first_evidence_hex':manifest['d4_source_emitted_evidence_hex'],
    'native_to_ideal_issued_W_q2_worst_error_upper':str(maxbound),
    'native_to_ideal_issued_W_q2_worst_error_upper_display':float(maxbound),
    'worst_native_to_exact_indexed_4_marginal_abs_difference':max(reductions)}
   result['total_independent_indexed_branch_records']+=manifest['arcs']
 if result['total_independent_indexed_branch_records']!=2306312:raise ValueError('N21 wrong source enumeration')
 return result

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--indexed-archive',required=True);ap.add_argument('--certificate',required=True);ap.add_argument('--out',required=True)
 a=ap.parse_args();out=independent_review(a.root,a.indexed_archive,a.certificate)
 Path(a.out).write_bytes(can(out));print(json.dumps({'status':out['status'],'cases':list(out['case_reviews']),'records':out['total_independent_indexed_branch_records']}))
