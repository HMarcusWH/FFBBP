"""Deterministically emit the B017 private Build3H conditional common-law receipt."""
from pathlib import Path
from ffbbp.b017_build3h_common_law import produce,canonical
import sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
out=Path(sys.argv[2]) if len(sys.argv)>2 else root/'evidence/b017_build3h_stage/BUILD3H_COMMON_INDEX_LAW.json'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_bytes(canonical(produce(root)))
print(out)
