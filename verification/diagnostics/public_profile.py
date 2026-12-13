"""Identify the numerical libraries used for the eight public runtime records."""
import ctypes
import json
from pathlib import Path
import platform
import sys

import numpy as np
import scipy
import scipy.special  # load the SciPy numerical libraries before checking dispatch


def core(package, suffix):
    folder = Path(package.__file__).resolve().parent.parent / (package.__name__ + ".libs")
    library, = folder.glob("*openblas*.so*")
    get_name = getattr(ctypes.CDLL(str(library)), "scipy_openblas_get_corename" + suffix)
    get_name.restype = ctypes.c_char_p
    return get_name().decode("ascii")


def main():
    funcs = np.lib.introspect.opt_func_info(func_name="^(exp|log)$", signature="float64")
    actual = {
        "interpreter": sys.implementation.name, "python": platform.python_version(),
        "machine": platform.machine(), "libc": list(platform.libc_ver()),
        "numpy": np.__version__, "scipy": scipy.__version__,
        "numpy_blas": core(np, "64_"), "scipy_blas": core(scipy, ""),
        "float64": {name: funcs[name]["dd"]["current"] for name in ("exp", "log")},
    }
    print(json.dumps(actual, sort_keys=True))
    expected = {
        "interpreter": "cpython", "python": "3.12.16", "machine": "x86_64",
        "libc": ["glibc", "2.41"], "numpy": "2.3.5", "scipy": "1.17.0",
        "numpy_blas": "Haswell", "scipy_blas": "Haswell",
        "float64": {"exp": "AVX2", "log": "AVX2"},
    }
    if actual != expected:
        raise SystemExit("Public replay profile differs in " +
                         ", ".join(k for k in expected if actual[k] != expected[k]))


if __name__ == "__main__":
    main()
