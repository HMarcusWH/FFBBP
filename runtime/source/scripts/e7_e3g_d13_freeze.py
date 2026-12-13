"""Freeze D13 source-independent mathematical references; reproduce without timestamps."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from fractions import Fraction as F
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d13_continuous_w_bias import continuous_w_marked_bias_bound

NAMES=('D13_IDEAL_T2_MARKED_Q1.json','D13_IDEAL_T2_MARKED_Q2.json',
       'D13_IDEAL_T2_MARKED_Q3.json','D13_INDEPENDENT_FRACTION.json','D13_SCOPE_AND_REFUSAL.json')
def jread(path):return json.loads(path.read_text())
def write(path,obj):path.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def run(root,out):
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    src=root/'evidence/e7_e3g_d11_research/D11_105DIGIT_WITNESS_INPUT.json'
    obj=jread(src)
    m=GaussianGroupBridgeModel.from_dict(obj['model']);p=SelectedGaussianProfile.from_dict(obj['profile'])
    epochs=tuple(SelectedGaussianEpoch.from_dict(x) for x in obj['epochs'])
    result={}
    for q in (1,2,3):
        a=continuous_w_marked_bias_bound(m,p,epochs,q)
        result[str(q)]=a
        write(out/NAMES[q-1],a)
    ref=out/NAMES[3]
    # Independent script reads root/evidence, same input but no D13 source import.
    subprocess.run([sys.executable,str(root/'scripts/e7_e3g_d13_independent_fraction.py'),
                    '--root',str(root),'--out',str(ref)],check=True)
    independent=jread(ref)
    for q in (1,2,3):
        r=result[str(q)];i=independent['orders'][str(q)]
        for a,b in [('Beta_continuous_to_ideal_q_transport_radius_exact','transport_R_exact'),
                    ('raw_T2_marked_evidence_and_any_terminal_categorical_numerator_ideal_q_bias_upper_exact','raw_exact'),
                    ('best_T2_marked_evidence_or_numerator_ideal_q_bias_upper_exact','best_exact')]:
            if F(r[a])!=F(i[b]):raise Refusal('D13 independent algebra mismatch on '+a)
        if r['posterior_error_bound_has_usable_denominator_margin']!=i['posterior_margin']:
            raise Refusal('D13 unsupported posterior eligibility')
    if any(a['posterior_error_bound_has_usable_denominator_margin'] for a in result.values()):
        raise Refusal('D13 frozen observation unexpectedly has informative ratio margin; independent review needed')
    write(out/NAMES[4],{'schema':'FFBBP_D13_SCOPE_AND_REFUSAL_V1','claim':'SOFT_ONLY',
        'decision':'ABSTAIN_UNQUALIFIED_CONTINUOUS_W_POSTERIOR','source_scenario_sha256':sha(src),
        'every_q_ideal_prior_marked_density_bound':True,
        'all_three_q_posteriors_refused_from_insufficient_denominator_margin':True,
        'source_numeric_relative_to_q2_remains_separate_D12_certificate':True,
        'general_7_family_E7_risk_or_power_transfer':False,
        'observation_is_locally_frozen_synthetic_not_physical_source':True,
        'proof_conclusion':'valid unconditional pointwise Janossy/numerator bias envelope; posterior bound vacuous'})
    write(out/'D13_FROZEN_CONTENT_HASHES.json',{'schema':'FFBBP_D13_FROZEN_DIGESTS_V1','claim':'SOFT_ONLY',
        'sha256_by_name':{n:sha(out/n) for n in NAMES}})
    print('D13 source/independent Fraction parity 3/3; five frozen stage files')

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True);v=a.parse_args()
    run(v.root,v.out)
