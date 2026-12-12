#!/usr/bin/env python3
"""Deterministically regenerate frozen Build3D LOCAL source binary64 witnesses."""
from pathlib import Path
import json
from ffbbp.b017_build3d_binary64_witness import generate
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    idx=generate(ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',
                 ROOT/'evidence/b017_build3d_stage')
    print(json.dumps(idx,sort_keys=True))
