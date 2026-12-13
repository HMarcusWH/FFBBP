#!/usr/bin/env python3
from pathlib import Path
from ffbbp.b017_build3f_row_mixture import generate
if __name__=='__main__':
    r=Path(__file__).resolve().parents[1]
    x=generate(r/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',
               r/'evidence/b017_build3f_stage',r,progress=True)
    for row in x['cases']:
        print(row['case_id'],row['composed_path_multiplication_and_row_mixture_TV_upper_18dp'])
