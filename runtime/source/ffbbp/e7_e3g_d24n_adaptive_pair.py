"""D24N add-only, source-bound adaptive initial-Beta partition for BOTH survivor histories.

Identical fixed generative likelihood and conditional child Beta Taylor integrals as D24L.
Only the *disjoint y=sqrt(W)* exact Beta cells are split with positive rational
masses. The priority rule is deterministic, based on already certified widths.
Every refinement is certified by direct re-evaluation of each child cell; no
midpoint, prior renormalization, posterior data fit, factorization or source edit.

The Taylor bound is conditional on inherited D15-D24L exp/Gaussian and Hessian
interval lemmas, and only certifies the frozen capped 2-epoch terminal-count
contribution. The full posterior and operational gates remain closed.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from functools import lru_cache
import heapq
import hashlib
from .common import Refusal,digest
from .e7_e3g_d_gaussian_interval import val,mul,outward,_rat
from .e7_e3g_d17_complete_late_pair import _mark_constants,_snap_outward
from .e7_e3g_d20_initial_pair_double_survivor import _extent_row_mass,_group_row,_t0_pair_selected_likelihood
from .e7_e3g_d24j_pair_refinement import _both_survive_d24j,_spatial_both_d24j,_second_pair_full_mixture_d24j
from .e7_e3g_d24k_survivor_taylor import _axis_beta_moments
from .e7_e3g_d24l_pair_taylor import source_curvature
from .e7_e3g_d18_initial_pair_extinct import _pinned_constants
from .e7_e3g_d14_adaptive_stratum import _w_response,_cell_weight_mass
from .e7_e3g_d16_late_birth import _admit_late,_shapes
from .e7_e3g_d11_mark_catalog import PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256

SCHEMA='FFBBP_D24N_DISJOINT_ADAPTIVE_TWO_SURVIVOR_BETA_PARTITION_V1'
Z=Q(0); ONE=Q(1)


def _mass_for_cell(shapes,axes):
    if len(axes)!=4 or any(not 0<=a<b<=1 for a,b in axes):
        raise Refusal('D24N invalid initial four-axis y-Beta box')
    m=ONE
    for i,(a,b) in enumerate(axes):
        m*=_cell_weight_mass(shapes[i%2],a,b)
    if m<=0:raise Refusal('D24N exact initial-Beta cell mass not positive')
    return m


def _initial_cells(grid):
    for idx in product(range(grid),repeat=4):
        yield tuple((Q(k,grid),Q(k+1,grid)) for k in idx)


def _prepare(model,profile,epochs,curvature_slices):
    _admit_late(model,profile,epochs)
    if (model.model_digest,digest(profile.to_dict()),digest([e.to_dict() for e in epochs]))!=(PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise Refusal('D24N frozen source identity changed')
    if ([e.status('A') for e in epochs]!=['SCHEDULED_MISSING','ACTIVE'] or
        [e.status('B') for e in epochs]!=['ACTIVE','ACTIVE'] or
        [op.marks for op in epochs[1].epoch.opportunities if op.sensor_id=='B']!=[((.25,),)]):
        raise Refusal('D24N observed mask or Gaussian mark differs')
    pre,group,field0,fieldrow,extent,survival,eta,_mark=_pinned_constants(model,profile,epochs)
    gauss=_mark_constants(model,profile)
    curvature={(f,s,e,t):source_curvature(model,profile,f,s,e,t,gauss,curvature_slices)
        for f in (0,1) for s in product((0,1),repeat=2)
        for e in product((0,1),repeat=2) for t in (False,True)}
    full={(f,s,e,t):_second_pair_full_mixture_d24j(model,profile,f,s,e,t,(Z,ONE)*4,gauss)
        for f,s,e,t in curvature}
    return pre,group,field0,extent,survival,eta,gauss,curvature,full,_shapes(model)


def _score_axis(model,cell):
    # Heuristic ONLY: does not enter any integral or certificate equation.
    b=model.group.base
    c=[max(abs(_rat(b.field_values[f][i%2])) for f in (0,1)) for i in range(4)]
    scales=[(cell[i][1]**2-cell[i][0]**2)*c[i] for i in range(4)]
    return max(range(4),key=lambda i:(scales[i],-i))


def certify_pair_adaptive(model,profile,epochs,*,base_grid=3,max_splits=48,curvature_slices=2):
    if type(base_grid) is not int or base_grid not in (2,3,4):
        raise Refusal('D24N base exact-Beta grid must be 2,3,4')
    if type(max_splits) is not int or max_splits<0 or max_splits>512:
        raise Refusal('D24N source-compute split budget out of range')
    if type(curvature_slices) is not int or curvature_slices not in (2,4,8):
        raise Refusal('D24N source derivative grid must be 2,4,8')
    pre,group,field0,extent,survival,eta,gauss,curvature,full,shapes=_prepare(model,profile,epochs,curvature_slices)
    b=model.group.base
    cache={}
    @lru_cache(maxsize=32768)
    def conditional(f,s,e,t,means):
        return _second_pair_full_mixture_d24j(model,profile,f,s,e,t,means,gauss)

    def cell_interval(axes):
        mass=_mass_for_cell(shapes,axes)
        box=tuple(q for a,z in axes for q in (a*a,z*z))
        mu=[];var=[]
        for j in range(4):
            mi,vr=_axis_beta_moments(model,j%2,box[2*j],box[2*j+1])
            mu.extend(mi);var.append(vr)
        means=tuple(mu)
        low=high=Z
        old_count=tight=0
        for f0 in (0,1):
            r0=_w_response(model,f0,*box[:4]);r1=_w_response(model,f0,*box[4:])
            for together,gprob in ((False,group[0]),(True,group[1])):
                spatial=_spatial_both_d24j(model,r0,r1,together)
                for si,sites in enumerate(product((0,1),repeat=2)):
                    pp=_both_survive_d24j(survival[sites[0]],survival[sites[1]],together,eta)
                    for oldext in product((0,1),repeat=2):
                        t0obs=_t0_pair_selected_likelihood(model,profile,r0,r1,sites,oldext)
                        emass=extent[sites[0]][oldext[0]]*extent[sites[1]][oldext[1]]
                        pref=mul(val(mass*field0[f0]*gprob*emass),mul(spatial[si],mul(pp,t0obs)))
                        for f1 in (0,1):
                            m=conditional(f1,sites,oldext,together,means)
                            coeff=tuple(map(_rat,b.field_values[f1]))
                            vr0=sum((coeff[j]**2*var[j] for j in range(2)),Z)
                            vr1=sum((coeff[j]**2*var[j+2] for j in range(2)),Z)
                            c=curvature[(f1,sites,oldext,together)]
                            err=(c[0]*vr0+c[1]*vr1)/2
                            Taylor=outward((m[0]-err,m[1]+err))
                            previous=full[(f1,sites,oldext,together)]
                            bound=max(Z,Taylor[0],previous[0]),min(Taylor[1],previous[1])
                            if not 0<bound[0]<=bound[1]:
                                raise Refusal('D24N dependent Beta interval intersection empty')
                            if bound!=previous:tight+=1
                            tr=_rat(b.field_transition[f0][f1])
                            term=mul(pref,mul(val(tr),bound))
                            low+=_snap_outward(term[0],den=10**24)
                            high+=_snap_outward(term[1],True,den=10**24)
                            old_count+=1
        if not 0<low<=high:raise Refusal('D24N nonpositive joint source cell likelihood')
        return mass,low,high,tight,old_count

    heap=[];leaves={};all_mass=Z;computed=0;split_history=[]
    for axes in _initial_cells(base_grid):
        v=cell_interval(axes);computed+=1
        leaves[axes]=v
        all_mass+=v[0]
        heapq.heappush(heap, (-(v[2]-v[1]),axes))
    if all_mass!=ONE:raise Refusal('D24N initial y-Beta grid mass incomplete')
    rawlo=sum((v[1] for v in leaves.values()),Z)
    rawhi=sum((v[2] for v in leaves.values()),Z)
    bestlo,besthi=rawlo,rawhi
    for n in range(max_splits):
        if not heap:raise Refusal('D24N adaptive heap underflow')
        neg_width,parent=heapq.heappop(heap)
        if parent not in leaves or neg_width!=-(leaves[parent][2]-leaves[parent][1]):
            raise Refusal('D24N non-canonical heap/partition state')
        prev=leaves[parent]
        j=_score_axis(model,parent)
        middle=(parent[j][0]+parent[j][1])/2
        ch=[]
        for segment in ((parent[j][0],middle),(middle,parent[j][1])):
            a=list(parent);a[j]=segment;ch.append(tuple(a))
        if any(x in leaves for x in ch):raise Refusal('D24N overlapping adaptive cell')
        results=[cell_interval(x) for x in ch]
        computed+=2
        if sum((x[0] for x in results),Z)!=prev[0]:
            raise Refusal('D24N exact Beta split mass not conserved')
        childlo=sum((x[1] for x in results),Z)
        childhi=sum((x[2] for x in results),Z)
        del leaves[parent]
        for x,v in zip(ch,results):
            leaves[x]=v
            heapq.heappush(heap,(-(v[2]-v[1]),x))
        # Never discard any valid previous global enclosure even if refinement is
        # locally looser; the intersection is a mathematical consequence of both.
        rawlo=rawlo-prev[1]+childlo
        rawhi=rawhi-prev[2]+childhi
        # IMPORTANT: intersect each complete partition's envelope. Never apply
        # a per-cell delta to a prior *intersection*, which would be unsound.
        bestlo=max(bestlo,rawlo)
        besthi=min(besthi,rawhi)
        if not 0<bestlo<=besthi:raise Refusal('D24N conflicting valid parent/cell integral bounds')
        split_history.append({'step':n+1,'axis':j,'parent_y':[[str(a),str(z)] for a,z in parent],
          'old_interval':[str(prev[1]),str(prev[2])], 'children_interval':[str(childlo),str(childhi)]})
    if sum((v[0] for v in leaves.values()),Z)!=ONE:
        raise Refusal('D24N adaptive exact Beta total mass != 1')
    # Additional intersection with the sum of current leaves, not only previous bounds.
    bestlo=max(bestlo,sum((v[1] for v in leaves.values()),Z))
    besthi=min(besthi,sum((v[2] for v in leaves.values()),Z))
    if not 0<bestlo<=besthi:raise Refusal('D24N invalid final integrand enclosure')
    a=_snap_outward(bestlo*pre['ptwo'][0],den=10**24)
    z=_snap_outward(besthi*pre['ptwo'][1],True,den=10**24)
    if not 0<a<=z:raise Refusal('D24N source density interval invalid')
    packed='\n'.join('|'.join(f'{l}/{h}' for l,h in axes)+':'+str(v[0])
                     for axes,v in sorted(leaves.items())).encode()
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
      'decision':'ABSTAIN_OUTSIDE_FROZEN_SYNTHETIC_TERMINAL_CARDINALITY',
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([e.to_dict() for e in epochs]),
      'history_key':'2_births_two_survive_no_late',
      'base_grid':base_grid,'max_splits':max_splits,'curvature_slices':curvature_slices,
      'initial_cells':base_grid**4,'leaves':len(leaves),'total_cell_evaluations':computed,
      'exact_parent_Beta_mass':str(sum((v[0] for v in leaves.values()),Z)),
      'selected_sensor_mask_preserved':True,'field_group_site_extent_shared_nuisance_complete':True,
      'source_exact_rational_y_sqrt_Beta_partition':True,
      'conditional_survivor_Beta_means_variances':True,
      'source_d24l_two_response_hessian_bound':True,
      'four_site_gibbs_denominator_preserved':True,
      'adaptive_priority_not_integrand':True,
      'partition_sha256':hashlib.sha256(packed).hexdigest(),
      'interval_disjoint_partition_certified':True,
      'inherited_exp_Gaussian_lemmas_required':True,
      'interval_intersection_enforced':True,
      'curvature_suprema_exact':{f'{f}_{s}_{e}_{int(t)}':tuple(map(str,v)) for (f,s,e,t),v in curvature.items()},
      'continuous_density_lower_exact':str(a),'continuous_density_upper_exact':str(z),
      'continuous_density_lower_display':float(a),'continuous_density_upper_display':float(z),
      'split_history':split_history,
      'full_joint_posterior_certified':False,'external_detection_qualified':False}
