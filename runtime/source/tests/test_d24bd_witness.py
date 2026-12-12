"""Source-scoped witness regeneration is deterministic; not external validity."""
from __future__ import annotations
from pathlib import Path
from scripts.run_d24bd import execute


def test_scoped_witness_regenerates_byte_identically(tmp_path):
    execute(tmp_path)
    pinned=Path(__file__).parents[1]/'evidence'/'d24bd'
    for file in ('D24BD_ADMISSION_JOINT_WITNESS.json',
                 'D24BD_INDEPENDENT_READONLY_REVIEW.json',
                 'D24BD_GUARDED_C_O_WORKER_PROBES.json'):
        assert (tmp_path/file).read_bytes()==(pinned/file).read_bytes()
