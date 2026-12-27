"""Compare all seven installed journal subcommands with the demo and adaptive oracle."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

root = Path.cwd()
os.umask(0o077)
commands = []


def run(action, *args):
    proc = subprocess.run(['ffbbp-journal', action, *args], text=True, capture_output=True, timeout=160)
    if proc.returncode:
        raise ValueError((action, proc.stderr[:300]))
    if action not in commands:
        commands.append(action)
    return json.loads(proc.stdout)


with tempfile.TemporaryDirectory() as work:
    os.chdir(work)
    Path('db').mkdir(mode=0o700)
    demo = run('demo')
    token = run('init', 'db')
    assert token == run('token', 'db')
    records = []
    for seq, (src, revision, status, value) in enumerate(
        [('C-A', 1, 'OBSERVED', 5), ('C-A', 2, 'WITHDRAWN', None), ('C-A', 3, 'OBSERVED', 2),
         ('O-A', 1, 'OBSERVED', -0.4), ('O-A', 2, 'UNAVAILABLE', None)],
        1
    ):
        change = dict(source=src, revision=revision, status=status, value=value)
        Path('expected.json').write_text(json.dumps(token))
        token = run('revise', 'db', src + '.' + str(revision), 'expected.json', json.dumps(change))
        current = run('current', 'db')
        assert token == run('token', 'db') == current['receipt']
        assert token['generation'] == seq
        point = demo['journey'][seq]
        assert current['result']['numerical_summary']['posterior_mean_estimate'][0] == point['mean']
        assert current['certificate']['mean_interval'] == point['mean_interval']
        records.append(dict(generation=seq, status=status, mean=point['mean']))
    Path('expected.json').write_text(json.dumps(token))
    doc = run('export', 'db')
    Path('export.json').write_text(json.dumps(doc))
    report = run('verify', 'export.json', 'expected.json', '--crosscheck')
    print('Replayed generations', report['verified_generations'])
    assert len(doc['entries']) == 6 and report == demo['replay']
    help_text = subprocess.check_output(['ffbbp-journal', '--help'], text=True, timeout=30)
    advertised = re.search(r'\{([a-z,]+)\}', help_text).group(1).split(',')
    assert set(commands) == set(advertised)
    (root / 'records/journal.json').write_text(json.dumps(
        dict(commands=advertised, updates=records, report=report),
        indent=2
    ) + '\n')
