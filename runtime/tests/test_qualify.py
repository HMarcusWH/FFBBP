import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('qualify',Path(__file__).resolve().parents[1]/'qualify.py')
q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)


class Qualify(unittest.TestCase):
    def test_p95_and_worst_peak(self):
        rows = [dict(wall_s=i,peak_rss_kib=i) for i in range(1,21)]
        data=q.times(rows)
        self.assertEqual(data['wall_s']['median'],10.5)
        self.assertEqual(q.gates(data,dict(wall_s=19,peak_rss_kib=19)), ['peak_rss_kib'])
        self.assertEqual(q.gates(data,dict(wall_s=18,peak_rss_kib=20)), ['wall_s'])

    def test_nonfinite_or_missing(self):
        for xs in ([],[-1],[float('nan')],[float('inf')]):
            with self.assertRaises(ValueError):
                q.summary(xs)
        for limit in (False,0,float('inf'),float('nan')):
            with self.assertRaises(ValueError):
                q.gates({},dict(wall_s=limit))

    def test_external_packet_is_unfilled_and_scoped(self):
        spec = importlib.util.spec_from_file_location('build',q.ROOT/'ffbbp_build.py')
        build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build)
        packet = build.review_packet()
        self.assertEqual(len(packet['tasks']), 74)
        self.assertTrue(all(item['disposition'] is None for item in packet['tasks']))
        groups = list(packet['tracks'].values())
        self.assertEqual(sum(len(x['signers']) for x in groups),10)
        slots = [slot for group in groups for slot in group['slots']]
        self.assertEqual(len(set(x['id'] for x in slots)),24)
        self.assertTrue(all(x['attachment_sha256'] is None for x in slots))
        self.assertEqual(packet['intake_status']['status'],'BLOCKED_EXTERNAL_DEPENDENCIES')
        self.assertFalse(packet['release_authorized'])
