from pathlib import Path
import zipfile,sys
import numpy as np
import pytest
from ffbbp.b16_bridge import from_frozen
from ffbbp import Budget
from ffbbp.reference import likelihood_a,likelihood_b
from ffbbp.pmbm import PMBM

@pytest.fixture(scope='module')
def frozen(tmp_path_factory):
 d=tmp_path_factory.mktemp('frozen-b16');r=Path(__file__).parents[1]
 z=next((r/'frozen').glob('*MPFR256*.zip'));zipfile.ZipFile(z).extractall(d)
 base=d/'FFBBP_B16_JANOSSY_MPFR256'/'baseline';sys.path.insert(0,str(base))
 from ffbbp_v198b.model import example
 from ffbbp_v198b.continuous_numerical import GaussianAR1
 from ffbbp_v198b.reference_a import conditional
 m=example(T=3,observations=((-0.2,),(.4,),(-.1,)));assert m.digest()=='7004149342c03dd395ed30a35775576553ff9c091c1f0fedb90e610e9a9aa885'
 return m,GaussianAR1(.1,.8,.35,.05,.7),conditional

@pytest.mark.parametrize('seed',range(8))
def test_b16_law_to_new_pmbm(seed,frozen):
 original,prior,old=frozen;model,scans,receipt=from_frozen(original,prior);f=np.random.default_rng(seed).normal(size=3)*2
 b=Budget(max_hypotheses=None,history_lag=None);a=likelihood_a(model,scans,f[:,None],b);bb=likelihood_b(model,scans,f[:,None],b);p=PMBM(model,b)
 for s,z in zip(scans,f):p.update(s,[z])
 oldresult=old(original,tuple(f))
 assert np.exp(a['log_evidence'])==pytest.approx(oldresult['full'],rel=3e-12,abs=1e-15)
 assert a['log_evidence']==pytest.approx(bb['log_evidence'],abs=1e-11)
 assert a['log_evidence']==pytest.approx(p.log_evidence,abs=1e-11)
 assert model.field_prior['drift']==[.05]
