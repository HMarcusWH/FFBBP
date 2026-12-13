"""Independent D24BJ read-only reviewer. No D24BJ / D24BH producer imports.

Uses the older separately implemented 192-bit R interval toolkit and independent
finite Beta-integral normalization. Handles 2-origin genuine source records and
a distinct synthetic 3-origin, two-mark point-process experiment. SOFT_ONLY.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
from hashlib import sha256
from math import comb, isqrt
import itertools, json
from tools.verify_d24bi_independent import R,q,pi_r,neg_exp,exp_r,norm_mark,epoch_measure,source_profile,Reject,Z,O,S

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
W0=(Q(1,3),Q(1,4));W1=(Q(1,4),Q(1,4))
SCHEMA='FFBBP_D24BJ_INDEPENDENT_SURVIVOR_JANOSSY_REVIEW_V1'
CLAIM='PRIVATE_SOFT_ONLY_POINTWISE_AND_SYNTHETIC_CONDITIONAL_ONLY'


def root_pow(x,e):
    x=q(x);e=q(e)
    if e.denominator==1:return x**e.numerator
    if e.denominator!=2:raise Reject('unproved fractional exponent')
    n,d=isqrt(x.numerator),isqrt(x.denominator)
    if n*n!=x.numerator or d*d!=x.denominator:raise Reject('nonrational Beta root')
    return Q(n,d)**e.numerator


def beta_normalizer_by_integration(a,b):
    # Different from the producer's rising-factorial expression: normalize
    # by the complete binomial antiderivative on [0,1] exactly.
    a=q(a);b=q(b)
    if b.denominator!=1 or b<1 or a<=0:raise Reject('not a rational polynomial Beta family')
    area=sum(((-1)**k*comb(int(b)-1,k)/(a+k) for k in range(int(b))),Q(0))
    if area<=0:raise Reject('nonpositive complete Beta integral')
    return 1/area


def beta_density_ref(a,b,x):
    return beta_normalizer_by_integration(a,b)*root_pow(x,q(a)-1)*(1-q(x))**(q(b)-1)


def beta_cdf_ref(a,b,x):
    a=q(a);b=q(b);x=q(x)
    if not 0<=x<=1:raise Reject('CDF point outside support')
    return beta_normalizer_by_integration(a,b)*sum(
      ((-1)**k*comb(int(b)-1,k)*root_pow(x,a+k)/(a+k) for k in range(int(b))),Q(0)) if x>0 else Q(0)


def two_epoch_survival(model,profile,epochs,choice):
    f0,f1,s0,s1=(choice[k] for k in ('f0','f1','site0','site1'))
    b=model.group.base
    lam=q(b.birth_rate);g=q(b.population_coupling);p=q(b.survival_by_site[s0]);
    norm0=O+R.point(lam)+R.point(lam*lam/2)*exp_r(g)
    norm1=R.point((1-p)*(1+lam)+p)+R.point(p*lam)*exp_r(g)
    group=R.point(sum((q(z) for z in b.group_event_weights),Q(0)))
    prior_b=beta_density_ref(Q(2),Q(2),W0[0])*beta_density_ref(Q(5,2),Q(2),W0[1])
    shapes=tuple((q(a)+q(k)*w,q(bb)+q(k)*(1-w)) for (a,bb),k,w in zip(model.group.beta_initial,model.group.persistence,W0))
    if shapes!=((Q(5),Q(8)),(Q(9,2),Q(8))):raise Reject('source survivor shapes differ')
    surviv_b=beta_density_ref(*shapes[0],W1[0])*beta_density_ref(*shapes[1],W1[1])
    for i,(a,bb) in enumerate(shapes):
        expected=[str(beta_cdf_ref(a,bb,x)) for x in (Q(1,16),Q(1,9),Q(1,4))]
        if expected!=choice['conditional_beta_CDF_at_1_16_1_9_1_4'][i]:
            raise Reject('conditional Beta CDF differs from independent antiderivative')
    if str(surviv_b)!=choice['conditional_beta_density_exact'] or str(prior_b)!=choice['prior_beta_density_exact']:
        raise Reject('point Beta density not independently normalized')
    def sp(field,orig,dest,weights,birth):
        r=sum((q(v)*x for v,x in zip(b.field_values[field],weights)),Q(0))
        t=q(b.field_motion_gain)*r
        row=b.birth_site if birth else b.motion_transition[orig]
        ww=[R.point(q(row[0]))*exp_r(-t),R.point(q(row[1]))*exp_r(t)]
        return ww[dest].divide(ww[0]+ww[1]).positive(),r
    # Build factors in a different order from the D24BJ producer.
    spat1,response1=sp(f1,s0,s1,W1,False)
    spat0,response0=sp(f0,0,s0,W0,True)
    r1=R.point(q(b.field_transition[f0][f1]))*group*R.point(surviv_b)*spat1*R.point(q(model.extent_transition_by_site[s1][0][1]))*R.point(p).divide(norm1)
    r0=R.point(q(b.field_initial[f0]))*group*R.point(prior_b)*spat0*R.point(q(model.extent_initial_by_site[s0][0]))*R.point(lam).divide(norm0)
    e0,_=epoch_measure(model,profile,epochs[0],f0,s0,0,response0,True)
    e1,_=epoch_measure(model,profile,epochs[1],f1,s1,1,response1,True)
    return (e1*r1*e0*r0).positive()


def synthetic_two_return(model,profile,choice):
    f,s0,s1=(choice[k] for k in ('field','site_a','site_b'))
    w=W1;gain=q(model.field_return_gain)
    response=sum((q(v)*v0 for v,v0 in zip(model.group.base.field_values[f],w)),Q(0))
    rho=q(profile.shared_state_probability)
    ans=Z
    for u,pu in ((1,rho/2),(-1,rho/2),(0,1-rho)):
        vals=[]
        for sid in ('B','A'):
            s=model.observation.sensors[sid];profile_s=profile.sensors[sid]
            gs=1+u*q(profile_s.relative_count_gain)
            r=[R.point(gs*q(s['clutter_rate']))]
            r.extend([R.point(gs*q(s['rates'][site*2+e]))*exp_r(gain*response)
                     for site,e in ((s0,0),(s1,1))])
            mass=r[0]+r[1]+r[2]
            void=R(neg_exp(Q(mass.high,S)).low,neg_exp(Q(mass.low,S)).high)
            if sid=='A':
                vals.append((R.point(q(profile_s.report_empty))*void).positive())
                continue
            # Factorized source Poisson superposition is algebraically equal
            # to all nine origin assignments. Unlike producer, never loops
            # over a Cartesian product of origin indices.
            factors=[]
            for y in (Q(-1,4),Q(1,4)):
                components=[]
                for k in range(3):
                    if k==0:mu=s['clutter_mean'][0];var=s['clutter_covariance'][0][0]
                    else:
                        site,ex=((s0,0),(s1,1))[k-1];index=2*site+ex
                        mu=s['means'][index][0];var=s['covariances'][index][0][0]
                    components.append(r[k]*norm_mark(y,q(mu)+u*q(profile_s.mark_bias[0]),var))
                factors.append(components[2]+components[0]+components[1])
            vals.append((R.point(q(profile_s.report_nonempty))*void*factors[1]*factors[0]).positive())
        ans=ans+R.point(pu)*vals[0]*vals[1]
    return ans.positive()


def inspect(root,cert_dir,case):
    root=Path(root);cert_dir=Path(cert_dir)
    model,profile,epochs,proto,case_sha=source_profile(root,case)
    cert=json.loads((cert_dir/(case+'.D24BJ_CERT.json')).read_text())
    if cert.get('schema')!='FFBBP_D24BJ_SURVIVOR_EXACT_REAL_SOURCE_V1' or cert.get('claim')!=CLAIM or cert.get('case')!=case:
        raise Reject('wrong source-conditional certificate')
    if cert.get('source_protocol_sha256')!=proto or cert.get('source_case_sha256')!=case_sha:
        raise Reject('unapproved case or protocol hash')
    if not cert.get('pointwise_not_integrated_history') or not cert.get('synthetic_two_marks_not_observations'):
        raise Reject('unjustified inferred observation')
    for field in ('full_survivor_Beta_Markov_grid_certified','full_source_float_rounding_certified',
      'full_original_source_instruction_DAG_proved','full_multi_origin_HGCO_runtime_qualified',
      'count_TV_bound_upgraded','full_continuous_W_TV_certified','real_source_rights_or_operational_authority'):
        if cert.get(field) is not False:raise Reject('forged enhanced mathematical/operational claim')
    if cert.get('new_original_B001_B068_full_acceptances')!=0:raise Reject('promoted original backlog')
    file_sha=cert.get('source_file_sha256',{})
    MUST=('ffbbp/continuous_influence.py','ffbbp/gaussian_group_bridge.py','ffbbp/e7_e3g_selected_gaussian.py',
       'ffbbp/d24bi_positive_path_audit.py','ffbbp/d24bh_zero_birth_factor_audit.py')
    if not all(x in file_sha for x in MUST):raise Reject('missing source provenance')
    for k,v in file_sha.items():
        p=root/k
        if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=v:
            raise Reject('mutated source file '+k)
    if len(cert.get('survivor_point_paths',[]))!=16 or len(cert.get('synthetic_two_target_two_return',[]))!=8:
        raise Reject('missing frozen path density witness')
    old_support=set();reviewed=[]
    for item in cert['survivor_point_paths']:
        k=tuple(item[x] for x in ('f0','f1','site0','site1'))
        if any(type(x)!=int or x not in (0,1) for x in k) or k in old_support:
            raise Reject('missing/duplicated survivor path')
        old_support.add(k)
        if item.get('initial_weight')!=['1/3','1/4'] or item.get('survivor_weight')!=['1/4','1/4']:
            raise Reject('substituted survivor weight')
        x=two_epoch_survival(model,profile,epochs,item)
        from fractions import Fraction as F
        l,h=(F(z) for z in item['positive_survivor_density'])
        a,b=x.bounds_q()
        if not (0<l<=a<=b<=h and h-l<F(1,10**23)):
            raise Reject('independent survivor density escapes source enclosure')
        reviewed.append({'f0':k[0],'f1':k[1],'site0':k[2],'site1':k[3],
          'independent_lower':str(a),'independent_upper':str(b)})
    synthetic=set();origin=[]
    for item in cert['synthetic_two_target_two_return']:
        k=tuple(item[x] for x in ('field','site_a','site_b'))
        if any(type(x)!=int or x not in (0,1) for x in k) or k in synthetic:raise Reject('duplicate synthetic support')
        synthetic.add(k)
        if item.get('synthetic_two_marks')!=['-1/4','1/4'] or item.get('synthetic_not_original_case_data') is not True:
            raise Reject('synthetic proposal mischaracterized')
        if item.get('distinct_source_origins')!=3 or item.get('assignments_per_shared_nuisance')!=9:
            raise Reject('source origin count incorrect')
        if len(item.get('conditional_origin_enumerations',[]))!=3 or any(x.get('origin_count')!=9 for x in item['conditional_origin_enumerations']):
            raise Reject('incomplete nuisance/origin enumeration')
        x=synthetic_two_return(model,profile,item)
        l,h=(Q(z) for z in item['joint_two_sensor_density']);a,b=x.bounds_q()
        if not (0<l<=a<=b<=h and h-l<Q(1,10**22)):
            raise Reject('independent nine-origin density escapes enclosure')
        origin.append({'field':k[0],'site_a':k[1],'site_b':k[2],
          'independent_lower':str(a),'independent_upper':str(b),'nine_source_origins':True})
    if len(old_support)!=16 or len(synthetic)!=8:raise Reject('not every declared fixed path')
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY','case':case,
      'reviewed_survivor_point_paths':16,'reviewed_synthetic_two_mark_scenarios':8,
      'origin_assignments_each':9,'survivor_density_and_CDF_exact_under_fixed_parent_weights':True,
      'independent_intervals_within_producer':True,
      'historical_observations_never_mutated':True,
      'full_history_mass_certified':False,'source_floating_arithmetic_certified':False,
      'count_TV_upper_improved':False,'full_source_DAG_proved':False,
      'survivor_paths':reviewed,'synthetic_origins':origin}

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--source',required=True);ap.add_argument('--cert-dir',required=True);ap.add_argument('--output',required=True)
    a=ap.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    for name in CASES:
        d=inspect(Path(a.source),Path(a.cert_dir),name)
        (out/(name+'.INDEPENDENT_REVIEW.json')).write_text(json.dumps(d,sort_keys=True,indent=2)+'\n')
        print(name,d['reviewed_survivor_point_paths'],d['reviewed_synthetic_two_mark_scenarios'],'PASS')
