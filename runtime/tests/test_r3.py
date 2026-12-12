"""Ensure partial numerical evidence and dependency preflights never promote failures."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'regression/r3'))
import compatibility as compat
import numerical as audit
sys.path.pop(0)


class R3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=json.loads((ROOT/'records/r3_observations.json').read_bytes())
        cls.result=json.loads((ROOT/'records/r3_results.json').read_bytes())

    def test_inventory(self):
        lanes=compat.plan()
        self.assertEqual(len(compat.frozen_source()),2918)
        self.assertEqual(sum(len(lanes[lane]) for lane in compat.NATIVE),63)
        self.assertEqual(sum(len(lanes[lane]) for lane in compat.HOST),11)
        self.assertEqual(len(lanes['strict']),18)
        self.assertEqual(len(lanes['assets'])+len(lanes['stack']),13)

    def test_evidence(self):
        lanes=compat.plan()
        self.assertEqual(len(self.result['strict_and_controls']),4)
        source=json.loads((ROOT/'records/r3_source.json').read_bytes())
        identity=audit.digest(source)
        for group in self.result['strict_and_controls']:
            self.assertEqual(identity,group['source_sha256'])
            lane=group['lane']
            raw=self.raw['receipts'][group['preflight']['profile']+'-'+lane]
            for f,key in (('tests.xml','test_xml_sha256'),('run.log','run_log_sha256')):
                self.assertEqual(hashlib.sha256(raw[f].encode()).hexdigest(),group[key])
            observed={}
            for c in ElementTree.fromstring(raw['tests.xml']).iter('testcase'):
                k=c.get('classname')+'::'+c.get('name')
                self.assertNotIn(k,observed)
                self.assertIn([e.tag for e in c],([],['failure']))
                observed[k]=('failed' if len(c) else 'passed',)
            result=compat.classify(lanes[lane],observed,group['returncode'])
            self.assertEqual(result['passed'],lane!='strict')
            self.assertEqual(result,{k:group[k] for k in result})
            self.assertFalse(group['release_authorized'])

    def test_refuse_new_or_missing_and_skips(self):
        for observed in ({},{'wrong':('passed',)},{'a':('unknown',)}):
            with self.assertRaises(ValueError):
                compat.classify(['a'],observed,0)
        self.assertFalse(compat.classify(['a'],{'a':('skipped',)},0)['passed'])
        self.assertFalse(compat.classify(['a'],{'a':('passed',)},1)['passed'])

    def test_vendor_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=root/'a'
            p.write_bytes(b'original')
            expected={'a':compat.sha(p)}
            self.assertEqual(compat.tree(root,expected),1)
            p.write_bytes(b'different')
            with self.assertRaisesRegex(ValueError,'digest'):
                compat.tree(root,expected)
            p.write_bytes(b'original')
            bad=root/'unexpected.pyc'
            bad.write_bytes(b'')
            with self.assertRaisesRegex(ValueError,'extra entry'):
                compat.tree(root,expected)
            bad.unlink()
            bad.symlink_to(p)
            with self.assertRaisesRegex(ValueError,'linked'):
                compat.tree(root,expected)
            bad.unlink()
            p.unlink()
            with self.assertRaisesRegex(ValueError,'missing'):
                compat.tree(root,expected)

    def test_native_refusal(self):
        with patch.object(compat,'frozen_source'), patch.object(compat,'version',return_value=None):
            data=compat.preflight(['r03','u08b'],'reference')
        self.assertFalse(data['ready'])
        self.assertFalse(data['tests_executed'])
        self.assertEqual(set(data['inputs']),{'graph','tracker','detector'})
        self.assertFalse(any(row['verified'] for row in data['inputs'].values()))
        self.assertIn('torch expected 2.10.0+cpu',data['lanes']['r03']['blockers'])
        with self.assertRaisesRegex(ValueError,'failed preflight'):
            compat.execute(data,'r03',None,None,None)

    def test_environment_separation(self):
        root=Path('/tmp')
        stage=root/'stage'
        with patch.dict('os.environ',{'U08C_NATIVE_PROCESS':'1','PYTEST_ADDOPTS':'--lf'}):
            exact=compat.environment('strict',stage,root,None,None)
            graph=compat.environment('u08b',stage,root,None,root)
            byte=compat.environment('r03',stage,root,root,None)
        self.assertNotIn('PYTEST_ADDOPTS',exact)
        self.assertNotIn('U08C_NATIVE_PROCESS',exact)
        self.assertNotIn('U08C_NATIVE_PROCESS',graph)
        self.assertEqual(graph['U08B_XXHASH_ROOT'],str(root))
        self.assertEqual(byte['U08C_NATIVE_PROCESS'],'1')
        self.assertEqual(byte['R02_CHECKPOINT'],str(root/'checkpoint.pth'))

    def test_screen_is_distinct(self):
        for stack,measurement in self.raw['measurements'].items():
            result=audit.evaluate(measurement)
            self.assertEqual(result,self.result[stack])
            self.assertTrue(result['screen_passed'])
            self.assertFalse(result['acceptance_changed'])
            self.assertEqual(result['exact_observations'],{'s8e':False,'d18':False,
                                                          'r83_component_hash_matches':0})
            self.assertEqual(result['uncompared_original_full_rows'],8)

    def test_alerts(self):
        for group,field,value in [
            ('D18','both_inside_rational_bounds',False),
            ('D18','decision_changed',True),
            ('S8E','decision_changes',['W001']),
            ('S8E','own_seals_valid',False),
            ('S8E','family_posterior',{'max_abs':0.125,'compared':392}),
            ('R83','base_projection_mean',{'max_abs':0,'compared':7})]:
            data=deepcopy(self.raw['measurements']['primary'])
            data[group][field]=value
            self.assertFalse(audit.evaluate(data)['screen_passed'])
        data=deepcopy(self.raw['measurements']['primary'])
        data['R83']['components'][0]['numerical_check']['mean_max_abs']=1e-6
        self.assertFalse(audit.evaluate(data)['screen_passed'])
        self.assertFalse(audit.small(float('nan'),1.))
        self.assertFalse(audit.small(True,1.))

    def test_missing_originals_cannot_be_substituted(self):
        data=deepcopy(self.raw['measurements']['primary'])
        rows=data['R83']['components']
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'component.json'
            path.write_text(json.dumps({row['fixture']:row['regenerated_row'] for row in rows}))
            with self.assertRaisesRegex(ValueError,'original component digest'):
                audit.evaluate(data,path)
        rows[0]['regenerated_row']['posterior_mean'][0]=0.1
        with self.assertRaisesRegex(ValueError,'row binding'):
            audit.evaluate(data)

    def test_compare_full_rows(self):
        self.assertTrue(audit.compare_full({'x':[1.,'a']},{'x':[1.+1e-15,'a']}))
        self.assertFalse(audit.compare_full({'x':[1.,'a']},{'x':[1.+1e-5,'a']}))
        self.assertFalse(audit.compare_full([True],[1]))
        self.assertFalse(audit.compare_full({'x':1},{'y':1}))


if __name__=='__main__':
    unittest.main()
