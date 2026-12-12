"""Add-only sequential D24BN trace-context adapter; original reviewer unchanged.

The issued C06 certificate uses a cold pure population-kernel cache; C08 uses
that cache after C06. Authenticate the actual C06 certificate before using it
as the C08 primer. This adapter does not change any numerical calculation,
certificate, assertion, source digest, tolerance, or release permission.

Supported envelope: sequential calls on the main thread. It is not a lock on
other users of the process-wide cache and makes no concurrent-trace claim.
"""
from __future__ import annotations
import threading
from pathlib import Path
from ffbbp.variable_group import VariableCardinalityGroupModel
from tools import verify_d24bn_independent as original

CASES = original.CASES
Reject = original.Reject


def check_one(root, cert_dir, case):
    """Review one original issued case under its authenticated cache context."""
    if case not in CASES:
        raise Reject('unknown original case')
    if threading.current_thread() is not threading.main_thread():
        raise Reject('D24BN issued-context adapter is sequential main-thread only')
    root, cert_dir = Path(root), Path(cert_dir)
    VariableCardinalityGroupModel.population_kernel.cache_clear()
    if case == CASES[1]:
        original.check_one(root, cert_dir, CASES[0])
    return original.check_one(root, cert_dir, case)
