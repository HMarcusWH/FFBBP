"""Optional full finite-grid *binary64 diagnostic*, not interval or q2 error certificate."""
from pathlib import Path
import sys,json,argparse,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch,SelectedGaussianProfile
from ffbbp.e7_e3g_d4_two_epoch_reference import stream_joint_T2
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--q',type=int,choices=(1,2),required=True);a.add_argument('--case',choices=('C07_B1_empty','C05_B1_scheduled_missing'),required=True);a.add_argument('--out',required=True,type=Path);args=a.parse_args()
    if args.out.exists():raise ValueError('refuses to overwrite diagnostic')
    p=json.loads((ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_text())
    c=next(v for v in p['cases'] if v['id']==args.case)
    m=GaussianGroupBridgeModel.from_dict(c['model']);pr=SelectedGaussianProfile.from_dict(c['profile']);e=tuple(SelectedGaussianEpoch.from_dict(x) for x in c['epochs'])
    v=stream_joint_T2(m,e,pr,args.q)
    v['diagnostic_case_id']=args.case
    v['new_source_binary64_to_ideal_q2_allowance_derived']=False
    v['new_TV_error_certified']=False
    v['full_joint_inference_licensed']=False
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('FINITE DIAGNOSTIC',args.case,args.q,v['full_transition_arcs'],v['posterior_live_binary64'],v['posterior_two_binary64'],flush=True)
    print('SHA',hashlib.sha256(args.out.read_bytes()).hexdigest(),flush=True)
