"""Private Linux benchmark and performance gate. Run on a trusted extracted package."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
STAGES = ['hermite','precision','runtime_demo','bounds','science_receipt','dynamic','privacy_audit','conformance']
POLICY = 'PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE'


def summary(seq):
    ordered = sorted(seq)
    if not ordered or any(not math.isfinite(x) or x < 0 for x in ordered):
        raise ValueError('invalid observations')
    return dict(n=len(seq), median=statistics.median(ordered),
                p95=ordered[math.ceil(.95*len(seq))-1], maximum=ordered[-1])


def times(rows):
    if not rows:
        raise ValueError('missing runs')
    return {name:summary([r[name] for r in rows]) for name in rows[0]}


def trial(package):
    """Time the real guarded command in a fresh interpreter, including inventory checks."""
    before = time.perf_counter()
    last, stage = before, 'startup'
    segments, messages = {}, []
    with subprocess.Popen([sys.executable,'-I','-B','-u','ffbbp_build.py','replay'],
                          cwd=package, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True) as process:
        for line in process.stdout:
            if line.startswith('Recomputing '):
                now = time.perf_counter()
                segments[stage], last = now-last, now
                stage = line.split()[1]
            else:
                messages.append(line)
        _, status, usage = os.wait4(process.pid, 0)
        process.returncode = os.waitstatus_to_exitcode(status)
        stop = time.perf_counter()
        segments[stage] = stop-last
    if process.returncode or list(segments) != ['startup', *STAGES]:
        raise RuntimeError('incomplete replay: ' + ''.join(messages)[-900:])
    result = json.loads(''.join(messages))
    if (result.get('recomputed') != STAGES or result.get('release') != POLICY
            or result.get('programme_rebuilt_in_memory') is not True):
        raise ValueError('replay contract')
    return dict(wall_s=stop-before, cpu_s=usage.ru_utime+usage.ru_stime,
                peak_rss_kib=usage.ru_maxrss, **segments)


def compare(paths, runs):
    manifest = {label: hashlib.sha256((root/'MANIFEST.json').read_bytes()).hexdigest()
                for label,root in paths.items()}
    rows = {k: [] for k in paths}
    for i in range(runs):
        for label in list(paths)[::(-1 if i%2 else 1)]:
            row = trial(paths[label])
            rows[label].append(row)
            print(i, label, row['wall_s'], row['peak_rss_kib'], file=sys.stderr, flush=True)
    for k,root in paths.items():
        if hashlib.sha256((root/'MANIFEST.json').read_bytes()).hexdigest() != manifest[k]:
            raise ValueError('package changed during profiling')
    return dict(manifests=manifest, measurements=rows, summary={k:times(v) for k,v in rows.items()})


def warm(runs, workers):
    sys.path[:0] = [str(ROOT/'source'),str(ROOT)]
    from ffbbp.advance_dynamic import Kernel, demo_model, synthetic_epoch
    from ffbbp.advance_batch import Hypothesis, evaluate_hypotheses
    from ffbbp.common import digest
    from ffbbp_build import check
    check()
    model = demo_model(continuous=False)
    obs = [synthetic_epoch(0),synthetic_epoch(1, count=0),synthetic_epoch(2, reading=-.25)]
    jobs = [Hypothesis(Kernel(seconds=t), 400+i) for i,t in enumerate((.5,.75,1,1.25,1.5,2,2.25,3))]
    def run(n):
        start = time.perf_counter()
        result = evaluate_hypotheses(model,obs,jobs,max_evaluations=24576,workers=n)
        return time.perf_counter()-start, digest(result)
    _, reference = run(1)
    raw = []
    for i in range(runs):
        row = {}
        for n in ([1,workers] if i%2==0 else [workers,1]):
            seconds, actual = run(n)
            if actual != reference:
                raise RuntimeError('batch mismatch')
            row[str(n)] = seconds
        raw.append(row)
    return dict(workers=workers, batch_sha256=reference, jobs=len(jobs), evaluations=24576,
                warm_parent=True, includes_worker_startup=True, measurements=raw, seconds=times(raw))


def gates(metrics, limits):
    for k, v in limits.items():
        if type(v) not in (int,float) or not math.isfinite(v) or v <= 0:
            raise ValueError('positive finite budgets required')
    return [k for k,v in limits.items() if metrics[k]['maximum' if k=='peak_rss_kib' else 'p95'] > v]


def main():
    for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
        os.environ[key]='1'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--runs',type=int,default=5, choices=range(1,101),metavar='N')
    parser.add_argument('--warm-batch',type=int,choices=(2,3,4))
    parser.add_argument('--baseline',type=Path, help='trusted earlier package containing ffbbp_build.py')
    parser.add_argument('--max-p95-seconds',type=float)
    parser.add_argument('--max-peak-kib',type=int)
    args = parser.parse_args()
    limits = {k:v for k,v in [('wall_s',args.max_p95_seconds),('peak_rss_kib',args.max_peak_kib)] if v is not None}
    if args.warm_batch and (args.baseline or limits):
        parser.error('budgets and baseline apply only to full replays')
    if args.out.exists() or args.out.resolve().is_relative_to(ROOT):
        parser.error('choose a new output outside the package')
    if not sys.platform.startswith('linux'):
        parser.error('Linux RSS accounting required')
    data = dict(scope=POLICY, python=platform.python_version(), system=platform.system(),
                machine=platform.machine(), threads_per_library=1, runs=args.runs)
    if args.warm_batch:
        data['warm_batch'] = warm(args.runs,args.warm_batch)
    else:
        paths = {'current':ROOT}
        if args.baseline:
            paths['baseline'] = args.baseline.resolve()
        data['cold_replay'] = compare(paths, args.runs)
        metrics = data['cold_replay']['summary']['current']
        data['budgets'] = limits
        data['exceeded'] = gates(metrics,limits)
    with args.out.open('x') as out:
        json.dump(data,out,allow_nan=False,indent=2)
        out.write('\n')
    return 1 if data.get('exceeded') else 0


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    raise SystemExit(main())
