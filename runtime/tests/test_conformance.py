"""Synthetic tensor and lifecycle regression. Native qualification is always withheld."""
from dataclasses import replace
import json
import unittest
import numpy as np
from ffbbp import advance_conformance as c
from ffbbp.common import Refusal


class Conformance(unittest.TestCase):
    def setUp(self):
        self.parent, _ = c.candidate(c.demo_sample())
        self.rows = c.stream(c.RAW)

    def test_receipt_replay_and_refusals(self):
        record = c.run()
        self.assertEqual(record, json.loads((c.ROOT / 'records/conformance.json').read_bytes()))
        self.assertEqual(len(record['tasks']), 5)
        for task, row in record['tasks'].items():
            self.assertFalse(row['native_execution'])
            self.assertEqual(row['native_parity'], 'UNVERIFIED')
            with self.assertRaises(Refusal):
                c.request_native(task)

    def test_candidate_schema_and_empty(self):
        data = c.demo_sample()
        for change in ({'scale': 1}, {'identity': 1}, {'classes': ('tile', 'tile')},
                       {'classes': ('unknown',)}, {'scores': np.array([np.nan])},
                       {'boxes': np.array([[0., 0., 8., 1.]])}):
            with self.assertRaises(Refusal):
                c.candidate({**data, **change})
        data['masks'][0, 0, 0] = True
        with self.assertRaises(Refusal):
            c.candidate(data)
        data = {k: v[:0] if isinstance(v, np.ndarray) else v for k,v in c.demo_sample().items()}
        data['classes'] = ()
        parent, masks = c.candidate(data)
        self.assertIsNone(parent)
        self.assertEqual(masks.shape, (0, 4, 4))

    def test_crop_and_revision_invalidation(self):
        p = self.parent
        for stale in (replace(p, revision=1), replace(p, xyxy=(0, 1, 3, 3))):
            with self.assertRaises(Refusal):
                c.feature(stale, p.key(), 'RGB', np.ones(2))
            with self.assertRaises(Refusal):
                c.pose(stale, p.key(), np.zeros((1,2,2)), np.zeros((1,2), bool), ('corner','centre'))
        for colour, vector in [('BGR', np.ones(2)), ('RGB', np.zeros(2))]:
            with self.assertRaises(Refusal):
                c.feature(p, p.key(), colour, vector)
        with self.assertRaises(Refusal):
            replace(p, xyxy=(0, 0, 0, 1))

    def test_pose_empty_no_fallback_and_no_covariance_invention(self):
        p = self.parent
        skeleton = ('corner','centre')
        point = np.ones((1,2,2))
        visible = np.ones((1,2), bool)
        for args in [(None,None,point,visible,skeleton),
                     (p,p.key(),point,visible,skeleton,.8),
                     (p,p.key(),point,visible,skeleton[::-1]),
                     (p,p.key(),point,~visible,skeleton)]:
            with self.assertRaises(Refusal):
                c.pose(*args)

    def test_tensor_parity(self):
        c.parity(np.array([1. + 1e-13]), np.array([1.]))
        for x in [np.array([np.nan]), np.array([1. + 1e-10]), np.array([1.],np.float32),
                  np.array([[1.]])]:
            with self.assertRaises(Refusal):
                c.parity(x, np.array([1.]))

    def test_typed_empty_and_no_mutable_alias(self):
        t = c.ComparatorTrace('B042')
        t.reset('motion')
        for x in (self.rows[0].copy(), self.rows[0].view(), self.rows[0][:, :4]):
            with self.assertRaises(Refusal):
                t.update(1, x)
        t.update(1,self.rows[0])
        for x in (None, np.empty((0,)), np.empty((0,4)), self.rows[0]):
            with self.assertRaises(Refusal):
                t.update(2, x)
        t.update(2,self.rows[1])
        self.assertEqual(len(t.frames), 2)

    def test_frame_order_scene_reset_and_aging(self):
        t = c.ComparatorTrace('B042')
        with self.assertRaises(Refusal):
            t.update(1, self.rows[0])
        t.reset('motion')
        t.update(1, self.rows[0])
        for bad in (1, 3, True):
            with self.assertRaises(Refusal):
                t.update(bad, self.rows[1])
        with self.assertRaises(Refusal):
            t.reset('empty')
        with self.assertRaises(Refusal):
            t.close()
        for i in [2,3,4]:
            t.update(i, self.rows[i-1])
        r = t.close()
        self.assertEqual([x['input']['shape'][0] for x in r['trace']], [1,0,0,1])
        with self.assertRaises(Refusal):
            t.reset('motion')
        t.reset('empty')
        self.assertEqual(t.frames, [])

    def test_gmc_and_reid_admission(self):
        with self.assertRaises(Refusal):
            c.ComparatorTrace('B041', reid=True)
        t = c.ComparatorTrace('B041')
        t.reset('motion')
        for gmc in (None, np.zeros((2,3)), np.eye(2)):
            with self.assertRaises(Refusal):
                t.update(1,self.rows[0],gmc)
        t.update(1, self.rows[0], np.eye(2,3))

    def test_inherited_truth_and_duplicate_controls(self):
        with self.assertRaises(Refusal):
            c.stream(b'1,1,1,1,2,2,0.9\n')
        rows = c.public_detections(c.RAW, c.INFO, c.sha(c.RAW))
        rows[3][0]['source_row'] = rows[0][0]['source_row']
        with self.assertRaises(Refusal):
            c.validate_frames(rows, c.INFO, c.ByteTrackConfig())
        with self.assertRaises(Refusal):
            c.mot_result_bytes([[1,1,1,1,2,2,.8,-1,-1,-1]] * 2, c.INFO)


if __name__ == '__main__':
    unittest.main()
