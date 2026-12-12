"""Recompute and hash-check the four frozen D3 research outputs."""
from pathlib import Path
import hashlib,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[1]
evidence=ROOT/'evidence/e7_e3g_d3_research'

def run():
    with tempfile.TemporaryDirectory(prefix='ffbbp-d3-') as td:
        for q in (1,2,3):
            actual=Path(td)/f'SOURCE_SURVIVOR_Q{q}.json'
            subprocess.run([sys.executable,str(ROOT/'scripts/e7_e3g_d3_research.py'),
                '--order',str(q),'--out',str(actual)],cwd=ROOT,check=True,
                stdout=subprocess.DEVNULL)
            ref=evidence/f'SOURCE_SURVIVOR_Q{q}.json'
            if actual.read_bytes()!=ref.read_bytes():
                raise AssertionError(f'frozen source D3 q{q} differs')
            print(f'PASS: q{q} byte identical sha256={hashlib.sha256(ref.read_bytes()).hexdigest()}')
        actual=Path(td)/'INDEPENDENT_105D_Q123.json'
        subprocess.run([sys.executable,str(ROOT/'scripts/verify_e7_e3g_d3_mpmath_independent.py'),
            '--scenario',str(ROOT/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json'),
            '--reports',*[str(evidence/f'SOURCE_SURVIVOR_Q{q}.json') for q in (1,2,3)],
            '--out',str(actual)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
        ref=evidence/'INDEPENDENT_105D_Q123.json'
        if actual.read_bytes()!=ref.read_bytes():
            raise AssertionError('independent 105d D3 frozen output differs')
        print(f'PASS: independent 105d byte identical sha256={hashlib.sha256(ref.read_bytes()).hexdigest()}')
    print('D3: 4/4 frozen outputs byte-identical, SOFT_ONLY / ABSTAIN')

if __name__=='__main__':run()
