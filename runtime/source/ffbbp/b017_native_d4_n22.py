"""N22: frozen original D4 first-live W means vs source-issued q2 indexed law.

Add-only. Independently pinned Build3I-3 factor tape supplies fl(T2_transition * T2_observation),
while the original source reconstructs the ordinal-specific FIRST EXISTING entity's W.
No hard ID claims, no W-continuum error, no unbounded runtime guarantee.
"""
from __future__ import annotations
import hashlib,json,math,struct,zipfile
from fractions import Fraction as F
from pathlib import Path
from .common import Refusal
from .b017_build3_source_bounds import CASE_SHAS,MODEL,PROFILE,PROTOCOL_SHA,admitted_case
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_selected_gaussian import selected_epoch_likelihood

SCHEMA='FFBBP_B017_N22_ORIGINAL_D4_FIRST_LIVE_W_MEANS_ISSUED_Q2_V1'
INDEX_SHA='df887a81008c3b8620d1a656e70670e3058ec7fcad4aac48169863d0b68204e5'
N21_PARENT_SHA='f0303b3f2cdfff1c75c116855d46677e81069daf761619fbc8ec76f8c3a09a8b'
LOCK={
 'ffbbp/e7_e3g_d4_two_epoch_reference.py':'5452c34166ef6102c51886826ec8342758412e6dbca59c069b281d0902bd9b19',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'ffbbp/e7_e3g_selected_gaussian.py':'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601',
 'ffbbp/b017_build3_source_bounds.py':'3a2985f8713edb2c35b45a019cc0192cb0ee3eca47b9f9cccb15560965a4858e',
 'evidence/b017_n21/N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json':'2fc1564d47dd279bfed4888c5a47cb4624092a1d53ee7260084ae6359ac16080',
 'evidence/b017_n21/N21_ORIGINAL_D4_NATIVE_REPLAY.json':'b280cd353f561faaf48cce26d6dec10883d622fa923450eb960c2263f43d37e8',
 'evidence/b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json':'480d7ea913bb98fee4eec339d8ea7a4a0652af6b4e938e5f1e4f1543a3cc91ec',
 'evidence/b017_n20/N20_NATIVE_SELECTED_JANOSSY_CERTIFICATE.json':'e08b5b2c12d7874ffbcf1f7cad1dc1b1084f17d026c5e7e30cbc02b1c3eb3d90',
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':PROTOCOL_SHA,
}
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
PREFIX='FFBBP_B017_BUILD3I3_EXPLICIT_INDEX_2026-10-24/SOURCE/evidence/b017_build3i3_indexed_q2/'
SCALE=1200;WSHIFT=64

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(obj):return (json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')
def preflight(root,indexed_zip):
 root=Path(root);indexed_zip=Path(indexed_zip)
 for path,expected in LOCK.items():
  if not (root/path).is_file() or digest(root/path)!=expected:raise Refusal('N22 frozen inherited source drift: '+path)
 if not indexed_zip.is_file() or digest(indexed_zip)!=INDEX_SHA:raise Refusal('N22 original indexed ZIP SHA mismatch')
 prev=json.loads((root/'evidence/b017_n21/N21_NATIVE_D4_Q2_EVENT_CERTIFICATE.json').read_bytes())
 native=json.loads((root/'evidence/b017_n21/N21_ORIGINAL_D4_NATIVE_REPLAY.json').read_bytes())
 if prev['status']!='PASS_SCOPED_ONLY' or prev['model_sha256']!=MODEL or prev['profile_sha256']!=PROFILE or prev['protocol_sha256']!=PROTOCOL_SHA or prev['first_live_W_mean_certified'] is not False:
  raise Refusal('N22 inherited N21 scoped certificate not admitted')
 if native['source_sha256']!=LOCK['ffbbp/e7_e3g_d4_two_epoch_reference.py'] or set(native['cases'])!=set(CASES):
  raise Refusal('N22 original D4 native data source mismatch')
 delta=F(prev['source_unormalized_path_mass_delta_upper_exact'])
 if not 0<delta<F(1,10**10):raise Refusal('N22 invalid inherited N19/N20 mass error budget')
 return prev,native,delta

def indexed(z,case):
 man=json.loads(z.read(PREFIX+case+'.indexed_q2_manifest.json'))
 raw=z.read(PREFIX+case+'.indexed_q2.bin')
 if man['case_id']!=case or man['model_sha256']!=MODEL or man['profile_sha256']!=PROFILE or man['observations_sha256']!=CASE_SHAS[case] or man['protocol_sha256']!=PROTOCOL_SHA or man['record_bytes']!=9 or man['scale_bits']!=SCALE or man['arcs']!=1153156 or man['first_worlds']!=1058:
  raise Refusal('N22 frozen q2 indexed model/measure mismatch')
 if len(raw)!=1153156*9 or len(man['rows'])!=1058 or hashlib.sha256(raw).hexdigest()!=man['data_sha256']:
  raise Refusal('N22 original factor-tape integrity failure')
 return man,raw

def _integer_weight(v):
 if not isinstance(v,float) or not math.isfinite(v) or not 0<v<1:raise Refusal('N22 source beta W must be binary64 strictly interior')
 numer,denom=v.as_integer_ratio();exp=denom.bit_length()-1
 if exp>WSHIFT:raise Refusal('N22 source W exceeds dyadic numerator lattice')
 return numer<<(WSHIFT-exp)

def _factor_integer(p,z):
 pn,pd=p.as_integer_ratio();zn,zd=z.as_integer_ratio()
 e=(pd.bit_length()-1)+(zd.bit_length()-1)
 if e>SCALE:raise Refusal('N22 source factor exceeds exact dyadic mass lattice')
 return (pn*zn)<<(SCALE-e)

def make(root,indexed_zip):
 """One ORIGINAL source transition enumeration, two sealed source-OBS factor tapes.

 N21 supplies native output and the exact non-double-counted N19/N20 mass L1 budget.
 The W numerator is reformed in true source ordinal order; no hard-state labels.
 """
 root=Path(root); prev,native,delta=preflight(root,indexed_zip)
 protocol=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 worlds={};profiles={};epochs={}
 for case in CASES:
  _,worlds[case],profiles[case],epochs[case]=admitted_case(protocol,case)
 first=transition_row(worlds[CASES[0]],None,2)
 if len(first)!=1058:raise Refusal('N22 frozen first-world cardinality mismatch')
 result={'schema':SCHEMA,'status':'PASS_SCOPED_ONLY','claim':'SOFT_ONLY','classification':'PRIVATE',
  'N21_parent_release_sha256':N21_PARENT_SHA,'original_separate_index_zip_sha256':INDEX_SHA,
  'original_D4_source_sha256':LOCK['ffbbp/e7_e3g_d4_two_epoch_reference.py'],
  'model_sha256':MODEL,'profile_sha256':PROFILE,'protocol_sha256':PROTOCOL_SHA,
  'original_D4_estimand':'posterior_W_first_live_means_binary64, first entity ordinal conditioned on >=1 live',
  'source_issued_q2_W_nodes_only':True,
  'source_issued_q2_nonnegative_unnormalized_path_l1_error_upper_exact':str(delta),
  'first_live_W_mean_certified_under_frozen_model_and_issued_nodes':True,
  'general_native_runtime_error_guarantee':False,'full_joint_posterior_TV_certified':False,
  'continuous_Beta_integration_certified':False,'q2_ideal_vs_issued_Beta_node_error_composed':False,
  'actor_identification_or_operational_permission':False,'cases':{}}
 with zipfile.ZipFile(indexed_zip,'r') as z:
  names=z.namelist()
  if len(names)!=len(set(names)) or z.testzip():raise Refusal('N22 source indexed ZIP structural/CRC failure')
  manifests={};tapes={}
  for case in CASES:manifests[case],tapes[case]=indexed(z,case)
  # Each frozen case has identical source population/grid, but distinct observation measures.
  for i,(old,prior) in enumerate(first):
   l0=selected_epoch_likelihood(worlds[CASES[0]],old,epochs[CASES[0]][0],profiles[CASES[0]],'A')
   if prior*l0!=float.fromhex(manifests[CASES[0]]['rows'][i]['p0_hex']):
    raise Refusal('N22 first source factor did not match indexed original')
  accum={case:{'all':0,'alive':0,'W0':0,'W1':0,'outer_alive':[],'outer_W0':[],'outer_W1':[],'outer_evidence':[],
         'categories':[0]*12,'indexed':0,'min_source_float_normal':float('inf')} for case in CASES}
  for i,(old,prior) in enumerate(first):
   row=transition_row(worlds[CASES[0]],old,2)
   begins=[];p={}
   for case in CASES:
    meta=manifests[case]['rows'][i]
    if meta['start']!=accum[case]['indexed'] or meta['count']!=len(row):
     raise Refusal('N22 original path ordinal structure changed')
    p[case]=float.fromhex(meta['p0_hex'])
    if not math.isfinite(p[case]) or p[case]<2**-1022:raise Refusal('N22 source parent float not normal positive')
    begins.append({'ev':[],'alive':[],'W0':[],'W1':[]})
   for j,(state,tr) in enumerate(row):
    n=len(state[0][2]);g=int(any(len(group)==2 for group in state[0][3]));f=state[0][0]
    category=4*n+2*g+f
    if not 0<=category<12:raise Refusal('N22 illegal source category')
    if n:
     selected=state[0][2][0]  # FIRST ordinal among extant IDs, not a global W value
     w0,w1=selected[2]
     bw0,bw1=_integer_weight(w0),_integer_weight(w1)
    for k,case in enumerate(CASES):
     offset=(accum[case]['indexed']+j)*9
     cat,zf=struct.unpack_from('<Bd',tapes[case],offset)
     if cat!=category:raise Refusal('N22 frozen source physical ordinal/category mismatch')
     if not math.isfinite(zf) or zf<2**-1022:
      raise Refusal('N22 source child product outside normal-positive float assumption')
     mass=_factor_integer(p[case],zf)
     acc=accum[case];acc['all']+=mass;acc['categories'][category]+=mass
     acc['min_source_float_normal']=min(acc['min_source_float_normal'],zf)
     starts=begins[k];starts['ev'].append(zf)
     if n:
      acc['alive']+=mass;acc['W0']+=mass*bw0;acc['W1']+=mass*bw1
      starts['alive'].append(zf);starts['W0'].append(zf*w0);starts['W1'].append(zf*w1)
     else:
      starts['alive'].append(0.0);starts['W0'].append(0.0);starts['W1'].append(0.0)
   for k,case in enumerate(CASES):
    acc=accum[case]; acc['indexed']+=len(row); sub=begins[k]
    acc['outer_evidence'].append(p[case]*math.fsum(sub['ev']))
    acc['outer_alive'].append(p[case]*math.fsum(sub['alive']))
    acc['outer_W0'].append(p[case]*math.fsum(sub['W0']))
    acc['outer_W1'].append(p[case]*math.fsum(sub['W1']))
  for case in CASES:
   acc=accum[case];man=manifests[case];old=native['cases'][case]
   if acc['indexed']!=1153156 or [str(a) for a in acc['categories']]!=man['implicit_joint_mass_scaled'] or acc['all']!=int(man['normalizer_mass_scaled']):
    raise Refusal('N22 exact indexed mass not equal immutable 12-category proof')
   A=F(acc['alive'],1<<SCALE);Z=F(acc['all'],1<<SCALE)
   if not A>delta or not Z>A or not A>0 or not acc['W0']<=acc['alive']<<WSHIFT or not acc['W1']<=acc['alive']<<WSHIFT:
    raise Refusal('N22 first-live normalization/positivity or bounded-W premise failed')
   if A/Z!=F(prev['cases'][case]['marginals']['posterior_live_binary64']['indexed_q2_exact_probability']):
    raise Refusal('N22 conditional mean alive denominator disagrees with N21')
   D=math.fsum(acc['outer_alive']);original=old['native']
   if not math.isfinite(D) or D<=0:
    raise Refusal('N22 invalid D4 first-live source denominator')
   if math.fsum(acc['outer_evidence']).hex()!=original['joint_T2_event_density_binary64'].hex():
    raise Refusal('N22 actual D4 nested evidence fsum did not replay')
   if (D/math.fsum(acc['outer_evidence'])).hex()!=original['posterior_live_binary64'].hex():
    raise Refusal('N22 actual D4 nested live numerator did not replay')
   original_means=original['posterior_W_first_live_means_binary64'];means=[]
   for j in range(2):
    numer=math.fsum(acc['outer_W0' if j==0 else 'outer_W1']);replay=numer/D
    if not isinstance(original_means[j],float) or replay.hex()!=original_means[j].hex() or replay.hex()!=old['W_hex'][j]:
     raise Refusal('N22 original D4 first-live W computation failed exact hexadecimal replay')
    exact=F(acc['W0' if j==0 else 'W1'],1<<(SCALE+WSHIFT))/A
    reduction=abs(F(replay)-exact);transfer=2*delta/(A-delta);limit=reduction+transfer
    if not 0<=reduction<F(1,10**12) or not 0<limit<F(1,10**6):
     raise Refusal('N22 unsupported first-live native-mean numerical bound')
    means.append({'axis':j,'source_native_D4_first_live_W_hex':replay.hex(),
       'source_original_binary64_weighted_numerator_hex':numer.hex(),
       'exact_indexed_q2_first_live_W_mean':str(exact),
       'exact_original_D4_vs_indexed_reduction_error':str(reduction),
       'issued_W_q2_exact_real_ratio_perturbation_upper':str(transfer),
       'native_D4_to_exact_real_issued_W_q2_bound':str(limit),
       'native_D4_to_exact_real_issued_W_q2_bound_display':float(limit)})
   result['cases'][case]={'observation_sha256':CASE_SHAS[case],
    'original_index_tape_sha256':man['data_sha256'],'first_worlds':len(first),'complete_second_step_arcs':acc['indexed'],
    'source_w_node_ordinal_binding':'index_of_first_sorted_existing_B017_entity_in_terminal_world',
    'exact_source_indexed_q2_evidence':str(Z),'exact_positive_first_live_unnormalized_denominator':str(A),
    'strict_positive_first_live_denominator_lower':str(A-delta),
    'exact_alive_category_mass_integer':str(acc['alive']),
    'W_weighted_unnormalized_scaled_by_2pow_1264':[str(acc['W0']),str(acc['W1'])],
    'original_D4_first_live_numerator_binary64_hex':[math.fsum(acc['outer_W0']).hex(),math.fsum(acc['outer_W1']).hex()],
    'original_D4_first_live_denominator_binary64_hex':D.hex(),
    'original_D4_evidence_hex':original['joint_T2_event_density_binary64'].hex(),
    'source_float_min_child_product_hex':acc['min_source_float_normal'].hex(),
    'posterior_W_first_live_means_issued_q2':means,
    'max_native_to_exact_real_issued_W_q2_error_upper_display':max(m['native_D4_to_exact_real_issued_W_q2_bound_display'] for m in means)}
 return result
