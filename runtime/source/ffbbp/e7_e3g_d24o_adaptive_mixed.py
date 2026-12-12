"""D24O - source-bound disjoint adaptive initial/newborn Beta integration.

Uses the *unchanged* D24M mixed-history likelihood and conditional child-Beta
Taylor/marked-Janossy/normalized-Gibbs operators, on independently weighted
positive exact-y Beta cells.  This only reallocates quadrature resolution;
no likelihood factors, observation masks, or source coefficients are altered.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from functools import lru_cache
from .common import Refusal, digest
from .e7_e3g_d_gaussian_interval import _rat, val, mul, outward
from .e7_e3g_d14_adaptive_stratum import _w_response,_spatial,_t0_likelihood,_cell_weight_mass
from .e7_e3g_d16_late_birth import _admit_late,_pre,_shapes
from .e7_e3g_d17_complete_late_pair import _mark_constants,_snap_outward
from .e7_e3g_d24j_mixed_births import _mixed_group_row,_mixed_population,_survive_newborn_second_mixture
from .e7_e3g_d24m_mixed_taylor import mixed_curvature
from .e7_e3g_d24o_newborn_taylor import newborn_cell_moments,newborn_curvature
from .e7_e3g_d24k_survivor_taylor import _axis_beta_moments
from .e7_e3g_d11_mark_catalog import PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256
import heapq,hashlib,json

SCHEMA='FFBBP_D24O_ADAPTIVE_MIXED_SURVIVOR_NEWBORN_SOURCE_BETA_V1'
ZERO=Q();ONE=Q(1)

def _axes(grid):
    for idx in product(range(grid),repeat=4):
        yield tuple((Q(i,grid),Q(i+1,grid)) for i in idx)

def _beta_mass(shapes,axes):
    if len(axes)!=4 or any(not ZERO<=a<b<=ONE for a,b in axes):
        raise Refusal('D24O invalid 4D parent/newborn Beta cell')
    m=ONE
    for axis,(a,b) in enumerate(axes):
        mass=_cell_weight_mass(shapes[axis%2],a,b)
        if mass<=0:raise Refusal('D24O non-positive exact Beta mass')
        m*=mass
    return m

def _score_axis(model,cell):
    # Compute/priority ONLY; cannot enter likelihood evidence or mass.
    c=[max(abs(_rat(model.group.base.field_values[f][j%2])) for f in (0,1)) for j in range(4)]
    spans=[(b*b-a*a)*c[j] for j,(a,b) in enumerate(cell)]
    return max(range(4),key=lambda i:(spans[i],-i))

def _prepare(model,profile,epochs,curvature_slices):
    _admit_late(model,profile,epochs)
    if (model.model_digest,digest(profile.to_dict()),digest([x.to_dict() for x in epochs]))!=(PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise Refusal('D24O model, nuisance or observation digest changed')
    if ([e.status('A') for e in epochs]!=['SCHEDULED_MISSING','ACTIVE'] or
        [e.status('B') for e in epochs]!=['ACTIVE','ACTIVE'] or
        [op.marks for op in epochs[1].epoch.opportunities if op.sensor_id=='B']!=[((.25,),)]):
        raise Refusal('D24O sensor mask or marked-Gaussian observation changed')
    b=model.group.base
    shapes=_shapes(model);pre=_pre(model,profile,epochs)
    group=_mixed_group_row(model);gauss=_mark_constants(model,profile)
    field0=tuple(map(_rat,b.field_initial))
    fieldtr=tuple(tuple(map(_rat,row)) for row in b.field_transition)
    ext=tuple(tuple(map(_rat,row)) for row in model.extent_initial_by_site)
    pop=tuple(_mixed_population(_rat(p),_rat(b.birth_rate),_rat(b.population_coupling)) for p in b.survival_by_site)
    curvature={(f,s,e):mixed_curvature(model,profile,f,s,e,group,gauss,curvature_slices)
               for f in (0,1) for s in (0,1) for e in (0,1)}
    return shapes,pre,group,gauss,field0,fieldtr,ext,pop,curvature

def certify_mixed_adaptive(model,profile,epochs,*,base_grid=3,max_splits=32,
                           curvature_slices=2,local_newborn_curvature=False,joint_newborn_taylor=False,verbose=False):
    if type(base_grid) is not int or base_grid not in (2,3,4,5):
        raise Refusal('D24O base-grid must be one of 2,3,4,5')
    if type(max_splits) is not int or max_splits<0 or max_splits>512:
        raise Refusal('D24O split count out of frozen supported range')
    if type(curvature_slices) is not int or curvature_slices not in (1,2,4,8):
        raise Refusal('D24O invalid inherited derivative subdivision')
    if type(local_newborn_curvature) is not bool:
        raise Refusal('D24O local derivative option must be Boolean')
    if type(joint_newborn_taylor) is not bool:
        raise Refusal('D24O newborn conditional Taylor option must be Boolean')
    shapes,pre,group,gauss,field0,fieldtr,extent,pop,global_curv=_prepare(model,profile,epochs,curvature_slices)
    global_newborn_curv=({(f,s,e):newborn_curvature(model,profile,f,s,e,group,gauss,curvature_slices)
       for f in (0,1) for s in (0,1) for e in (0,1)} if joint_newborn_taylor else {})
    b=model.group.base
    cached_old={};cached_means={};cached_parent={};cached_newborn={};local_caps={};cached_joint={}
    def get_parent(pair):
        if pair not in cached_parent:
            bounds=tuple(x for a,z in pair for x in (a*a,z*z))
            moments=[_axis_beta_moments(model,j,bounds[j*2],bounds[j*2+1]) for j in (0,1)]
            cached_parent[pair]=(bounds,[x[0] for x in moments],[x[1] for x in moments])
        return cached_parent[pair]
    def get_newborn(pair):
        if pair not in cached_newborn:
            bounds=tuple(x for a,z in pair for x in (a*a,z*z))
            if joint_newborn_taylor:
                moms=[newborn_cell_moments(model,j,a,z) for j,(a,z) in enumerate(pair)]
                for j,(a,z) in enumerate(pair):
                    if moms[j][0]!=_cell_weight_mass(shapes[j],a,z):
                        raise Refusal('D24O newborn exact Beta mass/moment disagreement')
                cached_newborn[pair]=(bounds,tuple(x[1] for x in moms),tuple(x[2] for x in moms))
            else:
                cached_newborn[pair]=(bounds,None,None)
        return cached_newborn[pair]
    def get_second(f,s,e,newborn,means):
        key=(f,s,e,newborn)
        if key not in cached_old:
            cached_old[key]=_survive_newborn_second_mixture(model,profile,group,f,s,e,(ZERO,ONE)*2,newborn,gauss)
        mean_key=(key,tuple(means))
        if mean_key not in cached_means:
            cached_means[mean_key]=_survive_newborn_second_mixture(model,profile,group,f,s,e,tuple(x for lo,hi in means for x in (lo,hi)),newborn,gauss)
        return cached_old[key],cached_means[mean_key]
    def evaluate(cell):
        mass=_beta_mass(shapes,cell)
        parent,means,var=get_parent(cell[:2])
        newborn,newborn_means,newborn_vars=get_newborn(cell[2:])
        low=high=ZERO
        improved=0;terms=0
        for f0 in (0,1):
            initial_response=_w_response(model,f0,*parent)
            for s0 in (0,1):
                spatial=_spatial(model,initial_response,s0)
                for e0 in (0,1):
                    initial_likelihood=_t0_likelihood(model,profile,initial_response,s0,e0)
                    prefix=mul(val(mass*field0[f0]*extent[s0][e0]),mul(spatial,initial_likelihood))
                    for f1 in (0,1):
                        old,atmean=get_second(f1,s0,e0,newborn,means)
                        coefficients=tuple(map(_rat,b.field_values[f1]))
                        response_variance=sum((coefficients[j]**2*var[j] for j in (0,1)),ZERO)
                        curvature=global_curv[(f1,s0,e0)]
                        if local_newborn_curvature:
                            key=(f1,s0,e0,newborn)
                            if key not in local_caps:
                                local_caps[key]=mixed_curvature(model,profile,f1,s0,e0,group,gauss,
                                    curvature_slices,_w_response(model,f1,*newborn))
                            curvature=min(curvature,local_caps[key])
                        error=curvature*response_variance/2
                        Taylor=outward((atmean[0]-error,atmean[1]+error))
                        lo=max(ZERO,old[0],Taylor[0]);hi=min(old[1],Taylor[1])
                        if joint_newborn_taylor:
                            center_key=(f1,s0,e0,newborn,tuple(means),newborn_means)
                            if center_key not in cached_joint:
                                newborn_at_mean=tuple(x for mu in newborn_means for x in (mu,mu))
                                old_at_mean=tuple(x for lo1,hi1 in means for x in (lo1,hi1))
                                cached_joint[center_key]=_survive_newborn_second_mixture(
                                    model,profile,group,f1,s0,e0,old_at_mean,newborn_at_mean,gauss)
                            joint_center=cached_joint[center_key]
                            c=tuple(map(_rat,b.field_values[f1]))
                            vnew=sum((c[j]**2*newborn_vars[j] for j in (0,1)),ZERO)
                            joint_error=error+global_newborn_curv[(f1,s0,e0)]*vnew/2
                            improved_joint=outward((joint_center[0]-joint_error,joint_center[1]+joint_error))
                            lo=max(lo,improved_joint[0]);hi=min(hi,improved_joint[1])
                        if not ZERO<lo<=hi:raise Refusal('D24O source/conditional child interval intersection impossible')
                        if (lo,hi)!=old:improved+=1
                        term=mul(prefix,mul(pop[s0]['survive_newborn'],mul(val(fieldtr[f0][f1]),(lo,hi))))
                        low+=_snap_outward(term[0],den=10**30)
                        high+=_snap_outward(term[1],True,den=10**30)
                        terms+=1
        if not ZERO<low<=high:raise Refusal('D24O nonpositive complete cell integral')
        return mass,low,high,improved,terms
    leaves={};heap=[];split_history=[];evaluations=0
    for axes in _axes(base_grid):
        v=evaluate(axes);evaluations+=1
        leaves[axes]=v
        heapq.heappush(heap,(-(v[2]-v[1]),axes))
        if verbose and evaluations%25==0:print('D24O initial',evaluations,'/',base_grid**4,flush=True)
    if sum((v[0] for v in leaves.values()),ZERO)!=ONE:raise Refusal('D24O initial Beta product mass not one')
    rawlo=sum((v[1] for v in leaves.values()),ZERO)
    rawhi=sum((v[2] for v in leaves.values()),ZERO)
    bestlo,besthi=rawlo,rawhi
    if verbose:print('D24O INITIAL',base_grid**4,'mass=',float(rawlo*pre['pone'][0]),float(rawhi*pre['pone'][1]),flush=True)
    for step in range(max_splits):
        neg,parent=heapq.heappop(heap)
        if parent not in leaves or neg!=-(leaves[parent][2]-leaves[parent][1]):
            raise Refusal('D24O invalid adaptive heap state')
        old=leaves[parent];axis=_score_axis(model,parent)
        mid=sum(parent[axis])/2
        children=[]
        for newaxis in ((parent[axis][0],mid),(mid,parent[axis][1])):
            c=list(parent);c[axis]=newaxis;children.append(tuple(c))
        if children[0]==children[1] or any(c in leaves for c in children):
            raise Refusal('D24O overlapping/displaced Beta children')
        vs=[evaluate(c) for c in children];evaluations+=2
        if sum((v[0] for v in vs),ZERO)!=old[0]:
            raise Refusal('D24O exact source Beta cell-mass conservation failed')
        before=(str(old[1]),str(old[2]));after=(str(sum((v[1] for v in vs),ZERO)),str(sum((v[2] for v in vs),ZERO)))
        del leaves[parent]
        for c,v in zip(children,vs):
            leaves[c]=v;heapq.heappush(heap,(-(v[2]-v[1]),c))
        rawlo=rawlo-old[1]+sum((v[1] for v in vs),ZERO)
        rawhi=rawhi-old[2]+sum((v[2] for v in vs),ZERO)
        # Important: intersect complete partitions, never add a local delta
        # to the previous global best intersection.
        bestlo=max(bestlo,rawlo);besthi=min(besthi,rawhi)
        if not ZERO<bestlo<=besthi:
            raise Refusal('D24O incompatible complete-partition intervals')
        split_history.append({'step':step+1,'axis':axis,'parent_y':[[str(a),str(z)] for a,z in parent],
                              'parent_interval':list(before),'children_interval':list(after)})
        if verbose and (step+1)%20==0:
            print('D24O SPLITS',step+1,'bounds',float(bestlo*pre['pone'][0]),float(besthi*pre['pone'][1]),flush=True)
    if sum((v[0] for v in leaves.values()),ZERO)!=ONE:raise Refusal('D24O final exact product Beta mass incomplete')
    rawlo=sum((v[1] for v in leaves.values()),ZERO);rawhi=sum((v[2] for v in leaves.values()),ZERO)
    bestlo=max(bestlo,rawlo);besthi=min(besthi,rawhi)
    if not ZERO<bestlo<=besthi:raise Refusal('D24O no valid final source interval')
    lo=_snap_outward(bestlo*pre['pone'][0],den=10**30)
    hi=_snap_outward(besthi*pre['pone'][1],True,den=10**30)
    packed='\n'.join('|'.join(f'{a}/{z}' for a,z in axes)+':'+str(v[0])
                     for axes,v in sorted(leaves.items())).encode()
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
       'decision':'ABSTAIN_OUTSIDE_FROZEN_SYNTHETIC_TERMINAL_CARDINALITY',
       'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
       'observations_sha256':digest([e.to_dict() for e in epochs]),
       'history_key':'1_births_survive_1_late','base_grid':base_grid,'max_splits':max_splits,
       'curvature_slices':curvature_slices,'joint_newborn_taylor':joint_newborn_taylor,
       'local_newborn_curvature':local_newborn_curvature,
       'local_newborn_curvature_count':len(local_caps),'initial_cells':base_grid**4,
       'leaf_count':len(leaves),'total_evaluations':evaluations,
       'exact_initial_parent_newborn_Beta_mass':str(sum((v[0] for v in leaves.values()),ZERO)),
       'split_history':split_history,'partition_sha256':hashlib.sha256(packed).hexdigest(),
       'local_split_priority_is_only_compute_policy':True,
       'source_original_population_four_outcome_normalized':True,
       'source_old_survivor_newborn_STAY_MERGE':True,
       'source_four_site_group_Gibbs_normalized':True,
       'source_extent_field_site_and_shared_nuisance_preserved':True,
       'source_missing_A_no_zero_count_likelihood':True,
       'source_second_epoch_B_gaussian_mark_025':True,
       'inherited_D24M_conditional_child_Beta_Taylor':True,
       'inherited_positive_Gaussian_exp_lemmas_required':True,
       'exact_y_sqrt_W_Beta_cells_disjoint':True,
       'complete_partition_intersection_only':True,
       'second_epoch_tightened_terms':sum(v[3] for v in leaves.values()),
       'second_epoch_terms':sum(v[4] for v in leaves.values()),
       'cached_full_mixtures':len(cached_old),'cached_mean_mixtures':len(cached_means),
       'cached_joint_centers':len(cached_joint),
       'source_newborn_exact_Beta_cell_moments':joint_newborn_taylor,
       'source_newborn_C2_likelihood_derivative_bound':joint_newborn_taylor,
       'global_curvature':{str(k):str(v) for k,v in global_curv.items()},
       'newborn_curvature':{str(k):str(v) for k,v in global_newborn_curv.items()},
       'continuous_density_lower_exact':str(lo),'continuous_density_upper_exact':str(hi),
       'continuous_density_lower_display':float(lo),'continuous_density_upper_display':float(hi),
       'full_joint_posterior_qualified':False,'real_world_actor_detection_qualified':False}
