"""Exact rational reconstruction of B017 survivor Beta shape / moments.

Premise: Beta(a,b) has its standard normalized beta density. This source
coefficient audit is NOT a full original posterior integration or a proof
that previously produced interval enclosures contain the true source integrals.
"""
from fractions import Fraction as F
from pathlib import Path
import hashlib, json
from ffbbp.b017_build3_source_bounds import PROTOCOL_SHA, CASE_SHAS

class Refusal(ValueError):pass

def rational_source(x):
    if type(x) is int:return F(x)
    if type(x) is float:return F.from_float(x)
    raise Refusal('parameter must be JSON finite float or int')

def exact_shapes(protocol):
    raw=Path(protocol).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PROTOCOL_SHA:raise Refusal('frozen protocol hash mismatch')
    d=json.loads(raw)
    cases={r['id']:r for r in d['cases']}
    if not all(c in cases for c in CASE_SHAS):raise Refusal('missing original case')
    model=cases['C08_B1_shift_minus025']['model']['group']
    b0=cases['C06_B1_unavailable_unscheduled']['model']['group']
    if b0['beta_initial']!=model['beta_initial'] or b0['persistence']!=model['persistence']:
        raise Refusal('C06/C08 model shape drift')
    rows=[]
    for j in range(2):
        a,b=[rational_source(x) for x in model['beta_initial'][j]]
        kappa=rational_source(model['persistence'][j]);S=a+b+kappa
        if not a>0 or not b>0 or not kappa>=0:raise Refusal('improper Beta conditional')
        # alpha in [a,a+kappa]; beta=S-alpha; variance quadratic concave.
        amin=a;amax=a+kappa
        midpoint=max(amin,min(amax,S/2))
        varmax=midpoint*(S-midpoint)/(S*S*(S+1))
        rows.append({'axis':j,'initial_alpha_exact':str(a),'initial_beta_exact':str(b),
          'persistence_exact':str(kappa),'survivor_shape_sum_exact':str(S),
          'survivor_mean_min_exact':str(a/S),'survivor_mean_max_exact':str((a+kappa)/S),
          'survivor_variance_max_exact':str(varmax),
          'initial_mean_exact':str(a/(a+b)),
          'proof':'Beta(a+kappa*w,b+kappa*(1-w)); alpha+beta=S; variance alpha*(S-alpha)/(S^2*(S+1)); maximize concave quadratic by clamping S/2'})
    return {'schema':'FFBBP_D24AQ_FROZEN_PARENT_CONDITIONAL_BETA_EXACT_SHAPES_V1',
       'source_protocol_sha256':PROTOCOL_SHA,'cases':list(CASE_SHAS),
       'source_model_sha256':'cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6',
       'source_float_coefficients_interpreted_as_dyadics':True,
       'scope':'ANALYTIC_BETA_SOURCE_SHAPES_ONLY_NOT_W_INTEGRAL',
       'continuous_posterior_global_integral_certified':False,
       'beta_normalization_premise':'standard_beta_normalizing_constant_B(a,b)',
       'rows':rows,'claim':'SOFT_ONLY'}

if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--protocol',default='evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json');ap.add_argument('--output',required=True)
 args=ap.parse_args();Path(args.output).write_text(json.dumps(exact_shapes(args.protocol),indent=2,sort_keys=True)+'\n');print('D24AQ exact Beta shape certificate PASS')
