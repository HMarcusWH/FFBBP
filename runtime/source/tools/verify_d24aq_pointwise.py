"""Second implementation: audit original source outputs and semantic factors.

Does not import the novel high precision D24AQ evaluator; independently checks
source SHA, support, Beta parameters, source float results, and common nuisance.
Still not a general interval proof or formal theorem checker.
"""
from __future__ import annotations
import argparse, hashlib, json
from fractions import Fraction as F
from pathlib import Path
from mpmath import mp
from ffbbp.b017_build3_source_bounds import admitted_case, CASE_SHAS, PROTOCOL_SHA
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from ffbbp.e7_e3g_d4_two_epoch_reference import exact_real_evidence_density_floor, fixed_world_any_epoch_binary64_subcertificate

class Refusal(ValueError):pass

EXPECTED={
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
 'ffbbp/variable_group.py':'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c',
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'ffbbp/e7_e3g_selected_gaussian.py':'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/b017_build3_source_bounds.py':'3a2985f8713edb2c35b45a019cc0192cb0ee3eca47b9f9cccb15560965a4858e',
}
CASES={'C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'}
HISTORIES={
 '0_births_0_late':(0,0,0),'0_births_1_late':(0,0,1),'0_births_2_late':(0,0,2),
 '1_births_extinct_1_late':(1,0,1),'1_births_extinct_no_late':(1,0,0),
 '1_births_survive_1_late':(1,1,1),'1_births_survive_no_late':(1,1,0),
 '2_births_extinct_no_late':(2,0,0),'2_births_one_survive_no_late':(2,1,0),
 '2_births_two_survive_no_late':(2,2,0)}


def _must(cond, msg):
    if not cond:raise Refusal(msg)


def world_from_manifest(r):
    _must(isinstance(r,dict) and set(r)=={'field','next_birth_ordinal','entities','partition','extents'},'world schema')
    ents=[]
    for z in r['entities']:
        _must(set(z)=={'id','site','weights_binary64_hex'},'entity schema')
        w=[]
        for h in z['weights_binary64_hex']:
            _must(isinstance(h,str) and len(h)<128 and h.startswith('0x'),'W hex schema')
            v=float.fromhex(h)
            _must(0<v<1 and v.hex()==h, 'W not canonical strict interior')
            w.append(v)
        _must(len(w)==2,'B017 two response weights')
        ents.append((z['id'],z['site'],tuple(w)))
    world=((r['field'],r['next_birth_ordinal'],tuple(ents),tuple(tuple(x) for x in r['partition'])),
           tuple(tuple(x) for x in r['extents']))
    return world


def _r(x):
    if type(x) is int:return F(x)
    if type(x) is float:return F.from_float(x)
    raise Refusal('Beta shapes must originate in source binary64')


def _check_beta_shape(source_model,old,new,witness):
    prev={} if old is None else {i:w for i,s,w in old[0][2]}
    given=witness['beta_shapes']
    expected=[]
    for i,site,weights in new[0][2]:
        for k in range(2):
            a=_r(source_model.group.beta_initial[k][0]);b=_r(source_model.group.beta_initial[k][1]);
            if i in prev:
                u=_r(prev[i][k]);kappa=_r(source_model.group.persistence[k]);a+=kappa*u;b+=kappa*(1-u)
            expected.append((i,k,a,b,'SURVIVOR' if i in prev else 'BIRTH'))
    _must(len(given)==len(expected),'incorrect number of Beta coordinates')
    for (i,k,ea,eb,which),row in zip(expected,given):
        _must(len(row)==5 and row[0]==i and row[1]==k and row[4]==which,'Beta conditional shape identity')
        for reported,correct in zip(row[2:4],(ea,eb)):
            _must(abs(mp.mpf(reported)-(mp.mpf(correct.numerator)/correct.denominator))<mp.mpf('1e-17'),
                  'Beta source shapes incorrect')


def _check_nuisance(z,ep,profile,exact_value):
    rows=z['per_sign_joint'];_must(len(rows)==3,'all 3 nuisance signs required')
    r=_r(profile.shared_state_probability)
    weights={0:1-r,-1:r/2,1:r/2}
    expected_sensors={op.sensor_id for op in ep.epoch.opportunities}
    sums=[]; sensor_sums={src:mp.zero for src in expected_sensors}
    for row,sign in zip(rows,(0,-1,1)):
        _must(row['sign']==sign,'nuisance signs ordered once')
        s=row['sensor_likelihoods'];_must(set(s)==expected_sensors,'sensor omission in nuisance')
        for op in ep.epoch.opportunities:
            if ep.status(op.sensor_id)=='UNAVAILABLE':_must(mp.mpf(s[op.sensor_id])==1,'unscheduled sensor must be factor one')
        product=mp.fprod(mp.mpf(v) for v in s.values())
        _must(abs(product-mp.mpf(row['likelihood_given_sign']))<mp.mpf('1e-55'),'joint sensor nuisance product mismatch')
        mass=mp.mpf(weights[sign].numerator)/weights[sign].denominator
        sums.append(mass*product)
        for src in expected_sensors:sensor_sums[src]+=mass*mp.mpf(s[src])
    coupled=mp.fsum(sums)
    _must(abs(coupled-exact_value)<mp.mpf('1e-54'),'source Janossy nuisance weighted sum')
    naive=mp.fprod(sensor_sums.values())
    return abs(coupled-naive)


def verify(witness_path,protocol_path):
    mp.dps=90
    raw=Path(witness_path).read_bytes();v=json.loads(raw)
    _must(set(v['source_anchors_sha256'])==set(EXPECTED)|{'ffbbp/d24aq_pointwise_integrand.py'},'source anchor collection')
    for file,sha in EXPECTED.items():
        _must(v['source_anchors_sha256'][file]==sha,'incorrect claimed parent source hash '+file)
        _must(hashlib.sha256(Path(file).read_bytes()).hexdigest()==sha,'underlying source changed '+file)
    independent_path='ffbbp/d24aq_pointwise_integrand.py'
    _must(hashlib.sha256(Path(independent_path).read_bytes()).hexdigest()==v['source_anchors_sha256'][independent_path], 'high precision file hash')
    _must(v['schema']=='FFBBP_D24AQ_POINTWISE_ORIGINAL_B017_INTEGRAND_AUDIT_V1','witness schema')
    _must(v['source_protocol_sha256']==PROTOCOL_SHA and hashlib.sha256(Path(protocol_path).read_bytes()).hexdigest()==PROTOCOL_SHA,'frozen protocol mismatch')
    _must(v['claim']=='SOFT_ONLY' and v['source_continuous_integration_certified'] is False and v['source_to_global_interval_inclusion_proved'] is False,'forbidden promotion')
    _must(len(v['cases'])==2 and set(x['case_id'] for x in v['cases'])==CASES,'frozen cases')
    total=0;groups=set();maxrel=mp.zero;max_sign_difference=mp.zero
    min_inclusion_margin=None;included_intervals=0
    for case in v['cases']:
        id=case['case_id'];c,m,p,ep=admitted_case(protocol_path,id)
        _must(case['observation_sha256']==CASE_SHAS[id] and case['source_model_sha256']==m.model_digest,'wrong source case or model')
        _must(case['history_classes_tested']==10 and case['pointwise_scenarios']==20,'case count incorrect')
        expected_floor=exact_real_evidence_density_floor(m,ep,p)['lower_exact']
        _must(F(case['inherited_exact_real_evidence_floor_fraction'])==F(expected_floor)>0,'inherited exact-positive density denominator')
        used=set()
        for row in case['samples']:
            hist=row['history'];variant=row['variant']
            _must(hist in HISTORIES and variant in ('q1_source_support','off_quadrature_continuous_W'),'invalid history or variant')
            _must((hist,variant) not in used,'repeated history sample')
            used.add((hist,variant));groups.add(row['event0']);groups.add(row['event1'])
            a=world_from_manifest(row['world0']);b=world_from_manifest(row['world1'])
            m.validate_world(a);m.validate_world(b)
            n0,survive,late=HISTORIES[hist]
            _must(len(a[0][2])==n0 and len(set(i for i,s,w in a[0][2])&set(i for i,s,w in b[0][2]))==survive and b[0][1]-a[0][1]==late, 'history support mismatch')
            _check_beta_shape(m,None,a,row['epoch0']);_check_beta_shape(m,a,b,row['epoch1'])
            factors={'T0':m.transition_density(None,a,row['event0']),'T1':m.transition_density(a,b,row['event1']),
              'Y0_A':selected_epoch_likelihood(m,a,ep[0],p,'A'),
              'Y1_A':selected_epoch_likelihood(m,b,ep[1],p,'A'),
              'Y0_B':selected_epoch_likelihood(m,a,ep[0],p,'B'),
              'Y1_B':selected_epoch_likelihood(m,b,ep[1],p,'B')}
            _must(set(row['source_factors_binary64_hex'])==set(factors),'source factor list incomplete')
            for k,val in factors.items():
                _must(row['source_factors_binary64_hex'][k]==float(val).hex(),'source factor hex mismatch: '+k)
                err=mp.mpf(row['factor_differences_relative'][k])
                _must(0<=err<mp.mpf('1e-12'),'pointwise differential over budget')
                maxrel=max(maxrel,err)
            joint0=mp.mpf(row['source_pointwise_path_density'])
            _must(joint0>0,'source sample path zero or negative')
            for t,ep0,physical in ((0,ep[0],a),(1,ep[1],b)):
                claimed=row[f'epoch{t}_inherited_fixedW_Janossy_interval']
                recomputed=fixed_world_any_epoch_binary64_subcertificate(m,ep0,p,physical)
                _must(claimed==recomputed, 'invalid original fixed-W rational interval record')
                _must(F(claimed['true_fixed_binary_W_density_lower_exact'])>0,'nonpositive source Janossy interval')
                _must(F(claimed['true_fixed_binary_W_density_upper_exact'])>=F(claimed['true_fixed_binary_W_density_lower_exact']),'reversed Janossy interval')
                z=row[f'epoch{t}_nuisance']
                # Independently reconstruct the shared-sign sensor mixture and
                # refuse the product-of-marginals surrogate.
                rows=z['per_sign_joint'];share=_r(p.shared_state_probability)
                weights={0:1-share,-1:share/2,1:share/2}
                expected=mp.fsum(mp.mpf(weights[r['sign']].numerator)/weights[r['sign']].denominator*mp.mpf(r['likelihood_given_sign']) for r in rows)
                # Independent 90-digit conditional source factor must lie in
                # inherited, directed-rational source-Janossy interval for
                # this exact binary64 physical world. The fractions below
                # are never rounded via float/decimal string.
                fl=F(claimed['true_fixed_binary_W_density_lower_exact'])
                fu=F(claimed['true_fixed_binary_W_density_upper_exact'])
                lower=mp.mpf(fl.numerator)/fl.denominator
                upper=mp.mpf(fu.numerator)/fu.denominator
                _must(lower<=expected<=upper,'high precision independent original Janossy not within inherited interval')
                margin=min(expected-lower,upper-expected)
                min_inclusion_margin=margin if min_inclusion_margin is None else min(min_inclusion_margin,margin)
                included_intervals+=1
                if t==0: ysource=factors['Y0_A']
                else:ysource=factors['Y1_A']
                _must(abs(expected-mp.mpf(ysource))<=mp.mpf('1e-12')*max(mp.mpf(ysource),mp.mpf('1e-50')),'source-Janossy mismatch from independent signs')
                sign_gap=_check_nuisance(z,ep0,p,expected)
                if t==1:max_sign_difference=max(max_sign_difference,sign_gap)
            total+=1
        _must(used=={(h,v) for h in HISTORIES for v in ('q1_source_support','off_quadrature_continuous_W')},'history coverage incomplete')
    _must(groups>=set(['MERGE','SPLIT','STAY']),'dynamic groups not covered')
    _must(max_sign_difference>mp.mpf('1e-9'),'actual original marked shared-nuisance dependence witness absent')
    _must(total==40,'total path count mismatch')
    _must(included_intervals==80,'inherited source interval count must be 80')
    return {'schema':'FFBBP_D24AQ_INDEPENDENT_STRUCTURAL_REVIEW_V1','decision':'PASS_SCOPED_POINTWISE_SOURCE_SEMANTICS_ONLY',
       'sample_count':total,'source_cases':2,'original_history_classes_each':10,'source_code_pins':len(EXPECTED),
       'max_relative_error_recorded':mp.nstr(maxrel,24),'shared_nuisance_nonfactorization_witness':mp.nstr(max_sign_difference,32),
       'all_80_independent_mpmath_values_inside_inherited_rational_source_intervals':True,
       'source_rational_interval_inclusions_checked':included_intervals,
       'minimum_interval_inclusion_margin':mp.nstr(min_inclusion_margin,30),
       'full_continuous_beta_error_certified':False,'operational_authorization':False,
       'witness_sha256':hashlib.sha256(raw).hexdigest()}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--witness',required=True);ap.add_argument('--protocol',default='evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json');ap.add_argument('--output',required=True)
    args=ap.parse_args();out=verify(args.witness,args.protocol)
    Path(args.output).write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print(out['decision'],out['sample_count'],'source cases',out['source_cases'])

if __name__=='__main__':main()
