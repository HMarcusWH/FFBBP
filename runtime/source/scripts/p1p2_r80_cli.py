"""Bounded R8.0 joint H/G/C/O comparative reference driver, not a runtime."""
from __future__ import annotations
import argparse,hashlib,json,pathlib,math,sys
import numpy as np
from ffbbp import p1p2_r80_contract as C,p1p2_r80_ref_a as A
from ffbbp_research_reference import p1p2_r80_oracle_b as B

def close(a,b):
    if a['observation_identity']!=b['observation_identity']:raise C.Refusal('R80_WRONG_ORACLE_SOURCE')
    if [x['id'] for x in a['components']]!=[x['id'] for x in b['components']]:raise C.Refusal('R80_DIFFERENT_ORIGIN_SUPPORT')
    peaks={'log_evidence':abs(a['log_evidence_density']-b['log_evidence_density']),
           'log_mass':0.,'mixture_probability':0.,'mean':0.,'covariance':0.,'gaussian_base_mean':0.,'gaussian_base_covariance':0.}
    for x,y in zip(a['components'],b['components']):
        peaks['log_mass']=max(peaks['log_mass'],abs(x['log_mass']-y['log_mass']))
        peaks['mixture_probability']=max(peaks['mixture_probability'],abs(x['probability']-y['probability']))
        for key,k in [('posterior_mean','mean'),('posterior_covariance','covariance'),('gaussian_base_mean','gaussian_base_mean'),('gaussian_base_covariance','gaussian_base_covariance')]:
            peaks[k]=max(peaks[k],float(np.max(np.abs(np.asarray(x[key])-y[key]))))
    if max(peaks.values())>=2e-10:raise C.Refusal('R80_FULL_MIXTURE_NOT_AGREED')
    return peaks

def compute(case):
    a=A.solve(case);b=B.solve(case);peaks=close(a,b)
    summary={'profile_id':a['profile_id'],'model_identity':a['model_identity'],
       'observation_identity':a['observation_identity'],'complete_origin_components':len(a['components']),
       'pair_posterior_probability':sum(x['probability'] for x in a['components'] if x['paired_report_origins']),
       'log_evidence_density_A':a['log_evidence_density'],'log_evidence_density_B':b['log_evidence_density'],
       'A_B_maximum_absolute_differences':peaks,
       'numerical_scope':'BINARY64_SCOPED_NOT_CERTIFIED_DIRECTED_ROUNDING',
       'posterior_family':a['posterior_family'],'programme_release':C.RELEASE}
    return a,b,summary

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='op',required=True)
    sub.add_parser('capabilities');c=sub.add_parser('compare');c.add_argument('--case',required=True);c.add_argument('--out')
    aa=sub.add_parser('all-cases');aa.add_argument('--fixtures',required=True);aa.add_argument('--out',required=True)
    args=p.parse_args()
    if args.op=='capabilities':
        print(json.dumps({'schema':C.SCHEMA,'profile_id':C.PROFILE_ID,'source_class':'SYNTHETIC_ONLY',
            'normalized_HGCO_joint_law':True,'C_field_posterior_gaussian':False,'runtime_registered':False,
            'programme_release':C.RELEASE},sort_keys=True,indent=2));return
    if args.op=='compare':
        raw=json.loads(pathlib.Path(args.case).read_text());a,b,report=compute(raw)
        if args.out:
            dest=pathlib.Path(args.out);dest.mkdir(parents=True,exist_ok=False)
            for name,object in [('A_FULL.json',a),('B_FULL.json',b),('SUMMARY.json',report)]:
                (dest/name).write_bytes(C.canon(object)+b'\n')
        print(json.dumps(report,sort_keys=True,indent=2));return
    directory=pathlib.Path(args.fixtures);out=pathlib.Path(args.out)
    if out.exists():raise ValueError('R80_OUTPUT_MUST_BE_NEW_DIRECTORY')
    out.mkdir(parents=True)
    summaries=[]
    for f in sorted(directory.glob('R80_CASE_*.json')):
        raw=json.loads(f.read_text());a,b,rep=compute(raw);rep['fixture']=f.name
        case_dir=out/f.stem;case_dir.mkdir()
        for n,obj in [('A_FULL.json',a),('B_FULL.json',b),('REPORT.json',rep)]:
            (case_dir/n).write_bytes(C.canon(obj)+b'\n')
        summaries.append(rep)
    (out/'SUMMARY.json').write_bytes(C.canon({'status':'PASS_SCOPED_R80_15_CASES_FULL_ORIGIN_MOMENT_OVERLAP',
      'case_count':len(summaries),'reports':summaries,'programme_release':C.RELEASE})+b'\n')
    print(json.dumps({'cases':len(summaries),'status':'PASS_SCOPED_R80_15_CASES','output':str(out),'release':C.RELEASE}))

if __name__=='__main__':
    try:main()
    except Exception as e:print(str(e),file=sys.stderr);sys.exit(2)
