"""Build D24U mask-change ten-history positive likelihood-transfer certificate."""
from pathlib import Path
import argparse, json, hashlib, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.e7_e3g_d24u_likelihood_transport import certify
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
Q=ROOT/'evidence/e7_e3g_d24q_research/D24Q_TERMINAL_CERTIFICATE.json'
def run(out):
    if out.exists():raise ValueError('D24U refuses output overwrite')
    result=certify(json.loads(P.read_text()),json.loads(Q.read_text()))
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('C07 case',result['primary_case_id'])
    print('density',result['total_evidence_display'])
    print('posterior', {k:[v['lower_display'],v['upper_display']] for k,v in result['terminal_posterior_count_enclosures'].items()})
    print('SHA-256',hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=ROOT/'evidence/e7_e3g_d24u_research/D24U_C07_HISTORY_AND_POSTERIOR_CERTIFICATE.json');a=p.parse_args();run(a.out)
