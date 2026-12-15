#!/usr/bin/env python3
"""Standalone P2-R3 scientific receipt checker, using INFORMATION-FORM integration.

Does NOT import the producer or call its covariance-form integral. It rebuilds
all four history laws and every nonzero soft-origin component from the input.
This is calculation-path independence, NOT administrator/key independence.
"""
from __future__ import annotations
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys
import numpy as np

PROFILE = 'P2R3_H_BERNOULLI_TWO_EPOCH_SHARED_BIAS_V1'
CLAIM = 'PRIVATE_SOFT_ONLY_SYNTHETIC_H_REFERENCE_DENY_FULL_RELEASE'

class Refuse(ValueError):pass

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def approx(a,b,label,ab=2e-10,rel=5e-10):
    if (type(a) not in (int,float) or type(b) not in (int,float) or
        not math.isfinite(a) or not math.isfinite(b) or abs(a-b)>ab+rel*max(abs(a),abs(b))):
        raise Refuse('NUMERICAL_MISMATCH: '+label)

def prior(h,m):
    n=[]; mu=[]
    if h[0]=='1': n.append('x0');mu.append(m['x0_mean'])
    if h[1]=='1':
        n.append('x1');mu.append(m['x0_mean']*m['transition_a']+m['transition_offset']
                                 if h[0]=='1' else m['x1_birth_mean'])
    if m['bias_variance']>0:n.append('bias');mu.append(0.)
    V=np.zeros((len(n),len(n)),dtype=float)
    if 'x0' in n:V[n.index('x0'),n.index('x0')]=m['x0_variance']
    if 'x1' in n:
        x=n.index('x1')
        V[x,x]=m['transition_a']**2*m['x0_variance']+m['process_variance'] if h[0]=='1' else m['x1_birth_variance']
        if h[0]=='1':
            y=n.index('x0');V[x,y]=V[y,x]=m['transition_a']*m['x0_variance']
    if 'bias' in n:V[n.index('bias'),n.index('bias')]=m['bias_variance']
    return n, np.asarray(mu,dtype=float), V

def integral(n,mu,V,rows):
    """Integrate from prior z~N(mu,V) using J=V^{-1}+H'R^{-1}H.

    This is a separate algebraic algorithm from the producer's observation-
    covariance Schur complement. Returns evidence, posterior E[z], Cov[z].
    """
    if not rows:return 1.,mu,V
    H=np.zeros((len(rows),len(n)))
    Y=np.empty(len(rows));R=np.empty(len(rows)); offsets=np.empty(len(rows))
    for i,(o,j) in enumerate(rows):
        H[i,n.index('x'+str(o['epoch']))]=o['h']
        if 'bias' in n:H[i,n.index('bias')]=1.
        Y[i]=o['marks'][j];R[i]=o['noise_variance'];offsets[i]=o['offset']
    if not np.all(R>0):raise Refuse('INVALID_REVIEW_R')
    V_inv=np.linalg.inv(V)
    J=V_inv+H.T@((1/R)[:,None]*H)
    g=H.T@((Y-offsets-H@mu)/R)
    J_inv=np.linalg.inv(J)
    displacement=J_inv@g
    signV, logdetV=np.linalg.slogdet(V)
    signJ, logdetJ=np.linalg.slogdet(J)
    if signV<=0 or signJ<=0:raise Refuse('NON_POSITIVE_REFERENCE_PRECISION')
    d=Y-offsets-H@mu
    chi=float(np.sum(d*d/R)-g@displacement)
    logp=-.5*(len(rows)*math.log(2*math.pi)+float(np.log(R).sum())+logdetV+logdetJ+chi)
    return math.exp(logp),mu+displacement,J_inv

def review_case(case,r):
    expected_keys={'profile','provenance','case_sha256','physical_epochs',
       'state_transitions','source_sha256','opportunity_statuses','janossy_density',
       'log_evidence','poisson_clutter_void_exponent','prior_history_probabilities',
       'history_probabilities','soft_origin_probabilities','smoothing','components',
       'component_count','janossy_support','claim_ceiling'}
    if type(r) is not dict or set(r)!=expected_keys or r.get('janossy_support')!='FULL_PPP_CLUTTER_DENSITY_EVALUATED_AT_0_TO_2_MARKS_PER_OPPORTUNITY':
        raise Refuse('UNSUPPORTED_SCIENTIFIC_OUTPUT_OR_CENSORING')
    if r.get('profile')!=PROFILE or r.get('provenance')!='SYNTHETIC' or r.get('claim_ceiling')!=CLAIM:
        raise Refuse('SCOPE_OR_LAW_PROMOTION')
    if case['profile']!=PROFILE or case['provenance']!='SYNTHETIC' or case['selection_law']!='EXOGENOUS_FIXED':
        raise Refuse('FORGED_CASE_AUTHORITY')
    if r.get('case_sha256')!=digest(case) or r.get('physical_epochs')!=2 or r.get('state_transitions')!=1:
        raise Refuse('CASE_IDENTITY_OR_TIME_PHYSICS')
    obs=case['opportunities'];m=case['model']
    if len(obs)!=4 or [(x['epoch'],x['sensor_id'],x['event_time']) for x in obs]!=[(0,'A',0.),(0,'B',0.),(1,'A',1.),(1,'B',1.)]:
        raise Refuse('SOURCE_TIME_ORDER')
    if r.get('source_sha256')!=[x['source_sha256'] for x in obs] or r.get('opportunity_statuses')!=[x['status'] for x in obs]:
        raise Refuse('SOURCE_OR_OPPORTUNITY_SUBSTITUTION')
    weights={'00':(1-m['initial_exist'])*(1-m['late_birth']),
             '01':(1-m['initial_exist'])*m['late_birth'],
             '10':m['initial_exist']*(1-m['survival']),
             '11':m['initial_exist']*m['survival']}
    for h,w in weights.items():approx(r['prior_history_probabilities'][h],w,'history prior '+h)
    comps=[];total=0.
    for hist,prior_weight in weights.items():
        if not prior_weight:continue
        names,mu,V=prior(hist,m)
        choices=[]
        for o in obs:
            choice=[None]
            if o['status']=='ACTIVE' and hist[o['epoch']]=='1':choice.extend(range(len(o['marks'])))
            choices.append(choice)
        for ass in itertools.product(*choices):
            weight=prior_weight;targets=[];origin={}
            for o,c in zip(obs,ass):
                if o['status']!='ACTIVE':continue
                if hist[o['epoch']]=='1':weight*=o['detection'] if c is not None else 1-o['detection']
                for j,y in enumerate(o['marks']):
                    label=f"E{o['epoch']}_{o['sensor_id']}_{j}"
                    if c==j:
                        origin[label]='TARGET';targets.append((o,j))
                    else:
                        origin[label]='CLUTTER'
                        v=o['clutter_variance']
                        weight*=o['clutter_rate']*math.exp(-.5*(y-o['clutter_mean'])**2/v)/math.sqrt(2*math.pi*v)
                if not weight:break
            if not weight:continue
            likelihood,pm,pc=integral(names,mu,V,targets)
            weight*=likelihood
            if not weight:continue
            comps.append({'history':hist,'origin_map':origin,'assignment':list(ass),
                          'latent_names':names,'latent_mean':pm.tolist(),
                          'latent_covariance':pc.tolist(),'intensity':weight})
            total+=weight
    expected=r.get('components')
    if not isinstance(expected,list) or len(expected)!=len(comps) or r.get('component_count')!=len(comps):
        raise Refuse('COMPONENT_CENSORED_OR_ADDED')
    for i,(a,b) in enumerate(zip(expected,comps)):
        if type(a) is not dict or set(a)!={'history','origin_map','assignment','latent_names',
            'latent_mean','latent_covariance','intensity','probability'}:
            raise Refuse('COMPONENT_UNDECLARED_FIELDS')
        for k in ('history','origin_map','assignment','latent_names'):
            if a.get(k)!=b[k]:raise Refuse('COMPONENT_HISTORY_OR_ORIGIN_TAMPERING '+str(i)+' '+k)
        if (len(a.get('latent_mean',[])) != len(b['latent_names']) or
            len(a.get('latent_covariance',[])) != len(b['latent_names']) or
            any(len(row) != len(b['latent_names']) for row in a['latent_covariance'])):
            raise Refuse('LATENT_DIMENSION_OR_COVARIANCE_FORGED')
        approx(a['intensity'],b['intensity'],'joint component intensity')
        for k in range(len(b['latent_names'])):
            approx(a['latent_mean'][k],b['latent_mean'][k],'conditional latent posterior')
            for j in range(len(b['latent_names'])):
                approx(a['latent_covariance'][k][j],b['latent_covariance'][k][j], 'conditional covariance')
        approx(a['probability'],b['intensity']/total,'component probability')
    clutter_void=sum(o['clutter_rate'] for o in obs if o['status']=='ACTIVE')
    expected_log=math.log(total)-clutter_void
    approx(r['janossy_density'],math.exp(expected_log),'Janossy evidence')
    approx(r['log_evidence'],expected_log,'log evidence')
    approx(r['poisson_clutter_void_exponent'],-clutter_void,'clutter normalizer')
    history_probs={h:0. for h in weights}
    origin_probs={f"E{o['epoch']}_{o['sensor_id']}_{i}":{'TARGET':0.,'CLUTTER':0.}
                  for o in obs for i in range(len(o['marks']))}
    for b in comps:
        mass=b['intensity']/total
        history_probs[b['history']]+=mass
        for k,kind in b['origin_map'].items():origin_probs[k][kind]+=mass
    if set(r['history_probabilities'])!=set(history_probs) or set(r['soft_origin_probabilities'])!=set(origin_probs):
        raise Refuse('MARGINAL_LABELS_CHANGED')
    for h,mass in history_probs.items():approx(r['history_probabilities'][h],mass,'history marginal')
    for lab, probs in origin_probs.items():
        if set(r['soft_origin_probabilities'][lab])!={'TARGET','CLUTTER'}:raise Refuse('ORIGIN_LABEL_MISSING')
        for kind,p in probs.items():approx(r['soft_origin_probabilities'][lab][kind],p,'soft origin')
    for epoch in range(2):
        name='x'+str(epoch)
        selected=[c for c in comps if c['history'][epoch]=='1']
        probability=sum(c['intensity'] for c in selected)/total
        sm=r['smoothing']['epoch'+str(epoch)]
        approx(sm['existence_probability'],probability,'smoothed existence')
        if probability:
            cm=sum(c['intensity']*c['latent_mean'][c['latent_names'].index(name)] for c in selected)/(probability*total)
            cv=sum(c['intensity']*(c['latent_covariance'][c['latent_names'].index(name)][c['latent_names'].index(name)]+(c['latent_mean'][c['latent_names'].index(name)]-cm)**2) for c in selected)/(probability*total)
            approx(sm['conditional_mean'],cm,'smoothed mean')
            approx(sm['conditional_variance'],cv,'smoothed var')
        else:
            if sm['conditional_mean'] is not None or sm['conditional_variance'] is not None:raise Refuse('INVENTED_NONEXISTING_STATE')
    if not math.isclose(sum(history_probs.values()),1.,abs_tol=1e-12):raise Refuse('POSTERIOR_NOT_NORMALIZED')
    return {'components':len(comps),'marks':sum(len(o['marks']) for o in obs),
            'log_evidence':expected_log,'history_count':sum(v>0 for v in history_probs.values())}

def audit(fixtures, report):
    if (type(report) is not dict or set(report)!={'schema','fixtures_sha256',
            'producer_route','physical_epochs','cases','claim_ceiling'} or
            report.get('producer_route')!='COVARIANCE_FORM_GAUSSIAN_JANOSSY_COMPONENT_ENUMERATION' or
            report.get('physical_epochs')!=2):
        raise Refuse('UNDECLARED_REPORT_OUTPUT')
    if fixtures.get('schema')!='P2_R3_H_FROZEN_INPUTS_V1' or report.get('schema')!='P2_R3_H_CAMPAIGN_V1':
        raise Refuse('WRONG_REPORT_SCHEMA')
    if (report.get('claim_ceiling')!=CLAIM or report.get('fixtures_sha256')!=digest(fixtures)
        or len(fixtures.get('cases',[])) != len(report.get('cases',[]))):
        raise Refuse('REPORT_SUBSTITUTION_OR_FALSE_CLAIM')
    seen=set();components=0;marks=0
    for f,r in zip(fixtures['cases'],report['cases']):
        if f['id']!=r.get('id') or f['id'] in seen or r.get('case')!=f['case']:
            raise Refuse('CASE_ORDER_OR_PAYLOAD_SUBSTITUTION')
        seen.add(f['id'])
        info=review_case(f['case'],r['reference'])
        components+=info['components'];marks+=info['marks']
    return {'schema':'P2_R3_H_INDEPENDENT_PRECISION_REVIEW_V1',
            'result':'PASS_SCOPED_SYNTHETIC_CALCULATION_REVIEW',
            'cases':len(seen),'joint_components_recomputed':components,
            'raw_observation_marks_rechecked':marks,
            'case_ids_sha256':digest([row['id'] for row in fixtures['cases']]),
            'fixtures_sha256':digest(fixtures),
            'scope':'FINITE_TWO_EPOCH_BERNOULLI_H_NO_REAL_SOURCE_OR_FORMAL_CERTIFICATION',
            'claim_ceiling':CLAIM}

def main():
    p=argparse.ArgumentParser();p.add_argument('--fixtures',required=True);p.add_argument('--report',required=True);p.add_argument('--out');a=p.parse_args()
    try:
        result=audit(json.loads(Path(a.fixtures).read_text()),json.loads(Path(a.report).read_text()))
    except (Refuse,KeyError,TypeError,ValueError,ArithmeticError,np.linalg.LinAlgError) as e:
        print(json.dumps({'result':'REFUSED','reason':str(e)},sort_keys=True));return 2
    if a.out:Path(a.out).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,sort_keys=True));return 0
if __name__=='__main__':sys.exit(main())
