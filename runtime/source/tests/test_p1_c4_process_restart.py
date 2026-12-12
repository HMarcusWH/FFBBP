"""Actual OS process-host behavior: limits, parent SIGKILL, orphan detection, recovery."""
from __future__ import annotations
import hashlib,json,os,signal,subprocess,sys,time
from pathlib import Path
import pytest
from ffbbp.p1_c4_supervisor import SupervisedSyntheticService,still_live,stop_group

SRC=Path(__file__).resolve().parents[1]
WORKER=SRC/'scripts/p1_c4_native_worker.py'
PROFILE=SRC/'release/P1_C4_LOCAL_HOST_PROFILE.json'

def test_actual_child_kernel_limits_and_no_new_privs(tmp_path):
 payload=PROFILE.read_bytes();cfg=json.loads(payload)
 env={'PATH':'/usr/bin:/bin','PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1',
      'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','FFBBP_C4_PROFILE_SHA256':hashlib.sha256(payload).hexdigest()}
 proc=subprocess.Popen([sys.executable,'-I','-u',str(WORKER)],
      stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
      env=env,start_new_session=True)
 try:
  deadline=time.monotonic()+12
  found=False
  while time.monotonic()<deadline:
   limits=Path(f'/proc/{proc.pid}/limits').read_text()
   status=Path(f'/proc/{proc.pid}/status').read_text()
   if ('NoNewPrivs:\t1' in status and 'Max address space' in limits
        and str(cfg['rlimit_address_space_bytes_per_process']) in limits
        and str(cfg['rlimit_open_files_per_process']) in limits):
    found=True;break
   if proc.poll() is not None:break
   time.sleep(.05)
  assert found, 'Native child did not reach required Linux kernel controls'
  proc.stdin.close()
  proc.wait(timeout=8)
  assert proc.returncode!=0 # No valid fixed-purpose grant supplied
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=5)


def test_real_coordinator_death_orphan_worker_fenced_and_recovered(tmp_path):
 root=tmp_path/'private';root.mkdir(mode=0o700);root.chmod(0o700)
 sleeper=tmp_path/'sleeper.py';sleeper.write_text('import time\ntime.sleep(30)\n')
 state=tmp_path/'jobid.txt'
 script=tmp_path/'coord.py'
 script.write_text('''import sys\nfrom pathlib import Path\nfrom ffbbp.p1_c4_supervisor import SupervisedSyntheticService\ns=SupervisedSyntheticService(sys.argv[1])\nr=s.submit(s.make_request('crash-parent','crash-parent-create'))\nPath(sys.argv[3]).write_text(r['job_id'])\ns.worker_script=Path(sys.argv[2])\ns.step(r['job_id'],s.mutation_request(r['job_id'],'HG_INIT',0,'crash-step','crash-idem'),'HG_INIT')\n''')
 env={**os.environ,'PYTHONPATH':str(SRC),'PYTHONDONTWRITEBYTECODE':'1'}
 coord=subprocess.Popen([sys.executable,str(script),str(root),str(sleeper),str(state)],env=env,
                          stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 worker=None
 try:
  until=time.monotonic()+10
  while time.monotonic()<until:
   if state.exists():
    s=SupervisedSyntheticService(root)
    if s.grants.rows():
     g=s.grants.rows()[0]
     if g['state']=='RUNNING' and still_live(g):worker=g;break
   time.sleep(.05)
  assert worker and still_live(worker), 'Fixture coordinator never admitted real child process'
  os.kill(coord.pid,signal.SIGKILL)
  coord.wait(timeout=5)
  restarted=SupervisedSyntheticService(root)
  job=state.read_text()
  with pytest.raises(ValueError,match='UNRECONCILED_LIVE_WORKER'):
   restarted.recover(job)
  assert still_live(worker)
  assert stop_group(worker,signal.SIGKILL)
  until=time.monotonic()+8
  while still_live(worker) and time.monotonic()<until:time.sleep(.05)
  assert not still_live(worker)
  receipt=restarted.recover(job)
  assert receipt['status']=='NO_NATIVE_COMMIT_RETRY_REQUIRED'
  assert restarted.status(job)['generation']==0
  assert restarted.grants.rows(job)[0]['state']=='FAILED_NO_COMMIT'
 finally:
  if coord.poll() is None:coord.kill();coord.wait(timeout=5)
  if worker and still_live(worker):stop_group(worker,signal.SIGKILL)
