"""Source-free high-precision diagnostic of D15 exact parent/child Beta moments.

No FFBBP numerical interval or polynomial integrator is imported; high-precision
mpmath quadrature is supplementary evidence, NOT an exact-rational proof.
"""
import argparse,json
from pathlib import Path
import mpmath as mp
SCHEMA='FFBBP_D15_SOURCE_FREE_PARENT_CHILD_BETA_MOMENT_NUMERICAL_DIAGNOSTIC_V1'

def compute(dps=85):
 mp.mp.dps=dps
 specs=((mp.mpf(2),mp.mpf(2),mp.mpf(9)),(mp.mpf(5)/2,mp.mpf(2),mp.mpf(8)))
 rows=[]
 for j,(a,b,kappa) in enumerate(specs):
  for y0,y1 in ((mp.mpf(0),mp.mpf(1)),(mp.mpf(0),mp.mpf(1)/2),(mp.mpf(1)/2,mp.mpf(1))):
   for k in (0,2,4):
    n=4
    def raw(y):
     w=y*y;ac=a+kappa*w;bc=b+kappa*(1-w)
     weight=mp.binomial(n,k)*mp.rf(ac,k)*mp.rf(bc,n-k)/mp.rf(ac+bc,n)
     prior=2*y*w**(a-1)*(1-w)**(b-1)/mp.beta(a,b)
     return prior*weight
    v=mp.quad(raw,[y0,y1])
    rows.append({'axis':j,'degree':n,'index':k,'y0':mp.nstr(y0,12),'y1':mp.nstr(y1,12),
                 'numeric_joint_beta_binomial_moment':mp.nstr(v,dps-12)})
 return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN',
  'high_precision_digits':dps,'independent_parent_Beta_density_and_conditional_Beta_binomial_rising_factorials':True,
  'source_free_integrals':rows,'exact_rational_certificate_from_this_diagnostic':False,
  'continuous_W_posterior_or_physical_detection':False}

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args()
 r=compute();Path(a.out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 print('PASS source-free beta moment diagnostics',len(r['source_free_integrals']))
