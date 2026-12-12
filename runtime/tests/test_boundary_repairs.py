"""Non-native regression controls for the encrypted score and R04 comparison."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ffbbp import privacy as p
from ffbbp import r04_video_pipeline as video
from scripts import r04_campaign as campaign

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / 'source/release/R04_DEVELOPMENT_VIDEO_PROTOCOL.json'


class IntegerDistanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = p.PaillierPrivate.generate()

    def test_endpoints_and_bankers_rounding(self):
        for bound, scale in ((.6, 1), (.5, 1), (1.5, 1), (.25, 2), (.75, 2), (20., 10000)):
            with self.subTest(bound=bound, scale=scale):
                client = p.EncryptedRecallClient(self.key, 2, scale, bound)
                opposite = [-bound, bound]
                q = [bound, -bound]
                server = p.EncryptedRecallServer(self.key.public, [opposite, q], scale, bound)
                output = client.decrypt_scores(server.evaluate(client.query(q)), 2)
                self.assertEqual(output['squared_distances'], [0., 8*round(bound*scale)**2/scale**2])
                self.assertEqual(output['indices'], [1,0] if round(bound*scale) else [0,1])

    def test_invalid_integer_rejected_before_scaling(self):
        c = p.EncryptedRecallClient(self.key, 1, 1, .6)
        server = p.EncryptedRecallServer(self.key.public, [[-.6]], 1, .6)
        response = server.evaluate(c.query([.6]))
        for value in (5, -1):
            with self.assertRaises(p.Refusal):
                c.decrypt_scores({**response, 'scores':[str(self.key.public.encrypt(value))]}, 1)
        self.assertEqual(c.decrypt_scores(response, 1)['squared_distances'], [4.])

    def test_domain_agreement(self):
        for scale, bound in ((0,1.), (1.5,1.), (1,float('nan')), (True,1.), (1,float('inf'))):
            with self.assertRaises(p.Refusal):
                p.EncryptedRecallClient(self.key, 1, scale, bound)
            with self.assertRaises(p.Refusal):
                p.EncryptedRecallServer(self.key.public, [[0]], scale, bound)


class ProtocolIdentityTest(unittest.TestCase):
    def setUp(self):
        self.m = json.loads(PROTOCOL.read_bytes())

    def test_swapped_digests_fail_before_detector(self):
        video.validate_manifest(self.m, Path('.'), verify_bytes=False)
        a,b = self.m['clips'][0]['frames'][:2]
        for k in ('sha256','rgb_sha256'):
            a[k],b[k]=b[k],a[k]
        with tempfile.TemporaryDirectory() as work, patch.object(campaign, 'DetectorCore') as core:
            path = Path(work)/'swapped.json'
            path.write_text(json.dumps(self.m))
            with self.assertRaisesRegex(video.Refusal, 'PROTOCOL_IDENTITY'):
                campaign.run(Path(work),Path(work),Path(work),path,Path(work)/'new')
            core.assert_not_called()
            self.assertFalse((Path(work)/'new').exists())
            with self.assertRaisesRegex(video.Refusal,'PROTOCOL_VALIDATION_REQUIRED'):
                video.execute_video(self.m,Path(work),object(),validate=False)

    def test_complete_ordered_parity(self):
        a,b = dict(detection_calls=60,clips=[]),dict(trained_detector_calls=60,clips=[])
        for clip in self.m['clips']:
            base = dict(name=clip['name'], frames=30, native_detections=[[] for _ in range(30)],
                        tracking_rows=[], tracking_output_sha256='e3b0')
            left,right = [],[]
            for f in clip['frames']:
                result=dict(detections=[],preprocessed_sha256='p',raw_logits_sha256='l',raw_boxes_sha256='b')
                left.append(dict(result,frame=f['source_frame'],ordinal=f['ordinal'],
                                 encoded_sha256=f['sha256'],rgb_sha256=f['rgb_sha256']))
                right.append(dict(result,source_id=f"{clip['name']}_{f['ordinal']}"))
            a['clips'].append(dict(base,input_receipts=left))
            b['clips'].append(dict(base,detector_outputs=right))
        self.assertEqual(len(campaign.compare_clips(a,b,self.m)),2)
        for key in ('detector_outputs','native_detections'):
            changed=copy.deepcopy(b)
            changed['clips'][0][key].pop()
            with self.assertRaises(ValueError):
                campaign.compare_clips(a,changed,self.m)
        with self.assertRaises(ValueError):
            campaign.compare_clips(a,dict(b,clips=b['clips']+[b['clips'][0]]),self.m)
        b['clips'][0]['detector_outputs'].reverse()
        with self.assertRaisesRegex(ValueError,'PARITY_FRAME_IDENTITY'):
            campaign.compare_clips(a,b,self.m)
