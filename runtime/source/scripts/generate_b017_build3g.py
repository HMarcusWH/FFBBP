#!/usr/bin/env python3
"""Private Build3G finite categorical primitive certificate generator."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ffbbp.b017_build3g_popgroup import generate

if __name__ == '__main__':
    root=Path(__file__).resolve().parents[1]
    report=generate(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',
                    root/'evidence/b017_build3g_stage')
    print(report['reviewed_population_parent_rows'], report['reviewed_group_event_outcomes'],
          report['two_epoch_exact_decomposition_hybrid_population_group_TV_upper_18dp'])
