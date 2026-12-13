"""D24O independent 65-digit differentiation of complete frozen mixed source.
Diagnostic corroboration only, not proof of uniform interval Hessian enclosure.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
import mpmath as mp
from scripts.e7_e3g_d15_freeze import load
from scripts.e7_e3g_d24m_independent_derivative import independent_f,M
from ffbbp.e7_e3g_d24o_newborn_taylor import mixed_newborn_second_derivative
from ffbbp.e7_e3g_d24j_mixed_births import _mixed_group_row
from ffbbp.e7_e3g_d17_complete_late_pair import _mark_constants

def run():
    mp.mp.dps=65
    m,p,_=load(Path(__file__).resolve().parents[1]);groups=_mixed_group_row(m);gauss=_mark_constants(m,p)
    probes=[(0,0,0,Q(-1,4),Q(1,8)),(1,1,0,Q(1,3),Q(-1,10)),
            (0,1,1,Q(1,9),Q(1,5)),(1,0,1,Q(-1,12),Q(3,10))]
    for field,oldsite,oldext,x,y in probes:
        value=mp.diff(lambda r:independent_f(m,p,oldsite,oldext,field,M(x),r),M(y),2)
        iv=mixed_newborn_second_derivative(m,p,field,oldsite,oldext,groups,
               ((x,x),(y,y)),gauss)
        if not M(iv[0])<=value<=M(iv[1]):
            raise AssertionError(f'D24O independent g_yy mismatch {field,oldsite,oldext}')
        print('D24O independent y-derivative',field,oldsite,oldext,mp.nstr(value,23),flush=True)
    return len(probes)
if __name__=='__main__':print('D24O independent derivative checks',run())
