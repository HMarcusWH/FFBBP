"""D24BB test-only subprocess destructive SQLite transaction probe.
Exit code 73 is deliberate and must not be mistaken for a passed worker.
"""
import os,sys
from ffbbp.d24bb_clock_journal import ClockPosteriorOwner,issue

def fail(where):
    if where==sys.argv[2]:os._exit(73)
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: fault_inject.py DB STEP')
    o=ClockPosteriorOwner(sys.argv[1]);g=o.verify()['generation']
    o.commit(issue('CC',2,'SCHEDULED_MISSING'),expected_generation=g,fail_at=fail)
