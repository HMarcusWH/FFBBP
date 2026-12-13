"""Build3: exact rational scoped certificates + 80dps independent diagnostics.

No claim of a rigorous mpmath binary64 error bound. Frozen case C06/C08 only.
Call from source root: PYTHONPATH=. python scripts/generate_b017_build3_evidence.py DEST
"""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
from math import fsum
from fractions import Fraction as Q

from ffbbp.b017_build3_source_bounds import certificate,admitted_case,CASE_SHAS,dyadic
from ffbbp.b017_independent_conditional_reference import reconstructed_row,independent_epoch_likelihood


def high_precision_no_birth(c, m, profile, case_id):
    import mpmath as mp
    with mp.workdps(90):
        def rational(n):
            q=dyadic(n)
            return mp.mpf(q.numerator)/mp.mpf(q.denominator)
        base=m.group.base
        birth=rational(base.birth_rate); coupling=rational(base.population_coupling)
        p0=1/(1+birth+birth*birth*mp.exp(coupling)/2)
        rho=rational(profile.shared_state_probability)
        vals=[]
        s=c['model']['observation']['sensors']
        pa=c['profile']['sensors']['A'];pb=c['profile']['sensors']['B']
        def exp_no_clutter(sid,sign):
            z=pa if sid=='A' else pb
            cat=s['A'] if sid=='A' else s['B']
            return mp.exp(-rational(cat['clutter_rate'])*(1+sign*rational(z['relative_count_gain'])))
        for sign,prior in ((0,1-rho),(-1,rho/2),(1,rho/2)):
            a0=1-rational(pa['report_nonempty'])+(rational(pa['report_nonempty'])-rational(pa['report_empty']))*exp_no_clutter('A',sign)
            b0=rational(pb['report_empty'])*exp_no_clutter('B',sign)
            a1=rational(pa['report_empty'])*exp_no_clutter('A',sign)
            if case_id.startswith('C06'):
                b1=mp.mpf(1)
            else:
                cat=s['B'];y=rational(c['epochs'][1]['epoch']['opportunities'][1]['marks'][0][0])
                variance=rational(cat['clutter_covariance'][0][0]);mu=rational(cat['clutter_mean'][0])+sign*rational(pb['mark_bias'][0]);
                rate=rational(cat['clutter_rate'])*(1+sign*rational(pb['relative_count_gain']))
                gauss=mp.exp(-(y-mu)**2/(2*variance))/mp.sqrt(2*mp.pi*variance)
                b1=rational(pb['report_nonempty'])*rate*exp_no_clutter('B',sign)*gauss
            vals.append((prior,a0*b0,a1*b1))
        # Independent nuisance index per physical epoch; multiply within each
        # epoch BEFORE sum. Same U is shared by the A/B measurements.
        l0=mp.fsum(p*x for p,x,y in vals)
        l1=mp.fsum(p*y for p,x,y in vals)
        norm=p0*p0*l0*l1
        return mp.nstr(norm,80)


def numeric_no_birth_reference(m,p,epochs):
    prior=reconstructed_row(m)
    masses=[];arcs=0
    for w0,prob in prior.items():
        if w0[0][2]:continue
        e0=independent_epoch_likelihood(m,p,epochs[0],w0)
        for w1,tr in reconstructed_row(m,w0).items():
            if w1[0][2]:continue
            arcs+=1
            e1=independent_epoch_likelihood(m,p,epochs[1],w1)
            masses.append(prob*e0*tr*e1)
    if arcs!=4:raise ValueError('no-birth two-field transition support changed')
    return fsum(masses),arcs


def main(root:Path,dest:Path):
    import mpmath,numpy,scipy
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    dest.mkdir(parents=True,exist_ok=True)
    out=[]
    for cid in CASE_SHAS:
        c,m,p,ep=admitted_case(proto,cid)
        data=json.loads((root/'evidence/b017_build_stage'/(cid+'_independent_full_q2.json')).read_text())
        cert=certificate(proto,cid,float(data['source_model_evidence']))
        numerical,arcs=numeric_no_birth_reference(m,p,ep)
        precision=high_precision_no_birth(c,m,p,cid)
        diff=abs(float(precision)-numerical)
        if numerical <= cert['no_birth_evidence_submeasure']['positive_evidence_lower_decimal']:
            raise ValueError('no-birth finite-q2 source evidence below provable floor')
        if diff>1e-12*max(1,numerical):
            raise ValueError('independent high precision disagrees with finite-q2 no-birth emission')
        cert['additional_no_birth_diagnostic']={
            'source_reconstructed_no_birth_mass_binary64':numerical,
            'independent_mpmath_90dps_exact_dyadic_input_no_birth_mass':precision,
            'absolute_difference_binary64_vs_high_precision_display':diff,
            'no_birth_arc_count':arcs,
            'high_precision_comparison_is_rigorous_roundoff_certificate':False,
            'source_total_finite_q2_evidence':data['source_model_evidence'],
            'no_birth_mass_smaller_than_total':numerical<data['source_model_evidence']}
        blob=(json.dumps(cert,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
        file=dest/(cid+'_build3_partial_numerical_certificate.json')
        file.write_bytes(blob)
        out.append({'case_id':cid,'file':file.name,'sha256':hashlib.sha256(blob).hexdigest(),
         'no_birth_evidence_floor':cert['no_birth_evidence_submeasure']['positive_evidence_lower_decimal'],
         'required_raw_L1_for_TV_at_most_1pct':cert['raw_L1_mass_error_required_for_TV_at_most_1pct'],
         'source_finite_q2_no_birth_mass':numerical,'total_source_finite_q2_evidence':data['source_model_evidence'],
         'inverse_quantile_newborn_nodes_certified':len(cert['initial_beta_quantile_nodes'])})
    receipt={'schema':'FFBBP_BUILD3_SCOPED_NUMERICAL_EVIDENCE_INDEX_V1',
            'date_utc':'2026-10-24','classification':'PRIVATE','claim':'SOFT_ONLY',
            'parent_sha256':'b5d7e9757649be8dee3fdc14dead8b8a2759b7742a071d6a377b320afb5b0ce6',
            'quantile_initial_node_radius':'1/10000000000000',
            'source_integrands_complete':False,'survivor_quantiles_certified':False,
            'C06_C08_full_posterior_TV_certified':False,'cases':out,
            'environment':{'numpy':numpy.__version__,'scipy':scipy.__version__,'mpmath':mpmath.__version__}}
    b=(json.dumps(receipt,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
    (dest/'BUILD3_EVIDENCE_INDEX.json').write_bytes(b)
    return receipt

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: PYTHONPATH=. python scripts/generate_b017_build3_evidence.py DEST')
    r=Path(__file__).resolve().parents[1]
    result=main(r,Path(sys.argv[1]))
    print(json.dumps(result,indent=2))
