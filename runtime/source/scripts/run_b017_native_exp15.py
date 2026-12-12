from pathlib import Path
import sys
from ffbbp.b017_native_exp15 import produce,serialize
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: python -m scripts.run_b017_native_exp15 SOURCE_ROOT OUTPUT_FILE')
    root,out=Path(sys.argv[1]),Path(sys.argv[2]);d=produce(root)
    if out.exists():raise SystemExit('refuse existing output')
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(serialize(d));print(d['result'],len(d['rows']))
