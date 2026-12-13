#!/usr/bin/env python3
"""Generate complete frozen C06/C08 q2 path multiplication evidence; PRIVATE."""
from pathlib import Path
from ffbbp.b017_build3e_path_accumulation import generate

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    print(generate(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',root/'evidence/b017_build3e_stage',progress=True))
