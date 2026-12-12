#!/usr/bin/env python3
"""Optional independent rebuild of the two historical project files, using their exact bytes.

Run from the package root with the v2.0.1 Overleaf ZIP and original PDF as arguments.
No external assets or network. Requires TeX Live, pdflatex, pdftotext and pdftoppm.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

ZIP = 'dd0bee4c5db9406743dc70f1d42fda8921ca4a70b2de8c306124f15ca73093a4'
PDF = 'f01652e835ec467227740615ec83f2b25fa6535c4a9117649aef307d624fb952'
sha = lambda b: hashlib.sha256(b).hexdigest()


def standalone(modular):
    # Reconstitute each file only inside the clean temporary build directory.
    blocks = []
    main = (modular/'main.tex').read_text(encoding='utf-8')
    for f in sorted([*(modular/'sections').glob('*.tex'), *(modular/'appendices').glob('*.tex'),
                    modular/'references.tex', modular/'generated/amplitude.csv']):
        key = f.relative_to(modular).as_posix()
        name = f.name
        text = f.read_text(encoding='utf-8')
        main = main.replace(key.removesuffix('.tex'), name.removesuffix('.tex'))
        blocks.append(r'\begin{filecontents*}[overwrite]{' + name + '}\n' +
                      text.replace('generated/amplitude.csv', 'amplitude.csv').rstrip('\n') +
                      '\n' + r'\end{filecontents*}' + '\n')
    return ''.join(blocks) + main


def compare(original, modular, single):
    results = {}
    for label, p in [('original',original),('modular',modular),('standalone',single)]:
        layout = subprocess.check_output(['pdftotext','-layout',str(p),'-'])
        results[label] = {'pdf_sha256':sha(p.read_bytes()),'pages':layout.count(b'\x0c'),
                          'layout_sha256':sha(layout),'words_sha256':sha(b' '.join(layout.split()))}
        raster = subprocess.Popen(['pdftoppm','-scale-to','1024',str(p)],stdout=subprocess.PIPE)
        with raster.stdout as stream:
            results[label]['all_pages_ppm_sha256'] = hashlib.file_digest(stream, 'sha256').hexdigest()
        if raster.wait():
            raise ValueError('render failed')
    return {'parent':'v2.0.1','source_zip_sha256':ZIP,'historical_pdf_sha256':PDF,
            'variants':results, 'raster':'pdftoppm -scale-to 1024, all pages, concatenated PPM bytes',
            'identical_across_all_three':{k:len({v[k] for v in results.values()})==1 for k in results['modular']},
            'pdftex':subprocess.check_output(['pdflatex','--version']).decode().splitlines()[0],
            'source_date_epoch':'1797033600','passes_per_variant':3,
            'source_inputs':{'main_sections':16,'appendices':9,'references':'references.tex'},
            'authority':'Historical typesetting check only. No scientific or release acceptance.'}


def reproduce(archive, reference):
    if sha(archive.read_bytes()) != ZIP or sha(reference.read_bytes()) != PDF:
        raise ValueError('v2.0.1 source or reference hash mismatch')
    with tempfile.TemporaryDirectory() as d:
        base=Path(d)
        with zipfile.ZipFile(archive) as z:
            z.extractall(base)
        modular=base/'FFBBP_v2_0_1_Overleaf'
        single=base/'single'
        single.mkdir()
        (single/'main.tex').write_text(standalone(modular),encoding='utf-8')
        env=dict(os.environ,SOURCE_DATE_EPOCH='1797033600',TZ='UTC',FORCE_SOURCE_DATE='1')
        for path in (modular,single):
            for _ in range(3):
                subprocess.run(['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','main.tex'],
                               cwd=path,env=env,stdout=subprocess.DEVNULL,check=True)
            log=(path/'main.log').read_text(errors='replace')
            if re.search(r'undefined references|multiply defined|Overfull|Missing character:',log):
                raise ValueError('historical build needs review')
        return compare(reference,modular/'main.pdf',single/'main.pdf')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('reference',type=Path)
    args=p.parse_args()
    print(json.dumps(reproduce(args.archive, args.reference),indent=2,sort_keys=True))
