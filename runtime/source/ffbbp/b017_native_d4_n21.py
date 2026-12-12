"""N21 source-conditional original-D4 event-marginal numerical error transport.

Full finite q2 indexed path support; genuine original D4 binary64 outputs;
indexed source-issued factors from immutable Build 3I-3; rigorously inherited
N19 raw transition L1 and N20 absolute Janossy error; source-issued W only.
No continuous Beta W error, group/field joint TV or first-live W-mean theorem.
"""
from __future__ import annotations
import hashlib,json,math,struct,sys,zipfile
from fractions import Fraction as F
from pathlib import Path
from .common import Refusal
from .b017_build3_source_bounds import MODEL, PROFILE, PROTOCOL_SHA, CASE_SHAS

SCHEMA='FFBBP_B017_N21_ORIGINAL_D4_Q2_NATIVE_EVENT_MARGINAL_CERT_V1'
ZIP3_SHA='df887a81008c3b8620d1a656e70670e3058ec7fcad4aac48169863d0b68204e5'
N20_PARENT_SHA='2c73734e76152ab3dd8eb6dfd3032299c6532e68d7fb759cf433c73878f31509'
LOCK={
 'ffbbp/e7_e3g_d4_two_epoch_reference.py':'5452c34166ef6102c51886826ec8342758412e6dbca59c069b281d0902bd9b19',
 'evidence/b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json':'480d7ea913bb98fee4eec339d8ea7a4a0652af6b4e938e5f1e4f1543a3cc91ec',
 'evidence/b017_n20/N20_NATIVE_SELECTED_JANOSSY_CERTIFICATE.json':'e08b5b2c12d7874ffbcf1f7cad1dc1b1084f17d026c5e7e30cbc02b1c3eb3d90',
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':PROTOCOL_SHA,
}
EVENTS={
 'posterior_live_binary64':lambda j:j//4>0,
 'posterior_two_binary64':lambda j:j//4==2,
 'posterior_grouped_binary64':lambda j:(j//2)%2==1,
 'posterior_field1_binary64':lambda j:j%2==1,
}
U=F(1,2**53)

def canonical(d):
 return (json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def preflight(root,indexed_zip):
 root=Path(root);indexed_zip=Path(indexed_zip)
 for p,h in LOCK.items():
  if not (root/p).is_file() or sha(root/p)!=h:raise Refusal('N21 inherited mathematical source drift: '+p)
 if sha(indexed_zip)!=ZIP3_SHA:raise Refusal('N21 source-index archive SHA changed')
 t=json.loads((root/'evidence/b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json').read_bytes())
 v=json.loads((root/'evidence/b017_n20/N20_NATIVE_SELECTED_JANOSSY_CERTIFICATE.json').read_bytes())
 if t.get('status')!='PASS_SCOPED_ONLY' or v.get('status')!='PASS_SCOPED_ONLY':
  raise Refusal('N21 missing inherited independent-scoped parent result')
 if t.get('model_sha256')!=MODEL or v.get('model_sha256')!=MODEL or t.get('profile_sha256')!=PROFILE or v.get('profile_sha256')!=PROFILE:
  raise Refusal('N21 model/profile source identity drift')
 e=F(t['conservative_complete_native_transition_l1_upper_exact'])
 d=F(v['global_emission_max_absolute_error_upper'])
 if not F(0)<e<F(1,10**11) or not F(0)<d<F(1,10**13):
  raise Refusal('N21 invalid N19/N20 inherited bounds')
 for entry in v['positive_case_emission_records']:
  if not F(0)<F(entry['exact_real_likelihood_upper_max'])<1 or not 0<float.fromhex(entry['source_emission_float_max'])<1:
   raise Refusal('N21 source emission requires finite upper <=1')
 delta=(e+d)*(2+e+d)+(2*U+U*U)*(1+e)**2
 return t,v,e,d,delta

def indexed_records(z,case):
 root='FFBBP_B017_BUILD3I3_EXPLICIT_INDEX_2026-10-24/SOURCE/evidence/b017_build3i3_indexed_q2/'
 mp=root+case+'.indexed_q2_manifest.json'
 data=json.loads(z.read(mp));filename=root+case+'.indexed_q2.bin'
 raw=z.read(filename)
 if hashlib.sha256(raw).hexdigest()!=data['data_sha256']:
  raise Refusal('N21 indexed binary SHA differs from original manifest')
 if data['case_id']!=case or data['arcs']!=1153156 or data['first_worlds']!=1058 or data['record_bytes']!=9 or data['scale_bits']!=1200:
  raise Refusal('N21 index manifest incomplete/wrong extent')
 if data['model_sha256']!=MODEL or data['profile_sha256']!=PROFILE or data['protocol_sha256']!=PROTOCOL_SHA or data['observations_sha256']!=CASE_SHAS[case]:
  raise Refusal('N21 indexed model/case SHA mismatch')
 if len(raw)!=1153156*9 or len(data['rows'])!=1058:raise Refusal('N21 indexed path count wrong')
 return data,raw

def exact_index(data,raw):
 """Separate exact-int reconstruction on original 2^-1200 rational lattice."""
 scale=data['scale_bits'];tot=[0]*12;off=0;lower=math.inf;row_nelems=[]
 for idx,row in enumerate(data['rows']):
  if row['start']!=off//9 or type(row['count']) is not int or not 1<=row['count']<=1090:
   raise Refusal('N21 indexed parent child offsets inconsistent')
  parent=float.fromhex(row['p0_hex'])
  if not math.isfinite(parent) or not parent>=2.0**-1022:
   raise Refusal('N21 indexed parent weight not positive finite normal')
  if parent<2.0**-1022:raise Refusal('N21 source parent multiply underflow')
  numer,denom=parent.as_integer_ratio();pex=denom.bit_length()-1
  row_nelems.append(row['count'])
  for _ in range(row['count']):
   category,z=struct.unpack_from('<Bd',raw,off);off+=9
   if category>11 or not math.isfinite(z) or not (z>=2.0**-1022):
    raise Refusal('N21 child rounded factor not finite normal positive')
   zn,zd=z.as_integer_ratio();zexp=zd.bit_length()-1
   shift=scale-pex-zexp
   if shift<0:raise Refusal('N21 dyadic lattice insufficient for true factors')
   tot[category]+=(numer*zn)<<shift
   lower=min(lower,z,parent)
 if off!=len(raw) or sum(row_nelems)!=data['arcs']:
  raise Refusal('N21 indexed path exhausted incorrectly')
 if [str(v) for v in tot]!=data['implicit_joint_mass_scaled'] or sum(tot)!=int(data['normalizer_mass_scaled']):
  raise Refusal('N21 original indexed exact mass or categories changed')
 return tot,lower

def make(root,indexed_zip,native_path):
 t,v,e,d,delta=preflight(root,indexed_zip)
 baseline=json.loads(Path(native_path).read_bytes())
 expected_source=LOCK['ffbbp/e7_e3g_d4_two_epoch_reference.py']
 if baseline.get('source_sha256')!=expected_source or set(baseline.get('cases',{}))!=set(CASE_SHAS):
  raise Refusal('N21 original executable native audit missing')
 result={'schema':SCHEMA,'claim':'SOFT_ONLY','classification':'PRIVATE','status':'PASS_SCOPED_ONLY',
  'parent_N20_zip_sha256':N20_PARENT_SHA,'independent_indexed_build3i3_zip_sha256':ZIP3_SHA,
  'd4_source_sha256':expected_source,'model_sha256':MODEL,'profile_sha256':PROFILE,
  'protocol_sha256':PROTOCOL_SHA,'N19_raw_transition_l1_upper_exact':str(e),
  'N20_absolute_emission_upper_exact':str(d),'binary64_nearest_u_exact':str(U),
  'source_unormalized_path_mass_delta_upper_exact':str(delta),
  'native_runtime_replay_environment':{'python':baseline.get('python'),'platform':baseline.get('platform')},
  'numerically_bounded_marginals':['live','count_two','paired_group','field1'],
  'first_live_W_mean_certified':False,'full_joint_trajectory_group_field_TV_certified':False,
  'continuous_Beta_integration_certified':False,'source_independent_scientific_calibration':False,
  'native_fsum_guarantee_outside_exact_frozen_cases':False,'cases':{}}
 with zipfile.ZipFile(indexed_zip) as z:
  members=z.infolist();names=[x.filename for x in members]
  if len(names)!=len(set(names)) or z.testzip():raise Refusal('N21 index archive CRC/duplicate failure')
  for f in members:
   if f.is_dir():continue
   if f.filename.startswith('/') or '..' in Path(f.filename).parts or f.create_system==3 and (f.external_attr>>16)&0o170000==0o120000:
    raise Refusal('N21 illegal source archive member')
  for case in CASE_SHAS:
   data,raw=indexed_records(z,case)
   masses,minimum=exact_index(data,raw)
   denominator=sum(masses);Z=F(denominator,1<<1200)
   if not Z>delta:raise Refusal('N21 posterior denominator lower nonpositive')
   entry=baseline['cases'][case];native=entry['native']
   if native.get('model_sha256')!=MODEL or native.get('observations_sha256')!=CASE_SHAS[case] or native.get('q')!=2 or native.get('full_transition_arcs')!=data['arcs'] or native.get('first_world_count')!=data['first_worlds']:
    raise Refusal('N21 native original D4 scenario/output incompatible')
   if native.get('schema')!='FFBBP_E7_E3G_D4_TWO_EPOCH_STREAMED_Q1_Q2_RESEARCH_V1' or native.get('decision')!='ABSTAIN_NUMERIC_ONLY_NOT_CERTIFIED':
    raise Refusal('N21 D4 original admission changed')
   if native['joint_T2_event_density_binary64'].hex()!=data['d4_source_emitted_evidence_hex']:
    raise Refusal('N21 original D4 source float evidence differs from indexed original')
   if entry['float_hex'].get('joint_T2_event_density_binary64')!=native['joint_T2_event_density_binary64'].hex():raise Refusal('N21 native evidence float tampered')
   marginals={};worst=F()
   for key,indicator in EVENTS.items():
    n=sum(amount for category,amount in enumerate(masses) if indicator(category))
    p=F(n,denominator);y=native.get(key)
    if type(y) is not float or not math.isfinite(y) or y<0 or y>1 or entry['float_hex'].get(key)!=y.hex():
     raise Refusal('N21 source-native posterior event field invalid')
    reduction=abs(F(y)-p)
    transfer=2*delta/(Z-delta)
    bound=reduction+transfer
    if not bound<F(1,10**6):raise Refusal('N21 source-bound target precision ceiling refused')
    worst=max(worst,bound)
    marginals[key]={'original_native_hex':y.hex(),'indexed_q2_exact_probability':str(p),
      'exact_absolute_source_D4_vs_indexed_rounding_error':str(reduction),
      'source_q2_exact_real_error_upper':str(transfer),
      'native_to_exact_real_issued_W_q2_upper':str(bound),
      'native_to_exact_real_issued_W_q2_upper_display':float(bound)}
   result['cases'][case]={'observation_sha256':CASE_SHAS[case],
    'initial_worlds':1058,'second_step_arcs':1153156,
    'indexed_source_binary_sha256':data['data_sha256'],
    'source_issued_rounded_product_counting_measure_lattice_bits':1200,
    'minimum_source_issued_rounded_parent_or_child_factor':minimum.hex(),
    'exact_indexed_positive_evidence':str(Z),
    'exact_indexed_positive_evidence_display':float(Z),
    'original_D4_binary64_evidence_hex':native['joint_T2_event_density_binary64'].hex(),
    'evidence_binary64_absolute_vs_indexed':str(abs(F(native['joint_T2_event_density_binary64'])-Z)),
    'real_source_comparator_strict_positive_evidence_floor':str(Z-delta),
    'raw_source_to_ideal_mass_max_delta':str(delta),
    'worst_reported_4_marginal_error_bound':str(worst),
    'worst_reported_4_marginal_error_bound_display':float(worst),
    'original_native_raw_T2_row_mass_discrepancy':native['max_source_numeric_transition_row_mass_discrepancy'],
    'marginals':marginals}
 return result
