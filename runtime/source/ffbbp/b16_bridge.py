"""Explicit law-preserving adapter from the frozen B16 finite-object model.

B16 links use tanh(f/c); the new model uses c*tanh(f/c), so its link
coefficients are divided by c. The Gaussian AR drift and covariance are included
in the new digest. A pointwise bridge does not transfer MPFR certification to
particle inference. Historical 1-D sorted-simplex and symmetric finite-set
1/n! measures give the same Janossy density for distinct marks.
"""
import numpy as np
from .model import Model,MEASURE
from .observations import Scan
from .common import Refusal


def from_frozen(frozen,prior):
    g=np.asarray(frozen.gamma_birth,float)
    if not np.all(g==g[0]):raise Refusal('this source bridge requires time-constant birth-link coefficients')
    c=frozen.clip_scale;D=len(frozen.survival)
    s={'id':'b16_law_bridge','version':'2.0-runtime.1','observation_measure':MEASURE,'birth':list(map(list,frozen.births)),
      'survival':list(frozen.survival),'detection':list(frozen.detection),'transition':list(map(list,frozen.transition)),
      'means':[[v] for v in frozen.offset],'covariances':[[[v]] for v in frozen.observation_variance],
      'field_response':[[[v]] for v in frozen.response],'birth_response':(g[0,:,None]/c).tolist(),
      'survival_response':(np.asarray(frozen.gamma_survival)[:,None]/c).tolist(),'detection_response':(np.asarray(frozen.gamma_detection)[:,None]/c).tolist(),
      'motion_response':(np.asarray(frozen.gamma_motion)[:,:,None]/c).tolist(),'clutter_rate':frozen.clutter_rate,
      'clutter_weights':[1.],'clutter_means':[[frozen.clutter_mean]],'clutter_covariances':[[[frozen.clutter_variance]]],'clip_scale':c,
      'field_prior':{'kind':'gaussian_ar','mean':[prior.mean],'covariance':[[prior.variance]],'transition':[[prior.ar]],'drift':[prior.drift],'process_covariance':[[prior.process_variance]]}}
    model=Model(s);scans=[Scan(t,float(t),'frozen-b16',f'b16-scan-{t}',tuple((y,) for y in row)) for t,row in enumerate(frozen.observations)]
    return model,scans,{'source_model_digest':frozen.digest(),'new_model_digest':model.digest,'conditional_law_bridge':'coefficient/measure mapping tested; no new full-path interval certificate'}
