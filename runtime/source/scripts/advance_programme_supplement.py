#!/usr/bin/env python3
"""Build a three-page synthetic results supplement from private local evidence."""
import argparse
from decimal import Decimal, ROUND_CEILING
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FILES = ['runtime_demo', 'dynamic', 'science_receipt', 'privacy_audit','programme_parent','bounds','precision','precision_b15','precision_contract']
HASH = lambda b: hashlib.sha256(b).hexdigest()


def check(value, why):
    if not value:
        raise ValueError(why)


def upper(amount):
    x=Decimal(amount)
    check(x.is_finite() and 0 < x <= Decimal('0.00002'),'uncertified scalar error')
    k=x.adjusted()
    value=x.scaleb(-k).quantize(Decimal('0.001'), rounding=ROUND_CEILING)
    return r'$'+str(value)+r'\times 10^{'+str(k)+'}$'


def make_tables(data):
    runtime,dynamics,science,privacy,parent,bounds,precision,old,contract=data
    rows=runtime['journey']
    check([r['generation'] for r in rows] == list(range(6)) and
          runtime['replay']['verified_generations']==6 and
          runtime['replay']['certificates_recomputed'] is True and
          runtime['replay']['full_targets_recomputed'] is True and
          runtime['replay']['programme_release']=='DENY_FULL_RELEASE','replay status')
    changes=[None,('C-A',1,'OBSERVED',5),('C-A',2,'WITHDRAWN',None),('C-A',3,'OBSERVED',2),
             ('O-A',1,'OBSERVED',-.4),('O-A',2,'UNAVAILABLE',None)]
    labels=['Initial pair','Count set to 5','Count withdrawn','Count restored to 2',
            r'Reading set to $-0.4$','Reading unavailable']
    lines=[r'\newcommand{\journalrows}{%']
    for row,change,label in zip(rows,changes,labels,strict=True):
        check(row['change']==(None if change is None else dict(zip(('source','revision','status','value'),change))),
              'changed revision')
        check(0 < Decimal(row['evidence_interval'][0]) <= Decimal(row['evidence_interval'][1]),'evidence floor')
        errors=[upper(row[name+'_error_upper']) for name in ('mean','variance','log_evidence')]
        lines.append(' & '.join([str(row['generation']),label, f"{row['mean']:.8f}", *errors])+r'\\')
    lines.extend(['}',r'\newcommand{\dynamicrows}{%'])
    methods={'UNIFORM':'Uniform','TEMPORAL_GRAPH':'Temporal graph','LOCAL_LIKELIHOOD':'Likelihood',
             'BOOTSTRAP_MOVE':'Bootstrap with move','BOOTSTRAP':'Bootstrap'}
    cases=dynamics['matched_target_work']
    check([(r['case'],r['method']) for r in cases]==[(a,b) for a in ('ordinary','discordant') for b in methods],
          'incomplete comparison')
    for row in cases:
        check(len(row['seeds']) == 6 and all(s['work']['target_evaluations']==1024 for s in row['seeds']),
              'comparison budget')
        if row['method']=='UNIFORM' and row['case']=='discordant':
            lines.append(r'\midrule')
        errors=[]
        for key in ('cardinality','field','co_group','gp_mean','log_evidence'):
            value=row['mean_max_abs'][key]
            check(abs(value-sum(s['errors'][key] for s in row['seeds'])/6)<1e-12,'comparison mean')
            errors.append(f'{value:.4f}')
        lines.append(' & '.join([row['case'].capitalize(),methods[row['method']],*errors])+r'\\')
    lines.extend(['}',r'\newcommand{\rivalrows}{%'])
    for rival,label in [('sensor','Sensor'),('common_nuisance','Common nuisance'),('independent','Independent')]:
        cells=[label]
        for mode, support in [('all_scores',1331),('high_only',125)]:
            study=science['finite'][mode]
            check(study['support_size']==support and study['field_identification']=='ABSTAIN_ALIAS_ON_EVERY_WORD',
                  'changed alias decision')
            pair=study['pairwise']['field/'+rival]
            cells.extend([f"{float(Fraction(pair['tv'])):.6f}", f"{100*float(Fraction(pair['optimal_randomized_power'])):.4f}"+r'\%'])
        lines.append(' & '.join(cells)+r'\\')
    check(privacy['b060_exited'] is False and privacy['full_release_authorized'] is False and
          privacy['entity_count']['max_ratio']==2 and privacy['entity_count']['cap']==16 and
          privacy['budget']['charged_draws']==2 and privacy['budget']['third_draw_refused'] is True,
          'changed privacy scope')
    check(parent['identical_across_all_three']['layout_sha256'] and
          parent['identical_across_all_three']['all_pages_ppm_sha256'],'historical manuscript parity')
    lines.append('}')
    for macro, n in [('covered',dynamics['calibration']['covered']),('simulations',dynamics['calibration']['simulations']),
                     ('atomchecks',privacy['entity_count']['directed_atom_checks']),
                     ('revealed',privacy['paillier']['signs_recoverable_from_disclosed_top1']),
                     ('queries',privacy['paillier']['synthetic_queries']),
                     ('oldpages',parent['variants']['original']['pages'])]:
        check(type(n) is int and n>0,'integer required')
        lines.append(r'\newcommand{'+chr(92)+macro+'}{'+str(n)+'}')
    cases=bounds['cases']
    check(len(cases)==11 and all(c['enclosure']['status']=='BOUNDED' for c in cases.values()),'numerical scope')
    axes=[a for c in cases.values() for a in c['enclosure']['positive_axes']]
    sign=cases['SHARED_NB_NONLINEAR_O']['enclosure']['positive_axes'][0]
    check(sign['diagnostics']['legacy_gate']=='OUTSIDE' and sign['use']=='SPLIT_INTERVAL_ONLY','sign error')
    for key,value in [('axiscount',len(axes)),('badaxis',sum(a['diagnostics']['legacy_gate']=='OUTSIDE' for a in axes)),
                      ('oldsign',f"{sign['diagnostics']['legacy_estimate']:.6f}"),('newsign',f"{Decimal(sign['midpoint']):.6f}"),
                      ('worstlog',upper(bounds['maxima']['log_evidence_error_upper']))]:
        lines.append(r'\newcommand{'+chr(92)+key+'}{'+str(value)+'}')
    limits=precision['frozen_limits']
    check(precision['model_digest']==contract['model_digest']==old['frozen_model_digest']
          =='7004149342c03dd395ed30a35775576553ff9c091c1f0fedb90e610e9a9aa885'
          and old['precision_disposition']==precision['b15_historical_decision']=='NO_GO_NOT_MET'
          and old['evidence_interval_width']==precision['b15_evidence_width']
          and precision['b16_disposition']=='CONDITIONAL_FINITE_WIDTHS_WITHIN_LIMITS'
          and precision['matches_archived_numerical_fields'] is True
          and precision['programme_release']=='DENY_FULL_RELEASE'
          and all(precision[k] is False for k in ('formal_implementation_proof','scientific_validation',
                    'independent_peer_review','transfers_to_other_models')), 'three-scan scope')
    check(limits=={'evidence_width':'0.001','each_mean_width':'1.0','leaves':12000}
          and precision['per_route_leaves']==5832 and precision['b16_routes']==['MPFR_256','DECIMAL_48']
          and Fraction(old['evidence_interval_width']) > Fraction(limits['evidence_width'])
          and max(map(Fraction, old['posterior_mean_widths'])) > 1, 'frozen limits')
    for backend in ('decimal','mpfr'):
        widths=precision['b16_'+backend+'_mean_widths']
        check(0 < Fraction(precision['b16_'+backend+'_evidence_width'])<=Fraction(limits['evidence_width'])
              and len(widths)==3 and all(0 < Fraction(v) <= 1 for v in widths), 'B16 precision')
    for key,value in [('oldwidth',f"{Decimal(old['evidence_interval_width']):.6f}"),
                      ('oldmean',f"{max(map(Decimal,old['posterior_mean_widths'])):.3f}"),
                      ('newwidth',f"{Decimal(precision['b16_mpfr_evidence_width']):.9f}"),
                      ('newmean',f"{max(map(Decimal,precision['b16_mpfr_mean_widths'])):.6f}"),
                      ('leavesused',f"{precision['per_route_leaves']:,}"),('leafcap',f"{limits['leaves']:,}")]:
        lines.append(r'\newcommand{'+chr(92)+key+'}{'+value+'}')
    return ('\n'.join(lines)+'\n').encode()


def generate(root):
    inputs={k:(root/'records'/f'{k}.json').read_bytes() for k in FILES}
    precision=json.loads(inputs['precision'])
    check(precision['b15_recheck_sha256']==HASH(inputs['precision_b15'])
          and precision['contract_sha256']==HASH(inputs['precision_contract']), 'historical input mismatch')
    table=make_tables([json.loads(v) for v in inputs.values()])
    template=(root/'docs/supplement.tex').read_bytes()
    marker=rb'\input{supplement_tables.tex}'
    check(template.count(marker)==1,'missing table marker')
    standalone=template.replace(marker,table)
    return inputs,template,table,standalone


def render(p,env):
    for _ in range(2):
        subprocess.run(['lualatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','supplement.tex'],
                       cwd=p,stdout=subprocess.DEVNULL,check=True,env=env)
    log=(p/'supplement.log').read_text(errors='replace')
    check(not re.search(r'undefined references|multiply defined|Overfull|Missing character:',log),'layout issue')
    pdf=p/'supplement.pdf'
    text=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'])
    image=subprocess.check_output(['pdftoppm','-scale-to','1024',str(pdf)])
    check(text.count(b'\x0c')==3,'expected three pages')
    return pdf.read_bytes(),dict(layout_sha256=HASH(text),all_pages_ppm_sha256=HASH(image),pages=3)


def run(root=ROOT,build=False):
    inputs, template, table, standalone=generate(root)
    docs=root/'docs'
    rec=root/'records'/'programme_supplement.json'
    bindings={f'records/{k}.json':HASH(v) for k,v in inputs.items()}
    for name,value in [('supplement.tex',template),('supplement_tables.tex',table),('supplement_standalone.tex',standalone)]:
        bindings['docs/'+name]=HASH(value)
    if build:
        env=dict(os.environ,SOURCE_DATE_EPOCH='1797033600',TZ='UTC',FORCE_SOURCE_DATE='1')
        with tempfile.TemporaryDirectory() as work:
            a,b=(Path(work)/name for name in ('modular','single'))
            a.mkdir()
            b.mkdir()
            (a/'supplement.tex').write_bytes(template)
            (a/'supplement_tables.tex').write_bytes(table)
            (b/'supplement.tex').write_bytes(standalone)
            pdf,ma=render(a,env)
            _,mb=render(b,env)
            check(ma==mb,'supplement variants differ')
            (docs/'supplement.pdf').write_bytes(pdf)
            (docs/'supplement_tables.tex').write_bytes(table)
            (docs/'supplement_standalone.tex').write_bytes(standalone)
            report={'sources_sha256':bindings, 'pdf_sha256':HASH(pdf),'modular':ma,'standalone':mb,
                    'scope':'Private technical supplement only', 'engine':'LuaLaTeX, two passes, no shell escape',
                    'comparison':'pdftotext -layout and pdftoppm -scale-to 1024, all pages'}
            rec.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    report=json.loads(rec.read_bytes())
    check(report['sources_sha256']==bindings and report['modular']==report['standalone'] and
          report['pdf_sha256']==HASH((docs/'supplement.pdf').read_bytes()) and
          all(HASH((root/k).read_bytes())==v for k,v in bindings.items()),'stale supplement')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build',action='store_true')
    print(json.dumps(run(build=parser.parse_args().build),indent=2))
