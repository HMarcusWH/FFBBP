"""Fresh hosted elaboration of the separate pinned analytical sources."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import tempfile

spec = importlib.util.spec_from_file_location('kit', Path(__file__).with_name('check_batch12_47.py'))
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    out = parser.parse_args().out.resolve()
    out.mkdir()
    meta, ledger, trees, _, original = kit.inputs()
    frozen = trees['analytical']
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)/'analytical'
        kit.materialize(root, frozen)
        compiler = kit.run(root, 'lean', '--version')
        lake = kit.run(root, 'lake', '--version')
        kit.check_toolchain(compiler, lake)
        (out/'compiler.txt').write_bytes(compiler)
        (out/'lake.txt').write_bytes(lake)
        (out/'lake-manifest.json').write_bytes(frozen['lake-manifest.json'])
        sources = ['verification/analytical/'+r['source'] for r in original['records']]
        residuals = {k: 'verification/analytical-residual/Batch12_45'+k+'.lean' for k in 'BCDE'}
        kit.check(len(sources) == len(set(sources)) == 16, 'analytical source count')
        modules = sorted({m for path in sources + list(residuals.values())
                          for m in re.findall(r'^import\s+(Mathlib\.[\w.]+)', frozen[path].decode(), re.M)})
        kit.check(modules, 'no imported modules')
        subprocess.run(['lake', 'exe', 'cache', 'get', *modules], cwd=root, check=True)
        kit.check_dependencies(root, frozen['lake-manifest.json'])
        logs = {'original': {'compiler.txt': compiler}}
        (out/'analytical-logs').mkdir()

        def elaborate(source, dest):
            print('Checking', source, flush=True)
            with (out/dest).open('xb') as f:
                subprocess.run(['lake', 'env', 'lean', '-DwarningAsError=true', source],
                               cwd=root, stdout=f, stderr=subprocess.STDOUT, check=True)
            return (out/dest).read_bytes()

        for src in sources:
            log = 'analytical-logs/'+Path(src).stem+'.log'
            logs['original'][log] = elaborate(src, log)
        for k, src in residuals.items():
            prefix = 'batch12-45'+k.lower()
            log = prefix+'-lean.log'
            logs[k] = {prefix+'-compiler.txt': compiler, log: elaborate(src, log)}
        for path, data in frozen.items():
            kit.exact_file(root, path, data)
        kit.check_dependencies(root, frozen['lake-manifest.json'])
        # Use the original validators in a separate clean tree.
        clean = Path(work)/'check'
        kit.materialize(clean, frozen)
        result = kit.analytical_replay(clean, logs, original, ledger)
        result.update(commit=meta['analytical']['commit'], elaborated=len(sources)+len(residuals),
                      dependencies='locked Mathlib cache', independent_review=False, release_authorized=False)
        (out/'comparison.json').write_text(json.dumps(result, indent=2)+'\n')
        print(json.dumps(result))


if __name__ == '__main__':
    main()
