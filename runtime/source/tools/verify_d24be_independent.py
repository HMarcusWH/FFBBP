"""D24BE independent numerical/mathematical verifier (no D24BE producer import).

Separate 4096-cell rigorous Beta bounds, integer nth-root binary search,
reversed factor accumulation, and exhaustive 1024-vertex rational count TV.
The inherited FFBBP source-conditional factor routines remain shared premises.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import hashlib,json
from functools import lru_cache
from ffbbp.d24av_survivor_parent_quarter import (
    survivor_axis0_half_cdf_at_parent_quarter,exp_bounds,f,_source_pop_first_bounds,
    mixed_site_intervals,admitted_case,cell_epoch_emission,extent_weight,
    bounded_expectation_by_site,PROTOCOL_SHA,CASES,Refusal,
)
from ffbbp.d24at_birth_cell_envelopes import cell_sites,birth_cell_mass
from ffbbp.d24au_survivor_beta_cells import conditional_survivor_cell_mass,cell_box

S=1<<96
N=4096
TARGET='1_births_survive_no_late'
COUNT={
 '0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
 '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
 '1_births_survive_1_late':2,'1_births_survive_no_late':1,
 '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
 '2_births_two_survive_no_late':2,
}
PARENT={
 'C06_B1_unavailable_unscheduled':'9f8ccc1d5d2f5a7b4ff8d3e5ef35859b1f7a77210bbc413d7c46cec356ea21d6',
 'C08_B1_shift_minus025':'b2264184c99f19b3496afcc7188a63a11f3ad2b2883fd7df2a8fa3c6cbc569d5',
}

def nth_root_floor(z:int,q:int)->int:
    """Completely separate integer-root binary search; no math.sqrt/isqrt."""
    if z<0 or q not in (1,2,4,8):raise ValueError('root domain')
    if z in (0,1) or q==1:return z
    hi=1<<((z.bit_length()+q-1)//q)
    lo=0
    while lo+1<hi:
        mid=(lo+hi)//2
        if mid**q<=z:lo=mid
        else:hi=mid
    return lo if hi**q>z else hi

def power_interval(x:Q,e:Q):
    x=Q(x);e=Q(e)
    if not 0<=x<=1 or e<=0 or e.denominator not in (1,2,4,8):raise ValueError('power domain')
    if x==0:return 0,0
    if x==1:return S,S
    numerator=x.numerator**e.numerator * S**e.denominator
    denominator=x.denominator**e.numerator
    z=numerator//denominator
    lo=nth_root_floor(z,e.denominator)
    hi=lo if (lo**e.denominator)*denominator==numerator else lo+1
    assert (lo**e.denominator)*denominator<=numerator<=hi**e.denominator*denominator
    return lo,hi

def bound_density(x:Q,a:Q,b:Q):
    if x==0 or x==1:return (0,0)
    left=power_interval(x,a-1);right=power_interval(1-x,b-1)
    return left[0]*right[0]//S, (left[1]*right[1]+S-1)//S

@lru_cache(maxsize=12)
def beta_cdf_4096(u:Q):
    a=Q(2)+Q(9)*u;b=Q(11)-Q(9)*u
    assert a+b==13 and a>1 and b>1
    mode=(a-1)/(a+b-2)
    mode_upper=bound_density(mode,a,b)[1]
    total_lower=total_upper=half_lower=half_upper=0
    for k in range(N):
        lx,rx=Q(k,N),Q(k+1,N)
        dl=bound_density(lx,a,b);dr=bound_density(rx,a,b)
        floor=min(dl[0],dr[0]);ceil=max(dl[1],dr[1])
        if lx<=mode<=rx:ceil=max(ceil,mode_upper)
        total_lower+=floor;total_upper+=ceil
        if k<N//2:
            half_lower+=floor;half_upper+=ceil
    if total_lower<=0 or half_lower<=0:raise ValueError('nonpositive exact beta evidence floor')
    return Q(half_lower,total_upper),Q(half_upper,total_lower)

def conditional_child(u_cell:int,child:int):
    def cdf(ix):
        u=Q(ix,8)
        if ix in (0,4,8):
            v=survivor_axis0_half_cdf_at_parent_quarter(ix//2)
        else:
            v=beta_cdf_4096(u)
        return v
    left=cdf(u_cell);right=cdf(u_cell+1)
    if left[0]<right[1]:raise ValueError('MLR not separated')
    return (right[0],left[1]) if child==0 else (1-left[1],1-right[0])

def source_history_independent(root:Path,case:str):
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if hashlib.sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA or case not in CASES:
        raise ValueError('source changed')
    _,model,protocol,obs=admitted_case(proto,case)
    base=model.group.base
    factor_group=sum(map(f,base.group_event_weights),Q(0))**2
    fp={}
    # distinct factoring: cache the later sensor expectation only by final f,
    # response-cell and inherited site/extent, then sum initial states and
    # field transition weights from the outside.
    later={}
    for lastfield in (0,1):
        for old_site,old_ext,child0,child1 in product((0,1),repeat=4):
            child=(child0,child1)
            possible,response=mixed_site_intervals(base,lastfield,cell_box(child),1,(old_site,),False)
            e={}
            for new_site in possible:
                ls=us=Q(0)
                for new_extent in (0,1):
                    weight=extent_weight(model,new_site,(new_extent,),1,(old_ext,))
                    ll=cell_epoch_emission(model,protocol,obs[1],response,new_site,(new_extent,))
                    ls+=weight*ll[0];us+=weight*ll[1]
                e[new_site]=(ls,us)
            later[(lastfield,old_site,old_ext,child)]=bounded_expectation_by_site(possible,e)
    temp={}
    for firstfield in (0,1):
        for parent0,parent1 in product(range(8),range(2)):
            qbirth=Q(3)*Q(parent0+1,8)**2-Q(2)*Q(parent0+1,8)**3 - (
                Q(3)*Q(parent0,8)**2-Q(2)*Q(parent0,8)**3)
            b1=birth_cell_mass(1,parent1)
            parent=(((Q(parent0,8),Q(parent0+1,8)),(Q(parent1,2),Q(parent1+1,2))),)
            prior_sites,gain=cell_sites(base,firstfield,parent,False)
            for site0 in (0,1):
                surv=f(base.survival_by_site[site0]);lam=f(base.birth_rate)
                gamma=f(base.population_coupling)
                expo=exp_bounds(gamma)
                ev=(surv/(1+lam+surv*lam*(expo[1]-1)),
                    surv/(1+lam+surv*lam*(expo[0]-1)))
                for ext0 in (0,1):
                    old=cell_epoch_emission(model,protocol,obs[0],gain,(site0,),(ext0,))
                    extent=f(model.extent_initial_by_site[site0][ext0]);site_prob=prior_sites[(site0,)]
                    common=(qbirth*b1[0]*site_prob[0]*extent*old[0]*ev[0],
                            qbirth*b1[1]*site_prob[1]*extent*old[1]*ev[1])
                    for secondfield in (0,1):
                        sl=su=Q(0)
                        for child0,child1 in product((0,1),repeat=2):
                            c0=conditional_child(parent0,child0)
                            c1=conditional_survivor_cell_mass(1,parent1,child1)
                            lk=later[(secondfield,site0,ext0,(child0,child1))]
                            sl+=c0[0]*c1[0]*lk[0]
                            su+=c0[1]*c1[1]*lk[1]
                        pair=(firstfield,secondfield)
                        prev=temp.get(pair,(Q(0),Q(0)))
                        temp[pair]=(prev[0]+common[0]*sl,prev[1]+common[1]*su)
    pop=_source_pop_first_bounds(base)[1]
    for pair,span in temp.items():
        first,last=pair
        fac=f(base.field_initial[first])*f(base.field_transition[first][last])*factor_group
        fp[f'{first},{last}']=(fac*pop[0]*span[0],fac*pop[1]*span[1])
    if set(fp)!={'0,0','0,1','1,0','1,1'}:raise ValueError('missing field paths')
    return sum((span[0] for span in fp.values()),Q(0)),sum((span[1] for span in fp.values()),Q(0)),fp

def verify(root:Path,cert:dict)->dict:
    if cert.get('schema')!='FFBBP_D24BE_SOURCE_CONDITIONAL_K1_EIGHTH_REFINEMENT_V1':
        raise ValueError('wrong independent reviewer schema')
    case=cert['case_id']
    if case not in PARENT or cert.get('beta_grid')!=2048 or cert.get('root_precision_bits')!=80:
        raise ValueError('unadmitted case/grid/precision')
    if set(cert.get('parent_CDF_enclosures',{}))!=set(map(str,range(9))):
        raise ValueError('incorrect CDF endpoint set')
    oldpath=root/'evidence/d24ax_two_survivor_tensor'/f'{case}.D24AX_CERT.json'
    if hashlib.sha256(oldpath.read_bytes()).hexdigest()!=PARENT[case]:raise ValueError('untrusted original cert')
    old=json.loads(oldpath.read_bytes())
    if cert.get('parent_D24AX_cert_sha256')!=PARENT[case] or cert['claim']!='SOFT_ONLY' or cert['classification']!='PRIVATE':
        raise ValueError('forged source/claim identity')
    for k,v in {'source_instruction_DAG_fully_proved':False,'continuous_vs_q2_count_TV_one_percent_certified':False,
       'continuous_atomic_full_W_TV_small':False,'no_genuine_source_or_clock_calibration':True,
       'full_B001_B068_new_acceptances':0,'github_or_lean_used':False,'operational_actor_or_causal_claim_allowed':False}.items():
        if cert.get(k)!=v:raise ValueError('forged capability '+k)
    # Strict cross-check: narrower independent density/CDF envelopes are contained
    # in the D24BE producer's seventh-root-source envelopes.
    for i in range(1,8):
        u=Q(i,8)
        producer=cert['parent_CDF_enclosures'][str(i)]
        independent=beta_cdf_4096(u) if i not in (4,) else survivor_axis0_half_cdf_at_parent_quarter(2)
        if not Q(producer[0])<=independent[0]<=independent[1]<=Q(producer[1]):
            raise ValueError('independent CDF not contained in producer enclosure '+str(i))
    lo,hi,pair=source_history_independent(root,case)
    raw=cert['source_history_raw']
    if not (Q(raw['lower_exact'])<=lo<=hi<=Q(raw['upper_exact'])):
        raise ValueError('independent history not nested in producer')
    for k,(pl,pu) in pair.items():
        stored=raw['field_pair_terms'][k]
        if not Q(stored['lower_exact'])<=pl<=pu<=Q(stored['upper_exact']):
            raise ValueError('field pair mismatch '+k)
    parent_hist={h['history']:h for h in old['history_intervals']}
    newhist={h['history']:h for h in cert['history_intervals']}
    if len(newhist)!=10 or set(newhist)!=set(parent_hist):raise ValueError('incomplete ten histories')
    for name in parent_hist:
        prev=parent_hist[name];now=newhist[name]
        if now['terminal_count']!=COUNT[name]:raise ValueError('changed count assignment')
        if name!=TARGET and now!=prev:raise ValueError('historical interval was changed')
    l=max(Q(parent_hist[TARGET]['lower_exact']),Q(raw['lower_exact']))
    u=min(Q(parent_hist[TARGET]['upper_exact']),Q(raw['upper_exact']))
    if not 0<l<=u:raise ValueError('inconsistent source')
    if (Q(newhist[TARGET]['lower_exact']),Q(newhist[TARGET]['upper_exact']))!=(l,u):
        raise ValueError('missing intersection')
    target_low,target_high=l,u
    masses=[(Q(newhist[name]['lower_exact']),Q(newhist[name]['upper_exact']),COUNT[name])
            for name in sorted(newhist)]
    if cert.get('finite_q2_count_posterior_exact')!=old['finite_q2_count_posterior_exact']:
        raise ValueError('modified q2 reference')
    lower_mass=sum((span[0] for span in masses),Q(0))
    upper_mass=sum((span[1] for span in masses),Q(0))
    if Q(cert.get('evidence_lower_exact','-1'))!=lower_mass or Q(cert.get('evidence_upper_exact','-1'))!=upper_mass:
        raise ValueError('incorrect evidence envelope')
    ref=[Q(p) for p in old['finite_q2_count_posterior_exact']]
    if sum(ref)!=1:raise ValueError('q2 baseline changed')
    worst=Q(0);count_winner=None;side=None
    # Exhaustive enumeration = a distinct derivation, rather than relying on monotone identity.
    for mask in range(1<<10):
        sums=[Q(0),Q(0),Q(0)]
        for i,(l,u,k) in enumerate(masses):sums[k]+=u if mask>>i&1 else l
        denom=sum(sums)
        if denom<=0:raise ValueError('nonpositive evidence')
        cand=max((abs(sums[k]/denom-ref[k]),k) for k in range(3))
        if cand[0]>worst:
            worst=cand[0];count_winner=cand[1]
    if worst!=Q(cert['new_TV_upper_exact']):raise ValueError('TV vertex mismatch')
    if cert.get('count_TV_improved')!=(worst<Q(old['D24AX_count_TV_upper_exact'])):
        raise ValueError('forged improvement state')
    for side in ('lower','upper'):
        tag=side+'_strictly_improved'
        actually=(target_low>Q(parent_hist[TARGET]['lower_exact'])) if side=='lower' else (target_high<Q(parent_hist[TARGET]['upper_exact']))
        if cert.get('source_history_intersection',{}).get(tag)!=actually:
            raise ValueError('source improvement flag wrong')
    if Q(cert['parent_D24AX_TV_upper_exact'])!=Q(old['D24AX_count_TV_upper_exact']):
        raise ValueError('historical TV mismatch')
    if worst>Q(old['D24AX_count_TV_upper_exact']):raise ValueError('bound not conservative')
    return {'schema':'FFBBP_D24BE_INDEPENDENT_4096_GRID_AND_EXHAUSTIVE_VERTICES_V1',
      'case_id':case,'verified':True,'source_CDF_4096_inside_producer_2048':True,
      'independent_source_history_enclosed':True,
      'field_pairs_independently_reassembled':4,
      'all_1024_vertices_enumerated':True,
      'posterior_count_TV_upper_exact':str(worst),
      'numeric_improvement':str(Q(old['D24AX_count_TV_upper_exact'])-worst),
      'shared_inherited_source_factor_primitives_still_unproved_instructionwise':True,
      'classification':'PRIVATE','claim':'SOFT_ONLY'}
