"""Independent read-only B017 Build3 certificate reviewer.

No imports from ffbbp or certificate construction helpers. Reviews the locked
protocol and each reported inequality using separate exact rational expressions.
Refuses promotion claims and changed evidence. This is a source-model reviewer,
not a proof of arbitrary Python/float instruction semantics.
"""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from math import isqrt

PINS={'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a',
      'C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161'}
PROTOCOL='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
PARENT='b5d7e9757649be8dee3fdc14dead8b8a2759b7742a071d6a377b320afb5b0ce6'

def stop(reason): raise ValueError('INDEPENDENT_REVIEW_REFUSAL: '+reason)
def q(x):return F.from_float(float(x))
def sq_bounds(x,decimal_scale=10**64):
    k=isqrt((x.numerator*decimal_scale*decimal_scale)//x.denominator)
    lower=F(k,decimal_scale); upper=F(k+1,decimal_scale)
    if lower*lower>x or upper*upper<=x:stop('sqrt correctness')
    return lower,upper

def uniform_bounds():
    lower,upper=sq_bounds(F(3))
    return (((1-1/lower)/2,(1-1/upper)/2),((1+1/upper)/2,(1+1/lower)/2))

def beta_F_bounds(alpha,xx):
    if alpha==F(2):return xx*xx*(3-2*xx),xx*xx*(3-2*xx)
    if alpha==F(5,2):
        slo,shi=sq_bounds(xx)
        coeff=xx*xx*(7-5*xx)/2
        return coeff*slo,coeff*shi
    stop('beta CDF shape')

def independent_mass_bound(original,case):
    b=original['model']['group']['base'];p=original['profile']['sensors'];s=original['model']['observation']['sensors']
    if b['max_live']!=2 or b['max_ever_born']!=2 or b['max_births_per_epoch']!=2:
        stop('original model cap')
    lam=q(b['birth_rate']);eta=q(b['population_coupling'])
    if not F(0)<=eta<1:stop('Gibbs exponent bound domain')
    upper=1+lam+lam*lam/(2*(1-eta))
    fld=[q(z) for z in b['field_initial']]
    trans=[q(z) for z in b['field_transition'][0]]
    if abs(sum(fld)-1)>F(1,10**12) or abs(sum(trans)-1)>F(1,10**12):stop('field normalization')
    field_mass=(fld[0]/sum(fld))*(trans[0]/sum(trans))
    def empty(tag):
        rr=q(s[tag]['clutter_rate']); g=q(p[tag]['relative_count_gain'])
        return q(p[tag]['report_empty'])*(1-rr*(1+g))
    initial_missing=1-max(q(p['A']['report_nonempty']),q(p['A']['report_empty']))
    part={'t0_A_scheduled_missing':initial_missing,'t0_B_active_empty':empty('B'),
          't1_A_active_empty':empty('A')}
    if case.startswith('C06'):
        part['t1_B_unscheduled_unavailable']=F(1)
        if original['epochs'][1]['epoch']['opportunities'][1]['status']!='UNAVAILABLE' or original['epochs'][1]['scheduled_missing_sensors']:
            stop('C06 unscheduled source law')
    else:
        mark=q(original['epochs'][1]['epoch']['opportunities'][1]['marks'][0][0]);mu=q(s['B']['clutter_mean'][0]);bias=q(p['B']['mark_bias'][0]);
        var=q(s['B']['clutter_covariance'][0][0]);rr=q(s['B']['clutter_rate']);gain=q(p['B']['relative_count_gain'])
        scale=1
        while F(scale*scale)<=8*var:scale+=1
        pdf=(1-(abs(mark-mu)+abs(bias))**2/(2*var))/scale
        part['t1_B_one_mark_clutter_origin']=q(p['B']['report_nonempty'])*rr*(1-gain)*(1-rr*(1+gain))*pdf
    actual=field_mass/(upper*upper)
    for v in part.values():actual*=v
    if actual<=0:stop('empty witness no longer positive')
    return actual,upper,field_mass,F(1,upper),part

def review(root:Path,evidence:Path):
    protocol=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if hashlib.sha256(protocol.read_bytes()).hexdigest()!=PROTOCOL:stop('protocol SHA')
    data=json.loads(protocol.read_bytes());idx=json.loads((evidence/'BUILD3_EVIDENCE_INDEX.json').read_text())
    if idx.get('parent_sha256')!=PARENT or idx.get('source_integrands_complete') is not False or idx.get('C06_C08_full_posterior_TV_certified') is not False or idx.get('survivor_quantiles_certified') is not False:stop('index scope promotion')
    if {x['case_id'] for x in idx.get('cases',[])}!=set(PINS) or len(idx['cases'])!=2:stop('case coverage')
    for entry in idx['cases']:
        cid=entry['case_id'];fn=entry['file']
        if not fn.endswith('_build3_partial_numerical_certificate.json') or '..' in fn or '/' in fn:stop('unsafe evidence filename')
        blob=(evidence/fn).read_bytes()
        if hashlib.sha256(blob).hexdigest()!=entry['sha256']:stop('changed certificate digest')
        r=json.loads(blob)
        if r.get('protocol_sha256')!=PROTOCOL or r.get('observation_sha256')!=PINS[cid] or r.get('case_id')!=cid:stop('source identity')
        if r.get('claim')!='SOFT_ONLY' or r.get('handling')!='PRIVATE' or r.get('operational_claim_authorized') is not False:stop('claim promotion')
        for k in ('all_C06_C08_complete_history_integrands_certified','joint_continuous_to_q2_error_certified','survivor_beta_inverse_error_certified','all_source_transcendental_float_operations_bounded'):
            if r.get(k) is not False:stop('unsupported precision promotion')
        source=[z for z in data['cases'] if z['id']==cid]
        if len(source)!=1:stop('case origin')
        low,zup,fmass,pop,parts=independent_mass_bound(source[0],cid)
        factor=r['no_birth_evidence_submeasure']
        if low!=F(factor['positive_evidence_lower_exact']) or zup!=F(factor['Gibbs_no_birth_normalizer_upper_exact']) or fmass!=F(factor['field_F0_to_F0_normalized_path_mass_exact']) or pop!=F(factor['population_no_birth_one_epoch_lower_exact']):stop('independent floor mismatch')
        if parts!={name:F(v) for name,v in factor['factors_exact'].items()}:stop('source factor ancestry')
        if F(r['raw_L1_mass_error_required_for_TV_at_most_1pct'])!=low/100:stop('normalization sensitivity incorrect')
        if r.get('initial_beta_inverse_error_upper')!='1/10000000000000':stop('quantile width')
        records=r['initial_beta_quantile_nodes']
        if len(records)!=4 or {(v['coordinate'],v['node_index']) for v in records}!={(0,0),(0,1),(1,0),(1,1)}:stop('quantile cardinality')
        U=uniform_bounds()
        for rec in records:
            a=F(2) if rec['coordinate']==0 else F(5,2)
            if [F(v) for v in rec['shape']]!=[a,F(2)]:stop('quantile shape')
            centre=F.from_float(rec['source_beta_quantile_float'])
            lo=F(rec['lower_bracket']);hi=F(rec['upper_bracket']);ul,uu=U[rec['node_index']]
            if lo!=centre-F(1,10**13) or hi!=centre+F(1,10**13):stop('quantile bracket not source centered')
            if not beta_F_bounds(a,lo)[1]<ul<=uu<beta_F_bounds(a,hi)[0]:stop('quantile monotone bracketing not justified')
        ancestor=json.loads((root/'evidence/b017_build_stage'/(cid+'_independent_full_q2.json')).read_text())
        if ancestor['source_model_evidence']!=r['source_float_evidence_observed'] or r['source_float_evidence_observed']<=float(low):stop('source parity diagnostic')
    return {'review':'PASS','scope':'EXACT_RATIONAL_NOBIRTH_AND_INITIAL_4_Q2_NODES_ONLY',
      'case_count':2,'continuous_integrand_closed':False,'source_floating_operations_certified':False}

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: python scripts/review_b017_build3_evidence.py SOURCE EVIDENCE')
    print(json.dumps(review(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True))
