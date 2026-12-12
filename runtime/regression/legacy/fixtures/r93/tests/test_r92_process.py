"""R92 isolated process and kernel-host evidence, no artificial cgroup admission."""
import json,os,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from hashlib import sha256
from test_r92 import S,N,C1,evt,FIXTURE,PROTO,HERE
from ffbbp.p1_c4b_cgroup import CgroupV2,Limits
from ffbbp.p1_c3_store import Refusal as C4Refusal

WORK=HERE/'code/r92_process_worker.py'
class Process(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='r92proc-')
        self.root=Path(self.tmp.name);self.root.chmod(0o700)
        self.s=S.SyntheticResearchService(self.root,fixture_path=FIXTURE,source_protocol_path=PROTO,mode='all_scores',create=True)
        self.env={**os.environ,'PYTHONPATH':str(HERE/'source'),'PYTHONDONTWRITEBYTECODE':'1'}
    def tearDown(self):self.tmp.cleanup()
    def cmd(self,action,packet=None,*,ready=None,go=None,out=None):
        cmd=[sys.executable,str(WORK),'--root',str(self.root),'--fixture',str(FIXTURE),
             '--protocol',str(PROTO),'--action',action]
        for key,value in [('packet',packet),('ready',ready),('go',go),('out',out)]:
            if value:cmd+=['--'+key,str(value)]
        return cmd
    def pkt(self,e,head=None):
        return {'schema':S.MUTATION,'shape_request':C1.synthetic_request('INSPECT_SYNTHETIC_SOFT_POSTERIOR'),
                'event':e,'expected_head':head or self.s._open_owner().verify()['head']}
    def file(self,name,doc):
        p=self.root/name;p.write_text(json.dumps(doc,sort_keys=True)+'\n');return p
    def runworker(self,action,packet=None,*,expected=0):
        p=self.file('packet-'+str(time.monotonic_ns())+'.json',packet) if packet is not None else None
        r=subprocess.run(self.cmd(action,p),env=self.env,capture_output=True,text=True,timeout=16)
        self.assertEqual(r.returncode,expected,(action,r.stderr,r.stdout));return json.loads(r.stdout) if r.stdout else None
    def test_01_distinct_processes_same_head_only_one_wins(self):
        head=self.s._open_owner().verify()['head'];packets=[self.pkt(evt(i,1,'UNAVAILABLE'),head) for i in (0,1)]
        go=self.root/'GO';runs=[]
        for i,packet in enumerate(packets):
            pa=self.file('race-input-'+str(i)+'.json',packet)
            rd=self.root/f'READY{i}';out=self.root/f'OUT{i}'
            proc=subprocess.Popen(self.cmd('apply',pa,ready=rd,go=go,out=out),env=self.env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            runs.append((proc,rd,out))
        try:
            deadline=time.monotonic()+10
            while (not all(rd.exists() for _,rd,_ in runs)) and time.monotonic()<deadline:time.sleep(.01)
            self.assertTrue(all(rd.exists() for _,rd,_ in runs))
            go.write_text('GO\n')
            for proc,rd,out in runs:
                stdout,stderr=proc.communicate(timeout=12)
                self.assertEqual(proc.returncode,0,(stdout,stderr))
            results=[json.loads(out.read_text()) for _,rd,out in runs]
            self.assertEqual(sum(x['status']=='DONE' for x in results),1,results)
            self.assertEqual(sum(x['reason']=='R90_STALE_EXPECTED_HEAD' for x in results if x['status']=='REFUSED'),1,results)
            self.assertEqual(self.s._open_owner().verify()['total_revisions'],1)
        finally:
            for proc,_,_ in runs:
                if proc.poll() is None:proc.kill();proc.wait()
    def test_02_cross_process_duplicate_idempotence(self):
        a=self.pkt(evt(0,1,'UNAVAILABLE'))
        self.assertEqual(self.runworker('apply',a)['status'],'DONE')
        ret=self.runworker('apply',self.pkt(evt(0,1,'UNAVAILABLE')))
        self.assertEqual(ret['data']['status'],'IDEMPOTENT_DUPLICATE')
        self.assertEqual(self.s._open_owner().verify()['total_revisions'],1)
    def test_03_cross_process_correction_retract_restore(self):
        seq=[evt(0,1,'UNAVAILABLE'),evt(1,1,'AVAILABLE_EMPTY',hi=0,lo=0),evt(2,1,'FULL_MARKS',hi=1,lo=0)]
        for e in seq:self.assertEqual(self.runworker('apply',self.pkt(e))['status'],'DONE')
        a=self.runworker('state')['data']
        for e in (evt(1,2,'FULL_MARKS',hi=1,lo=0),evt(1,3,'RETRACT'),evt(1,4,'AVAILABLE_EMPTY',hi=0,lo=0)):
            self.assertEqual(self.runworker('apply',self.pkt(e))['status'],'DONE')
            if e['kind']=='RETRACT':self.assertEqual(self.runworker('state')['data']['status'],'REFUSE_INCOMPLETE_OR_RETRACTED_FACTOR_SET')
        b=self.runworker('state')['data'];self.assertEqual(b['path_posterior'],a['path_posterior'])
        self.assertEqual(b['journal_length'],6);self.assertNotEqual(b['journal_head'],a['journal_head'])
    def test_04_kill_after_begin_before_commit_rollback(self):
        before=self.s._open_owner().verify()
        self.runworker('crash-precommit',expected=61)
        self.assertEqual(self.s._open_owner().verify(),before)
        self.assertEqual(self.runworker('apply',self.pkt(evt(0,1,'UNAVAILABLE')))['status'],'DONE')
    def test_05_kill_after_commit_before_ack_reopen(self):
        self.runworker('crash-postcommit',self.pkt(evt(0,1,'UNAVAILABLE')),expected=63)
        self.assertEqual(self.s._open_owner().verify()['total_revisions'],1)
        idem=self.runworker('apply',self.pkt(evt(0,1,'UNAVAILABLE')))
        self.assertEqual(idem['data']['status'],'IDEMPOTENT_DUPLICATE')
    def test_06_off_process_identity_tamper_refused(self):
        self.runworker('apply',self.pkt(evt(0,1,'UNAVAILABLE')))
        code="import sqlite3,sys;db=sqlite3.connect(sys.argv[1]);db.execute('UPDATE identity SET count=3 WHERE id=1');db.commit()"
        r=subprocess.run([sys.executable,'-c',code,str(self.s.path)],capture_output=True,text=True,env=self.env)
        self.assertEqual(r.returncode,0)
        with self.assertRaises(N.Refusal):self.s.state()
    def test_07_cross_process_retractions_not_unavailable(self):
        for e in (evt(0,1,'UNAVAILABLE'),evt(1,1,'AVAILABLE_EMPTY',hi=0,lo=0),evt(2,1,'FULL_MARKS',hi=1,lo=0),evt(1,2,'RETRACT')):
            self.runworker('apply',self.pkt(e))
        self.assertEqual(self.s.state()['active_epoch_ids'],[0,2])
        self.assertEqual(self.s.state()['status'],'REFUSE_INCOMPLETE_OR_RETRACTED_FACTOR_SET')
    def test_08_revision_budget_capped(self):
        for e in (evt(0,1,'UNAVAILABLE'),evt(1,1,'AVAILABLE_EMPTY',hi=0,lo=0),evt(2,1,'FULL_MARKS',hi=1,lo=0)):
            self.s.submit_revision(self.pkt(e))
        for revision in range(2,11):
            e=evt(1,revision,'AVAILABLE_EMPTY',hi=0,lo=0)
            self.s.submit_revision(self.pkt(e))
        self.assertEqual(self.s.state()['journal_length'],12)
        with self.assertRaises(S.Refusal):self.s.submit_revision(self.pkt(evt(1,11,'AVAILABLE_EMPTY',hi=0,lo=0)))
    def test_09_actual_kernel_cgroup_refuses_non_delegated_host(self):
        p=Path('/sys/fs/cgroup')
        if not p.is_dir():self.skipTest('no cgroup2 mount present: must not claim acceptance')
        limits=Limits(memory_max=256*1024**2,cpu_quota_us=25000,cpu_period_us=100000,pids_max=16,cpu_time_us=1000000)
        try:CgroupV2(p,limits)
        except C4Refusal as e:
            self.assertIn(str(e),('C4B_CGROUP_MOUNT_READ_ONLY','C4B_CONTROLLERS_NOT_DELEGATED','C4B_DELEGATION_NOT_WRITABLE','C4B_KERNEL_FILE_UNAVAILABLE'))
        else:self.fail('Host unexpectedly delegated; must execute separate live host qualification')
    def test_10_unpinned_source_reference_refused(self):
        with tempfile.TemporaryDirectory() as d:
            altered=Path(d)/'f.json';altered.write_bytes(FIXTURE.read_bytes()+b' ')
            with self.assertRaises(S.Refusal):S.SyntheticResearchService(self.root,fixture_path=altered,source_protocol_path=PROTO,mode='all_scores')

if __name__=='__main__':unittest.main()
