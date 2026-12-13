"""D24BT phase 1: original C06/C08 k2 two-survivor source-conditional
full-history enclosure by exact shared-parameter vertex contraction.

PRIVATE / SOFT_ONLY. Existing D24AX/D24BG source-real factor interval
primitives are premises, NOT newly proved. No original native whole-history
libm / SciPy IEEE certificate. The new step removes the Bellman relaxation in
D24BG: every child probability coordinate is held *identical* across all its
branches. Multi-affinity makes 2**4 global vertices exhaustive.
"""
from __future__ import annotations
from functools import lru_cache
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
from ffbbp.d24ax_two_survivor_tensor import setup,second_tensor
from ffbbp.d24bg_joint_child_simplex import I, SC, ZERO, p0_ranges, PARENT_CERTS
from ffbbp.d24aw_k2_one_survivor import (
  Refusal, CASES, PROTOCOL_SHA, CASE_SHAS, f, source_masks,
  source_group_weights, quarter_parent_cells, quarter_parent_box,
  parent_joint_birth_mass, cell_epoch_emission,
)
from ffbbp.d24at_birth_cell_envelopes import cell_sites
from ffbbp.d24ar_global_envelope import _source_pop_first_bounds

HISTORY='2_births_two_survive_no_late'
# Existing source-certificate digests, not a new proof of the upstream factor DAG.


def vertex_exact(table:tuple[I,...], ranges:tuple[tuple[int,int],...])->I:
    """Exact 16-vertex multi-affine extrema with one shared p per axis.

    Source table endpoints and p-ranges are outward on 2**128 dyadic grid.
    Compute all 16 global corners without reselecting a probability after
    conditioning on earlier child bits (a key distinction from Bellman).
    """
    if len(table)!=16 or len(ranges)!=4 or not all(isinstance(t,I) for t in table):
        raise Refusal('unsupported child tensor or four-axis contract')
    if any(not 0<=lo<=hi<=SC for lo,hi in ranges):
        raise Refusal('invalid child probability box')
    lower=None;upper=None
    for ends in product((0,1),repeat=4):
        ps=[ranges[k][ends[k]] for k in range(4)]
        l=h=0
        for bits,t in zip(product((0,1),repeat=4),table):
            weight=1
            for j,bit in enumerate(bits):weight*=ps[j] if bit==0 else SC-ps[j]
            l+=weight*t.l
            h+=weight*t.h
        if lower is None or l<lower:lower=l
        if upper is None or h>upper:upper=h
    den=SC**4
    ans=I(lower//den,-(-upper//den))
    if ans.l>ans.h:raise Refusal('invalid vertex integral')
    return ans



def run(root:Path, case:str, *, status=None):
    root=Path(root)
    if case not in CASES or case not in PARENT_CERTS:raise Refusal('unadmitted source case')
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if proto.is_symlink() or sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('frozen original protocol not matched')
    model,profile,epochs,base=setup(proto,case)
    # Independently freeze old D24BG and current D24BQ evidence identities.
    parents={}
    for version,subdir in [('D24BG','d24bg_joint_child_simplex'),('D24BQ','d24bq_sixteenth_history')]:
        p=root/'evidence'/subdir/(case+f'.{version}_CERT.json')
        if not p.is_file() or p.is_symlink():raise Refusal('missing immutable source certificate')
        obj=json.loads(p.read_bytes())
        if (obj.get('case_id',obj.get('case'))!=case or obj.get('classification')!='PRIVATE' or obj.get('claim')!='SOFT_ONLY'):
            raise Refusal('invalid inherited source certificate')
        parents[version]=(sha256(p.read_bytes()).hexdigest(),obj)
    pold=tuple((codes,I.enc(*parent_joint_birth_mass(codes)),p0_ranges(codes)) for codes in quarter_parent_cells(2))
    if len(pold)!=64:raise Refusal('source 64-cell parent partition changed')
    priorlo=sum((Q(parent_joint_birth_mass(c)[0]) for c,_,_ in pold),Q(0))
    priorhi=sum((Q(parent_joint_birth_mass(c)[1]) for c,_,_ in pold),Q(0))
    if not 0<priorlo<=1<=priorhi:raise Refusal('noncovering Beta birth prior')
    gg=((False,f(base.group_event_weights[0])+f(base.group_event_weights[1])),
        (True,f(base.group_event_weights[2])))
    if not all(x[1]>0 for x in gg):raise Refusal('original group coefficients wrong')
    tensor={}
    for f1,s0,e0,g1 in product((0,1),product((0,1),repeat=2),product((0,1),repeat=2),(False,True)):
        tensor[(f1,s0,e0,g1)]=tuple(I.enc(*w) for w in second_tensor(model,profile,epochs[1],base,f1,s0,e0,g1))
    if len(tensor)!=64:raise Refusal('missing child context')
    # Group is chosen before child Beta update; all 16 child outcomes are
    # mixed using the same source group coefficients and one conditional law.
    mix={}
    for f1,s0,e0,g0 in product((0,1),product((0,1),repeat=2),product((0,1),repeat=2),(False,True)):
        tr=source_group_weights(base,g0,2)
        if len(tr)!=2:raise Refusal('group STAY/SPLIT/MERGE incomplete')
        mix[(f1,s0,e0,g0)]=tuple(sum((I.enc(gw)*tensor[(f1,s0,e0,g1)][j] for g1,gw in tr),ZERO) for j in range(16))
    @lru_cache(None)
    def site0(f0,c,g):return cell_sites(base,f0,quarter_parent_box(c),g)
    @lru_cache(None)
    def emit0(f0,c,g,s0,e0):return I.enc(*cell_epoch_emission(model,profile,epochs[0],site0(f0,c,g)[1],s0,e0))
    @lru_cache(None)
    def vtx(c,r,f1,s0,e0,g0):return vertex_exact(mix[(f1,s0,e0,g0)],r)
    fields={};joint=ZERO
    for f0,f1 in product((0,1),repeat=2):
        subtotal=ZERO
        for c,p,rng in pold:
            for g0,gw in gg:
                sprob,_=site0(f0,c,g0)
                for s0 in product((0,1),repeat=2):
                    mask=source_masks(base,s0,g0,2)
                    if len(mask)!=1 or mask[0][0]!=(0,1):raise Refusal('source both-survivor mask support')
                    pm=I.enc(*mask[0][1]);site=I.enc(*sprob[s0]);group=I.enc(gw)
                    for e0 in product((0,1),repeat=2):
                        ex=I.enc(f(model.extent_initial_by_site[s0[0]][e0[0]])*f(model.extent_initial_by_site[s0[1]][e0[1]]))
                        subtotal+=p*group*site*ex*pm*emit0(f0,c,g0,s0,e0)*vtx(c,rng,f1,s0,e0,g0)
        cf=I.enc(f(base.field_initial[f0])*f(base.field_transition[f0][f1]))*I.enc(*_source_pop_first_bounds(base)[2])
        term=cf*subtotal
        if term.l<=0 or term.l>term.h:raise Refusal('nonpositive source field history')
        fields[f'{f0},{f1}']={'lower_exact':str(Q(term.l,SC)),'upper_exact':str(Q(term.h,SC))}
        joint+=term
        if status:status(case,f0,f1)
    if len(fields)!=4 or joint.l<=0:raise Refusal('incomplete source history')
    rawlo,rawhi=Q(joint.l,SC),Q(joint.h,SC)
    bg=parents['D24BG'][1];bq=parents['D24BQ'][1]
    # Intersect independently established source-conditional history enclosures;
    # any disjointness is a scientific REFUSAL, not an averaging operation.
    bg_hist=bg['history_source_intersection']
    bglo,bghi=Q(bg_hist['intersection_lower_exact']),Q(bg_hist['intersection_upper_exact'])
    source_h=[h for h in bq['ten_history_intervals'] if h['history']==HISTORY]
    if len(source_h)!=1:raise Refusal('original ten histories missing k2 class')
    oldlo,oldhi=Q(source_h[0]['lower_exact']),Q(source_h[0]['upper_exact'])
    lo=max(rawlo,bglo,oldlo); hi=min(rawhi,bghi,oldhi)
    if lo<=0 or lo>hi:raise Refusal('new interval contradicts inherited source interval')
    hist=[dict(h) for h in bq['ten_history_intervals']]
    for h in hist:
        if h['history']==HISTORY:h['lower_exact']=str(lo);h['upper_exact']=str(hi)
    zlo=sum((Q(h['lower_exact']) for h in hist),Q(0))
    zhi=sum((Q(h['upper_exact']) for h in hist),Q(0))
    # The denominator remains the SAME compatible BQ exact-real evidence
    # floor; its validity depends on the inherited source factor lemmas.
    zlo=max(zlo,Q(bq['common_evidence_floor_exact']))
    zhi=min(zhi,Q(bq['common_evidence_upper_exact']))
    if not 0<zlo<=zhi:raise Refusal('common positive evidence denominator absent')
    q2=[Q(x) for x in bq['q2_count_comparator_exact']]
    if len(hist)!=10 or len(set(h['history'] for h in hist))!=10 or len(q2)!=3 or sum(q2)!=1:
        raise Refusal('history support or q2 comparator invalid')
    best=Q(0);max_event=None;max_corner=None
    for vertex in product((0,1),repeat=10):
        weights=[Q(h['upper_exact'] if v else h['lower_exact']) for h,v in zip(hist,vertex)]
        Z=sum(weights,Q(0))
        if Z<=0:raise Refusal('nonpositive vertex evidence')
        for k in range(3):
            p=sum((w for w,h in zip(weights,hist) if h['terminal_count']==k),Q(0))/Z
            delta=abs(p-q2[k])
            if delta>best:best,max_event,max_corner=delta,k,''.join(map(str,vertex))
    if best>Q(bq['new_count_TV_upper_exact']):
        raise Refusal('invalid new bound: worse than inherited BQ')
    return dict(schema='FFBBP_D24BT_K2_SOURCE_VERTEX_PHASE1_V1',case=case,classification='PRIVATE',claim='SOFT_ONLY',
      protocol_sha256=PROTOCOL_SHA,case_sha256=CASE_SHAS[case],
      inherited_BG_sha256=parents['D24BG'][0],inherited_BQ_sha256=parents['D24BQ'][0],
      source_context_tensors=64,source_parent_cells=64,source_child_cell_weights=16,
      joint_shared_axis_extrema_per_context=16,field_pair_intervals=fields,
      raw_history_lower_exact=str(rawlo),raw_history_upper_exact=str(rawhi),
      intersected_history_lower_exact=str(lo),intersected_history_upper_exact=str(hi),
      positive_common_evidence_lower_exact=str(zlo),positive_common_evidence_upper_exact=str(zhi),
      ten_history_intervals=hist,q2_count_comparator_exact=[str(v) for v in q2],
      inherited_BQ_count_TV_upper_exact=bq['new_count_TV_upper_exact'],
      D24BT_source_conditional_count_TV_upper_exact=str(best),
      D24BT_count_TV_worst_category=max_event,
      D24BT_count_TV_worst_vertex=max_corner,
      original_history_box_corners=1024,
      exact_real_factor_envelopes_inherited_not_reproved=True,
      original_native_history_numerical_status='NUMERIC_INCONCLUSIVE',
      uniform_IEEE_libm_SciPy_arithmetic_certified=False,
      original_B001_B068_new_full_acceptances=0,
      real_world_actor_or_operational_authority=False,
      publication_or_GitHub_or_Lean=False)
