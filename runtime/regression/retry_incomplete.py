"""Re-run only missing identities from a prior sweep, one test module at a time."""
from collections import defaultdict
from pathlib import Path
import argparse, json, sys

sys.dont_write_bytecode=True
from run import BASE, check, selections, source_id, sweep, verify


def select(report, groups, *, partial=False):
    if report['source_sha256'] != source_id() or report['release_authorized'] is not False:
        raise ValueError('different source revision or authority')
    todo=defaultdict(dict)
    known={tag:(name,ids) for name,group in groups.items() for tag,ids in group.items()}
    if not set(report['runs'])<=known.keys():
        raise ValueError('unknown batch identity')
    for tag,(group,expected) in sorted(known.items()):
        row=report['runs'].get(tag)
        if row is None:
            if partial: continue
            missing=expected
        else:
            missing=set(row['missing'])
            if (not missing<=expected or row['unexpected'] or row['expected']!=len(expected)
                    or len(missing)+row['observed']!=len(expected)):
                raise ValueError('inconsistent identity list '+tag)
        if not missing: continue
        if group=='legacy109':
            if missing!=expected: raise ValueError('partial legacy receipt')
            todo[group][tag]=expected
            continue
        for key in missing:
            module=key.split('::')[0]
            if not all(name.isidentifier() for name in module.split('.')):
                raise ValueError('invalid test module')
            todo[group].setdefault(tag+'--'+module,set()).add(key)
    return todo


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--jobs',type=int,choices=range(1,5),default=1)
    parser.add_argument('--partial',action='store_true',help='Only retry batches already listed as incomplete')
    opt=parser.parse_args()
    check()
    verify()
    groups=select(json.loads(opt.report.read_bytes()),selections(),partial=opt.partial)
    if not groups:
        print('No interrupted batches to retry')
        return 0
    if opt.out.resolve().is_relative_to(BASE):
        parser.error('choose an output outside the source bundle')
    opt.out.mkdir(mode=0o700,parents=True,exist_ok=False)
    report=sweep(groups,opt.out.resolve(),opt.jobs)
    check()
    return int(not all(item['all_passed'] for item in report['runs'].values()))


if __name__=='__main__':raise SystemExit(main())
