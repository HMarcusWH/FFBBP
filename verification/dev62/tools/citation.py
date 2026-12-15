"""Validate CFF 1.2.0 and match candidate identity without inventing a release date."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[3]
SCHEMA = '0b8d22140da702d766df318dcff3a91af2f39521298dcf36d76315fd99cc169b'


def validate(schema_path):
    raw = schema_path.read_bytes()
    if sha256(raw).hexdigest() != SCHEMA:
        raise ValueError('CFF schema differs from 1.2.0')
    record = yaml.safe_load((ROOT / 'CITATION.cff').read_bytes())
    version = json.loads((ROOT / 'release/current/edition.json').read_bytes())
    jsonschema.validate(record, json.loads(raw))
    if (record['type'] != 'software' or record['version'] != version['edition']
            or record['repository-code'] != 'https://github.com/HMarcusWH/FFBBP'):
        raise ValueError('Citation and research edition differ')
    if not version['release_authorized'] and 'date-released' in record:
        raise ValueError('Candidate has no release date')
    paper, = record['references']
    guide = (ROOT / 'paper/README.md').read_text(encoding='utf-8')
    if (paper['type'] != 'generic' or paper['authors'] != record['authors']
            or paper['year'] != 2026 or paper['version'] != 'DEV62 revised'
            or not guide.startswith('# ' + paper['title'] + '\n')
            or 'paper/current/FFBBP.pdf' not in paper['notes']):
        raise ValueError('Preprint record and paper companion differ')
    print('Validated CFF 1.2.0 and research edition', record['version'])


if __name__ == '__main__':
    validate(Path(sys.argv[1]))
