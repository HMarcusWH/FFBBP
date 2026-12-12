"""Independent exact-rational reviewer for the D24BT Phase 14 certificate.

Does NOT import Phase14 or Phase1 producer arithmetic.  Checks archive/source
anchors, the complete ten-history box extremum, dyadic field-pair sums,
old-to-new nested interval, Beta octant partition and strict role boundaries.
Does not independently re-derive all 256 source-specific Gibbs/Janossy/Beta
cell-factor enclosures; inherited source lemmas are explicitly assumptions.
"""
from __future__ import annotations
import argparse,hashlib,itertools,json,math
from pathlib import Path
from fractions import Fraction as F

S=1<<128
INHERITED_CRITICAL_CODE_GUARDS={'ffbbp/d24ax_two_survivor_tensor.py': '8fadc6b08405502e835aeed81b9b89a1097368c41cac169ee1e2ba5dae3f088d', 'ffbbp/d24bg_joint_child_simplex.py': '5ce1c48e5481f76b19a387d09d1ef15dbd11af73e23cec30faf155564f67cb07', 'ffbbp/d24bt_shared_parameter_vertex.py': '887042edb791d8c55959a1739cf0e517714ed61c41351c67265264642d43f9c6', 'ffbbp/d24aw_k2_one_survivor.py': '7eb7b5e0e2ac6f7cc6c4c3a3235574424bc4b666035590affe939b58114a5833', 'ffbbp/d24av_survivor_parent_quarter.py': 'f351ba7a07960ef4b3210d8b9f66fc9060ca767be4abc940666b3e37b23ccf10', 'ffbbp/d24au_survivor_beta_cells.py': '5c7576aa169f6ad958055d6a0289ed0604658873fc750ca4fd9bcb48c9997bce', 'ffbbp/d24bt_phase9_history_normalizer.py': '06a33a2cf8683ac8e0d32c90945807bfe6b0fccd16072bcf08f586099093c2e2', 'ffbbp/d24bj_survivor_origin_audit.py': 'c312069e087d3d62fcac83549f2393e29efc47e5e33235aa972bd6496811f751', 'ffbbp/b017_build3_source_bounds.py': '3a2985f8713edb2c35b45a019cc0192cb0ee3eca47b9f9cccb15560965a4858e'}
K=(0,1,2,1,0,2,1,0,1,2)
LABELS=(
 '0_births_0_late','0_births_1_late','0_births_2_late',
 '1_births_extinct_1_late','1_births_extinct_no_late',
 '1_births_survive_1_late','1_births_survive_no_late',
 '2_births_extinct_no_late','2_births_one_survive_no_late',
 '2_births_two_survive_no_late')
ID={
 'C06_B1_unavailable_unscheduled':{
  'phase13':'d2ac8bef155378f01522e36e9018127d1ae259b672cd86ac97781cc37cfb6a76','phase1':'460307b6ebbfb3acd4b83c31e611955c5b91f50c056b8e6a15befdd24eb010d2'},
 'C08_B1_shift_minus025':{
  'phase13':'7de602d769816cb70ed861a8331d690cff34d1ae151c3c70e6e1b9eda287a19c','phase1':'fac03509c81065c0e558ca98971d8ceedad79d773446035e055046823fb708cf'}}

def refuse(msg):raise ValueError(msg)

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def frac(x):
 if isinstance(x,float):refuse('float is not an exact source field')
 return F(x)

def beta_octant_prior_certificate():
    """Independent exact Beta(2,2) CDF; 160-bit sqrt(1/2) for axis-1 Beta(5/2,2)."""
    n=160
    root=math.isqrt((1<<(2*n))//2)
    rt=(F(root,1<<n),F(root+1,1<<n))
    if not rt[0]**2<=F(1,2)<=rt[1]**2:refuse('sqrt(1/2) enclosure')
    # Beta(5/2,2) CDF at one half = 9/16 sqrt(1/2), independently derived.
    cdf_half=(F(9,16)*rt[0],F(9,16)*rt[1])
    axes1=((cdf_half[0],cdf_half[1]),(1-cdf_half[1],1-cdf_half[0]))
    def cdf0(x):return 3*x*x-2*x*x*x
    axes0=[cdf0(F(i+1,8))-cdf0(F(i,8)) for i in range(8)]
    if sum(axes0,F(0))!=1 or sum(z[0] for z in axes1)>1 or sum(z[1] for z in axes1)<1:
        refuse('source initial Beta measure not normalized')
    q=[]
    for i,j in itertools.product(range(8),range(2)):
        a=axes0[i];b=axes1[j]
        q.append((a*b[0],a*b[1]))
    if len(q)!=16:refuse('original one-entity beta octants not complete')
    v=(sum((a[0] for a in q),F(0)),sum((a[1] for a in q),F(0)))
    mass2=(v[0]*v[0],v[1]*v[1])
    if not mass2[0]<=1<=mass2[1]:refuse('joint two-entity initial beta law incomplete')
    return {'independent_sqrt_bits':n,'prior_pair_lower':str(mass2[0]),'prior_pair_upper':str(mass2[1]),
      'one_entity_cells':16,'two_entity_joint_cells':256,
      'closed_form_beta_2_2_cdf':True,'closed_form_beta_5_over_2_2_half_cdf':True}


def independently_maximize_box(masses,q2):
    """Ten-history rectangular relaxation, all 1024 exact-rational vertices."""
    if len(masses)!=10 or len(q2)!=3 or sum(q2)!=1:
        refuse('invalid original ten-history/three-count contract')
    if any(not 0<a<=b for a,b in masses):refuse('nonpositive or reversed source mass')
    maxerr=F(-1);which=None;signature=None
    for corner in itertools.product((0,1),repeat=10):
        v=[masses[i][corner[i]] for i in range(10)]
        z=sum(v,F(0))
        if z<=0:refuse('unpositive common evidence')
        counts=[sum((v[i] for i,k in enumerate(K) if k==c),F(0)) for c in range(3)]
        if sum(counts)!=z:refuse('cardinality partition failed')
        for c in range(3):
            d=abs(counts[c]/z-q2[c])
            if d>maxerr:maxerr,which,signature=d,c,''.join(str(x) for x in corner)
    # Exact ratio extrema for each category (also an independent analytic check).
    ratios=[]
    for c in range(3):
        yl=sum((masses[i][0] for i,k in enumerate(K) if k==c),F(0))
        yh=sum((masses[i][1] for i,k in enumerate(K) if k==c),F(0))
        nl=sum((masses[i][0] for i,k in enumerate(K) if k!=c),F(0))
        nh=sum((masses[i][1] for i,k in enumerate(K) if k!=c),F(0))
        ratios.append((yl/(yl+nh),yh/(yh+nl)))
    theoretical=max(max(abs(aa-q2[c]),abs(bb-q2[c])) for c,(aa,bb) in enumerate(ratios))
    if theoretical!=maxerr:refuse('box exact analytic extremum and vertex maximum disagree')
    return maxerr,which,signature,ratios


def review(cert_path,root):
    cert_path,root=Path(cert_path),Path(root)
    if cert_path.is_symlink() or not cert_path.is_file():refuse('certificate missing / symlink')
    obj=json.loads(cert_path.read_text())
    case=obj['case']
    if case not in ID:refuse('source case not frozen')
    if (obj['schema']!='FFBBP_D24BT_PHASE14_PARENT_OCTANT_V1' or obj['claim']!='SOFT_ONLY' or
        obj['classification']!='PRIVATE' or obj['target_history']!=LABELS[9] or
        obj['native_numeric_status']!='NUMERIC_INCONCLUSIVE' or
        obj['full_native_fsum_lgamma_exp_log1p_gaussian_betaincinv_certificate'] is not False or
        obj['original_physical_joint_correlation_of_box_extrema_proved'] is not False or
        obj['original_B001_B068_new_full_acceptances']!=0):
        refuse('attempt to enlarge source or claim scope')
    p13=root/'evidence/d24bt_phase13'/f'{case}.D24BT_PHASE13_CERT.json'
    p1=root/'evidence/d24bt_vertex'/f'{case}.D24BT_PHASE1_CERT.json'
    if sha(p13)!=ID[case]['phase13'] or sha(p1)!=ID[case]['phase1']:
        refuse('original Phase1/Phase13 certificate bytes not pinned')
    if obj['frozen_phase13_sha256']!=sha(p13) or obj['frozen_phase1_sha256']!=sha(p1):
        refuse('Phase14 source lock does not match original')
    for rel,digest in INHERITED_CRITICAL_CODE_GUARDS.items():
        path=root/rel
        if not path.is_file() or path.is_symlink() or sha(path)!=digest:
            refuse('source code changed without renewed certificate: '+rel)
    p13obj=json.loads(p13.read_text());p1obj=json.loads(p1.read_text())
    if p13obj['case']!=case or p1obj['case']!=case:refuse('case identity drift')
    old=[tuple(map(frac,a)) for a in p13obj['ten_history_mass_intervals_exact']]
    new=[tuple(map(frac,a)) for a in obj['ten_history_mass_intervals_exact']]
    if len(new)!=10 or any(old[i]!=new[i] for i in range(9)):
        refuse('an inherited complete physical history was altered')
    x=tuple(map(frac,obj['new_history_interval_exact']))
    if x!=new[9] or tuple(map(frac,obj['old_history_interval_exact']))!=old[9]:
        refuse('target history does not match ten-history partition')
    if not old[9][0]<=x[0]<=x[1]<=old[9][1]:refuse('not a nested enclosure')
    refined=(x[0]>old[9][0] or x[1]<old[9][1])
    if obj['strictly_better_history_enclosure'] != refined:refuse('false history improvement bit')
    integral=obj['source_octant_integral']
    if not (integral['source_parent_octants']==256 and integral['source_old_parent_quarters']==64 and
            integral['source_second_context_tensors']==64 and integral['independent_survivor_child_axes']==4 and
            integral['original_group_row_exact']==str(F((1<<54)+1,1<<54)) and
            integral['shared_child_probability_box_enclosed_by_inherited_quarter_limits'] is True):
        refuse('altered exact source physical contract')
    fields=integral['fields']
    if set(fields)!={'0,0','0,1','1,0','1,1'}:refuse('incomplete physical field pairs')
    fs=[tuple(map(frac,fields[key])) for key in sorted(fields)]
    for lo,hi in fs:
        if lo<=0 or hi<lo or any(v.denominator>0 and (S%v.denominator)!=0 for v in (lo,hi)):
            refuse('invalid outward dyadic field-pair representation')
    raw=(sum((z[0] for z in fs),F(0)),sum((z[1] for z in fs),F(0)))
    if raw!=tuple(map(frac,(integral['raw_lower_exact'],integral['raw_upper_exact']))):
        refuse('sum of original field-pair masses inconsistent')
    if x!=(max(raw[0],old[9][0]),min(raw[1],old[9][1])):refuse('incorrect raw/ancestor intersection')
    p=root/'evidence/d24bq_sixteenth_history'/f'{case}.D24BQ_CERT.json'
    q2=tuple(map(frac,json.loads(p.read_text())['q2_count_comparator_exact']))
    best,c,corner,ratios=independently_maximize_box(new,q2)
    if best!=frac(obj['new_count_TV_upper_exact']) or c!=obj['active_count']:
        refuse('incorrect independent original count-TV box supremum')
    prior=frac(obj['prior_count_TV_upper_exact'])
    if prior!=frac(p13obj['new_source_conditional_count_TV_upper_exact']) or best>prior:
        refuse('improper ancestor/global TV use')
    if obj['improved_count_TV_strict']!=(best<prior):
        refuse('false posterior-bound improvement flag')
    zl=sum((a for a,b in new),F(0));zu=sum((b for a,b in new),F(0))
    if zl<=0 or zl>zu or str(zl)!=obj['common_evidence_lower_exact'] or str(zu)!=obj['common_evidence_upper_exact']:
        refuse('common exact evidence normalizer inconsistent')
    # independent outward decimal conversion to precisely 17 significant fractional digits
    dig=10**17;up=(best.numerator*dig+best.denominator-1)//best.denominator
    candidate=f'{up//dig}.{up%dig:017d}'
    if candidate!=obj['strict_outward_17dp_count_TV_upper']:refuse('uncertified displayed outward decimal')
    prior_cert=beta_octant_prior_certificate()
    if not (frac(integral['prior_mass_lower_exact'])<=1<=frac(integral['prior_mass_upper_exact'])):
        refuse('source-reported newborn prior not normalized')
    return {'schema':'FFBBP_D24BT_PHASE14_INDEPENDENT_BOX_REVIEW_V1',
        'case':case,'status':'PASS_SCOPED_ONLY','classification':'PRIVATE','claim':'SOFT_ONLY',
        'source_case_phase13_sha256':sha(p13),'phase14_cert_sha256':sha(cert_path),
        'exact_box_vertices_checked':1024,'analytic_count_ratio_six_endpoints_checked':6,
        'posterior_count_tv_exact':str(best),
        'max_corner':corner,'active_count':c,'active_endpoint':('UPPER' if ratios[c][1]-q2[c]==best else 'LOWER'),
        'strict_improvement':best<prior,'beta_octant_independent_measure_check':prior_cert,
        'source_parent_history_integrand_256_cells_independently_recomputed':False,
        'inherited_Gibbs_Janossy_and_conditional_Beta_factor_primitives_independently_reproved':False,
        'native_IEEE_libm_SciPy_certification':False,
        'scientific_operation_actor_identification':False}

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--cert',required=True);p.add_argument('--out',required=True)
 a=p.parse_args();result=review(a.cert,a.root)
 path=Path(a.out)
 if path.exists():raise SystemExit('refuse overwrite existing reviewer receipt')
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print(result['status'],result['case'],result['posterior_count_tv_exact'])
if __name__=='__main__':main()
