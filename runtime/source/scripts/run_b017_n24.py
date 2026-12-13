"""Source-locked N24 count-only composition CLI."""
import argparse
from pathlib import Path
from ffbbp.b017_n24_count_composition import certify,canon
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--inputs',required=True);a.add_argument('--output',required=True)
 x=a.parse_args();Path(x.output).write_bytes(canon(certify(x.inputs)))
 print('PASS_SCOPED_ONLY N24 count-only composition')
