"""One process for simulator capability reporting and an unmodified pytest session."""
import sys, ctypes, json, glob, os, platform
import numpy as np
from scipy.special import roots_jacobi
import scipy, pytest
from numpy._core._multiarray_umath import __cpu_features__
libs={}
for folder in ('numpy','scipy'):
    path,=glob.glob('/usr/lib/python3/dist-packages/'+folder+'.libs/*openblas*.so*')
    lib=ctypes.CDLL(path)
    name=getattr(lib,'scipy_openblas_get_corename'+('64_' if folder=='numpy' else ''))
    name.restype=ctypes.c_char_p
    libs[path]=name().decode('ascii')
profile=dict(blas=libs,numpy=np.__version__,scipy=scipy.__version__,pytest=pytest.__version__,python=sys.version,simd=sorted(k for k,v in __cpu_features__.items() if v),machine=platform.machine())
print('ARITHMETIC '+json.dumps(profile,sort_keys=True),flush=True)
if not __cpu_features__.get('AVX512_SKX'): raise RuntimeError('No AVX-512 SKX execution path')
sys.exit(pytest.main(['-vv','--color=no','-p','no:cacheprovider','--tb=short','--rootdir=/kit/source','--junitxml=/tmp/tests.xml','@/selectors']))
