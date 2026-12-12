"""Independent D24Q exact-Fraction recomposition: 10 interval histories x 4 D12 vertices.

No imports from model likelihood, posterior composer or source inference.
4096 possible history/q2 endpoint configurations are exhaustively checked.
"""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import argparse,json

COUNT={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
       '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
       '1_births_survive_1_late':2,'1_births_survive_no_late':1,
       '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
       '2_births_two_survive_no_late':2}
TARGET='2_births_one_survive_no_late'

def audit(parent,stage,cert):
    if cert.get('schema')!='FFBBP_D24Q_SINGLE_SURVIVOR_TERMINAL_CARDINALITY_V1' or cert.get('claim')!='SOFT_ONLY' or cert.get('mandatory_abstention') is not True or cert.get('full_joint_posterior_or_real_world_detection_qualified') is not False or cert.get('historical_original_D9_archive_recovered') is not False:raise ValueError('D24Q independent source/claim mismatch')
    if set(cert.get('all_histories',{}))!=set(COUNT):raise ValueError('D24Q missing histories')
    for h in ('model_sha256','profile_sha256','observations_sha256'):
        if len(str(parent.get(h,'')))!=64 or not parent[h]==stage.get(h)==cert.get(h):raise ValueError('D24Q source identity mismatch')
    if (stage.get('grid'),stage.get('parent_cell_count'),stage.get('curvature_slices'),stage.get('parent_beta_probability_mass_exact'))!=(4,256,4,'1'):raise ValueError('D24Q source numerical profile invalid')
    if stage.get('first_epoch_terms')!=65536 or stage.get('history_key')!=TARGET:raise ValueError('D24Q source history/evidence incomplete')
    if stage.get('claim')!='SOFT_ONLY' or stage.get('mandatory_abstention') is not True or stage.get('full_joint_posterior_certified') is not False:raise ValueError('D24Q source claim invalid')
    tuples=[]
    for name in sorted(COUNT):
        a=cert['all_histories'][name];o=parent['all_histories'][name]
        lo,hi=F(a['lower_exact']),F(a['upper_exact'])
        ol,ou=F(o['lower_exact']),F(o['upper_exact'])
        if not 0<ol<=lo<=hi<=ou or a['count']!=COUNT[name]:raise ValueError('D24Q nonnested history evidence')
        if name!=TARGET and (lo,hi)!=(ol,ou):raise ValueError('D24Q non-target evidence mutated')
        if name==TARGET:
            L=max(ol,F(stage['continuous_density_lower_exact']));U=min(ou,F(stage['continuous_density_upper_exact']))
            if (lo,hi)!=(L,U) or (L,U)==(ol,ou):raise ValueError('D24Q target intersection mismatched')
        tuples.append((COUNT[name],lo,hi))
    qs=[];ds=[]
    for k in range(3):
        c=cert['terminal_probabilities'][str(k)];p=parent['terminal_probabilities'][str(k)]
        if (c['q2_exact'],c['D12_allowance_exact'])!=(p['q2_exact'],p['D12_allowance_exact']):raise ValueError('D24Q D12 q2 allowances altered')
        qs.append(F(c['q2_exact']));ds.append(F(c['D12_allowance_exact']))
    if sum(qs,F())!=1 or ds[1]!=ds[0]+ds[2]:raise ValueError('D24Q numerical q2 simplex altered')
    lows=[F(1)]*3;highs=[F()]*3;worst=F();checks=0
    for bits in product((0,1),repeat=10):
        vals=[q[2] if choice else q[1] for q,choice in zip(tuples,bits)]
        evidence=sum(vals,F())
        if evidence<=0:raise ValueError('D24Q vanishing evidence')
        pp=[sum((v for v,t in zip(vals,tuples) if t[0]==k),F())/evidence for k in range(3)]
        for k in range(3):lows[k]=min(lows[k],pp[k]);highs[k]=max(highs[k],pp[k])
        for s0,s2 in product((-1,1),repeat=2):
            qq=(qs[0]+s0*ds[0],qs[1]-s0*ds[0]-s2*ds[2],qs[2]+s2*ds[2])
            if any(not 0<=q<=1 for q in qq) or sum(qq,F())!=1:raise ValueError('D24Q invalid q2 numeric allowance vertex')
            worst=max(worst,*(abs(p-q) for p,q in zip(pp,qq)));checks+=1
    if checks!=4096 or worst!=F(cert['D24Q_tv_upper_exact']) or not worst<F(parent['D24P_tv_upper_exact']):raise ValueError('D24Q independent total variation mismatch')
    for k in range(3):
        c=cert['terminal_probabilities'][str(k)]
        if (lows[k],highs[k])!=(F(c['posterior_lower_exact']),F(c['posterior_upper_exact'])):raise ValueError('D24Q independent posterior bounds mismatch')
    return {'schema':'FFBBP_D24Q_INDEPENDENT_4096_CORNER_CERTIFICATE_V1','claim':'SOFT_ONLY',
      'mandatory_abstention':True,'history_corners':1024,'q2_joint_vertices':4,
      'total_history_vertices_checked':checks,'tv_upper_exact':str(worst),
      'tv_upper_display':float(worst),'full_joint_qualified':False,'operational_authority':False}

def main():
    p=argparse.ArgumentParser()
    for x in ('parent','stage','certificate','out'):p.add_argument('--'+x,required=True)
    a=p.parse_args();dest=Path(a.out)
    if dest.exists():raise ValueError('D24Q refuses to overwrite existing audit')
    val=[json.loads(Path(getattr(a,x)).read_text()) for x in ('parent','stage','certificate')]
    result=audit(*val)
    dest.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24Q independent vertices',result['total_history_vertices_checked'],'TV',result['tv_upper_display'])
if __name__=='__main__':main()
