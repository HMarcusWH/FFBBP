"""Preregistered N27 synthetic rival-world study runner with separate phases.

FREEZE writes a content-addressed protocol before CONFIRM generation. GENERATE
writes truth into an evaluator-only file; INFER consumes observations ONLY.
The model bank, source generator and standalone reviewer are three modules.
No post-confirm refitting, threshold retuning or external-claim promotion.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
from collections import defaultdict
from ffbbp import n27_mechanism_bank as model
from ffbbp_research_reference import n27_independent_generator as generator

SOURCE_FILES=('ffbbp/n27_mechanism_bank.py','ffbbp_research_reference/n27_independent_generator.py',
              'tools/verify_n27_independent.py','scripts/run_n27_study.py')
CLAIM=('SYNTHETIC_PREDICTIVE_DIAGNOSTIC','EXACT_SYNTHETIC_OBSERVATIONAL_EQUIVALENCE','CAUSAL_ABSTAIN')

def emit(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():raise RuntimeError('immutable evidence already exists; no rewrite: '+str(p))
    p.write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')

def source_sha(root):
    return {p:hashlib.sha256((Path(root)/p).read_bytes()).hexdigest() for p in SOURCE_FILES}

def make_protocol(root):
    # Frozen constants, thresholds and sampling roles all fixed before CONFIRM.
    p={'schema':'FFBBP_N27_PRECOMMITTED_SYNTHETIC_STUDY_V1','precommit_date':'2026-10-27',
       'law_definition':model.declared_law(),'law_sha256':model.law_digest(),
       'splits':{r:{'seed':v[0],'worlds_per_model':v[1],'role':r} for r,v in
                 {'TRAIN':(270171,5),'SELECT':(270172,8),'CONFIRM':(270173,32),'AUDIT':(270174,16)}.items()},
       'code_sha256':source_sha(root),'allowed_claims':list(CLAIM),'study_decision':'FROZEN_BEFORE_CONFIRM_NO_REFIT'}
    p['protocol_sha256']=model.digest(p)
    return p

def check(root,p):
    model.validate_protocol(p)
    if p['code_sha256']!=source_sha(root):raise RuntimeError('source edited after preregistration / invalid CONFIRM')
    if generator.FROZEN_MODELS!=model.MODELS:raise RuntimeError('generator physical mechanism labels mismatch')
    for name in model.MODELS:
        a=model.PARAM[name];g=generator.PHYSICAL_GENERATIVE[name]
        if (a['stay'],a['count_beta'],a['operator_beta'],a['miss_minus'],a['miss_plus'])!=(g['stay'],g['cnt'],g['op'],g['miss_neg'],g['miss_pos']):
            raise RuntimeError('generator parameters not equal to frozen observation law')
    if model.PARAM['FIELD_PHYSICAL']!=model.PARAM['SENSOR_COMMON_EQUIV'] or (.90*.85+.10*.15)!=model.PARAM['FIELD_PHYSICAL']['ha'] or (.90*.85+.10*.15)!=model.PARAM['FIELD_PHYSICAL']['hb']:
        raise RuntimeError('observational-equivalence proof premises fail')
    if (.90*.85+.10*.15)!=model.PARAM['GROUP_INTERACTION']['hb'] or .85!=model.PARAM['GROUP_INTERACTION']['ha']:
        raise RuntimeError('interaction-only physical response emission not matched')
    return True

def generate(p,part):
    cases=[];truth=[]
    for name in model.MODELS:
        for i in range(p['splits'][part]['worlds_per_model']):
            o,t=generator.sample_case(p,name,part,i)
            model.validate_obs(o,p,part)
            cases.append(o);truth.append(t)
    return {'schema':'FFBBP_N27_OBSERVATIONS_BLINDED_V1','protocol_sha256':p['protocol_sha256'],
           'partition':part,'source_role':'INFERENCE_INPUT_ONLY','cases':cases}, \
           {'schema':'FFBBP_N27_QUARANTINED_EVALUATOR_TRUTH_V1','protocol_sha256':p['protocol_sha256'],
           'partition':part,'source_role':'EVALUATOR_ONLY_DO_NOT_PASS_TO_INFERENCE','cases':truth}

def infer(p,obs):
    if obs['source_role']!='INFERENCE_INPUT_ONLY' or set(obs)!={'schema','protocol_sha256','partition','source_role','cases'}:
        raise RuntimeError('source role or forbidden truth included in inference request')
    if obs['protocol_sha256']!=p['protocol_sha256']:raise RuntimeError('source protocol mismatch')
    out=[model.infer(x,p,obs['partition']) for x in obs['cases']]
    return {'schema':'FFBBP_N27_BLINDED_MODEL_INFERENCE_V1','protocol_sha256':p['protocol_sha256'],
            'partition':obs['partition'],'source_role':'BLINDED_POSTERIOR_ONLY','cases':out}

def cp95(k,n):
    # Exact two-sided Clopper-Pearson inversion of finite binomial tail sums;
    # conditional IID on THIS frozen synthetic generator and stratum only.
    if not(0<=k<=n) or n<=0:raise ValueError('invalid count')
    def tail_ge(x):return math.fsum(math.comb(n,j)*x**j*(1-x)**(n-j) for j in range(k,n+1))
    def tail_le(x):return math.fsum(math.comb(n,j)*x**j*(1-x)**(n-j) for j in range(k+1))
    lower=0.
    if k:
        a,b=0.,1.
        for _ in range(70):
            mid=(a+b)/2
            if tail_ge(mid)>.025:b=mid
            else:a=mid
        lower=(a+b)/2
    upper=1.
    if k<n:
        a,b=0.,1.
        for _ in range(70):
            mid=(a+b)/2
            if tail_le(mid)>.025:a=mid
            else:b=mid
        upper=(a+b)/2
    return [lower,upper]

def evaluate(p,obs,truth,pred):
    if truth['source_role']!='EVALUATOR_ONLY_DO_NOT_PASS_TO_INFERENCE' or pred['source_role']!='BLINDED_POSTERIOR_ONLY':raise RuntimeError('evaluation-source ownership failed')
    if any(x['protocol_sha256']!=p['protocol_sha256'] for x in (obs,truth,pred)):raise RuntimeError('evaluation protocol altered')
    tr={x['case_id']:x for x in truth['cases']};reports={x['case_id']:x for x in pred['cases']}
    out=[];st=defaultdict(list)
    for o in obs['cases']:
        r=reports[o['case_id']];t=tr[o['case_id']]
        if t['truth_sha256']!=model.digest({k:v for k,v in t.items() if k!='truth_sha256'}) or t['observation_source_sha256']!=o['source_sha256']:
            raise RuntimeError('wrong/injected evaluator truth')
        if t['partition']!=o['partition'] or r['source_sha256']!=o['source_sha256'] or t['true_mechanism'] not in model.MODELS:
            raise RuntimeError('unaligned evaluator/inference source')
        true=t['true_mechanism'];pair_truth=int(true in ('FIELD_PHYSICAL','SENSOR_COMMON_EQUIV'))
        q=r['shared_observable_pair_probability'];hit=int(r['shared_observable_pattern_crossed'])
        row={'case_id':o['case_id'],'truth_mechanism':true,'source_sha256':o['source_sha256'],
             'pair_target_label':pair_truth,'predicted_pair_posterior':q,'pattern_threshold_crossed':bool(hit),
             'brier_pair':(q-pair_truth)**2,'predictive_log_score':r['predictive_log_density_heldout_last_three'],
             'predictive_score_delta_vs_null':r['predictive_log_density_heldout_last_three']-r['null_predictive_log_density_heldout_last_three'],
             'causal_field_attribution':'ABSTAIN_EXACT_OBSERVATIONAL_EQUIVALENCE',
             'field_only_posterior':r['posterior']['FIELD_PHYSICAL']}
        st[true].append(row);out.append(row)
    summaries={}
    for name,items in sorted(st.items()):
        n=len(items);cross=sum(x['pattern_threshold_crossed'] for x in items)
        summaries[name]={'worlds':n,'pair_target_truth_positive':name in ('FIELD_PHYSICAL','SENSOR_COMMON_EQUIV'),
                         'pattern_decisions':cross,'pattern_decision_rate':cross/n,
                         'pattern_rate_CP95_conditional_on_generator':cp95(cross,n),
                         'mean_pair_posterior':math.fsum(x['predicted_pair_posterior'] for x in items)/n,
                         'mean_pair_Brier':math.fsum(x['brier_pair'] for x in items)/n,
                         'mean_heldout_log_density':math.fsum(x['predictive_log_score'] for x in items)/n,
                         'mean_heldout_log_density_delta_vs_null':math.fsum(x['predictive_score_delta_vs_null'] for x in items)/n,
                         'causal_field_abstentions':n}
    if set(summaries)!=set(model.MODELS):raise RuntimeError('missing mechanism stratum')
    # Per-model sample size/conditional class rates, not a pooled IID claim.
    return {'schema':'FFBBP_N27_SOURCE_SEPARATED_SYNTHETIC_EVALUATION_V1',
            'partition':obs['partition'],'protocol_sha256':p['protocol_sha256'],
            'claim':'SOFT_ONLY','truth_used_for_estimator_fitting':False,'threshold_precommitted_not_tuned':True,
            'source_independent_physical_generator':True,'inference_receives_evaluator_truth':False,
            'selection_risk_or_real_world_calibration_established':False,'causal_field_claim_supported':False,
            'exact_observational_equivalence_forces_causal_abstention':True,
            'evaluation_units':'independently_generated_synthetic_worlds_stratified_by_causal_model',
            'no_fictitious_pooled_IID_interval':True,'strata':summaries,'world_count':len(out),'cases':out}

def cli():
    a=argparse.ArgumentParser();a.add_argument('phase',choices=['freeze','generate','infer','evaluate','run_all'])
    a.add_argument('--root',required=True);a.add_argument('--protocol',required=True)
    a.add_argument('--partition',choices=['TRAIN','SELECT','CONFIRM','AUDIT'])
    a.add_argument('--obs');a.add_argument('--truth');a.add_argument('--inference');a.add_argument('--output')
    a.add_argument('--result-dir');args=a.parse_args()
    root=Path(args.root)
    if args.phase=='freeze':
        p=make_protocol(root);check(root,p);emit(args.protocol,p);print('FROZEN_BEFORE_CONFIRM',p['protocol_sha256']);return
    p=json.loads(Path(args.protocol).read_text());check(root,p)
    if args.phase=='generate':
        if not args.partition or not args.obs or not args.truth:raise ValueError('partition, --obs, --truth required')
        o,t=generate(p,args.partition);emit(args.obs,o);emit(args.truth,t);print('GENERATED_EVALUATOR_SEPARATE',len(o['cases']));return
    if args.phase=='infer':
        o=json.loads(Path(args.obs).read_text());r=infer(p,o);emit(args.output,r);print('BLINDED_INFERENCE_ONLY',len(r['cases']));return
    if args.phase=='evaluate':
        obj=[json.loads(Path(x).read_text()) for x in (args.obs,args.truth,args.inference)]
        report=evaluate(p,*obj);emit(args.output,report);print('SYNTHETIC_EVALUATION_NOT_CAUSAL',report['world_count']);return
    if args.phase=='run_all':
        if not args.result_dir:raise ValueError('result-dir required')
        folder=Path(args.result_dir)
        for part in p['splits']:
            o,t=generate(p,part);r=infer(p,o);e=evaluate(p,o,t,r)
            emit(folder/f'{part}_OBSERVATIONS.json',o);emit(folder/f'{part}_EVALUATOR_TRUTH.json',t)
            emit(folder/f'{part}_BLINDED_INFERENCE.json',r);emit(folder/f'{part}_EVALUATION.json',e)
            print(part,len(o['cases']),'ABSTAIN_CASUAL_CLAIM')
        return

if __name__=='__main__':cli()
