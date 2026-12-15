"""Public controls and dated receipt checks. These tests need no private source."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native_replay as replay
from ocsort_probe import (CONFIG, Refusal, compare_one, raw_bytes, read_frames,
                          scenes, sha, snapshot, validate)


def fixture(name="occlusion"):
    count, rows = scenes()[name]
    raw = raw_bytes(rows)
    return read_frames(raw, sha(raw), count)


class MutatingDouble:
    """Input-ownership test only. No tracking inference."""
    def __init__(self, **options):
        self.frame_count = 0
        self.trackers = []

    def update(self, boxes, image, resized):
        self.frame_count += 1
        boxes[:, :4] /= 2.
        return np.empty((0, 5))


class ComparatorTests(unittest.TestCase):
    def test_parser_rescales_and_preserves_every_opportunity(self):
        data = fixture()
        self.assertEqual(len(data), 6)
        np.testing.assert_array_equal(data[0][1], [[8., 8., 24., 24., .875]])
        self.assertEqual([x.shape for _, x in data[2:4]], [(0, 5), (0, 5)])
        for _, x in data:
            validate(x)

    def test_typed_empty_only(self):
        for bad in (None, [], np.empty((5, 0)), np.empty(0), np.empty((0, 4)),
                    np.empty((0, 6)), np.empty((0, 5), dtype=np.float32)):
            if isinstance(bad, np.ndarray):
                bad.setflags(write=False)
            with self.assertRaises(Refusal):
                validate(bad)

    def test_extension_cannot_mutate_original_rows(self):
        stream = fixture()
        expected = [arr.tobytes() for _, arr in stream]
        result = compare_one(MutatingDouble, stream, 6)
        self.assertEqual([arr.tobytes() for _, arr in stream], expected)
        self.assertEqual([step["frame"] for step in result], list(range(1, 7)))

    def test_mutable_and_shared_inputs_refuse(self):
        arr = fixture()[0][1]
        for x in (arr.copy(), arr.view()):
            with self.assertRaises(Refusal):
                validate(x)

    def test_score_coordinate_and_size_limits(self):
        for col, value in ((0, -1), (2, 8), (2, 193), (3, 129), (4, 1.01),
                           (4, float("nan")), (4, -1), (0, float("inf"))):
            arr = fixture()[0][1].copy()
            arr[0, col] = value
            arr.setflags(write=False)
            with self.assertRaises(Refusal):
                validate(arr)
        arr = np.repeat(fixture()[0][1], 17, axis=0)
        arr.setflags(write=False)
        with self.assertRaises(Refusal):
            validate(arr)

    def test_missing_reordered_or_repeated_frame_refuses_before_factory(self):
        data = fixture()
        factory = lambda **_: self.fail("worker started before complete validation")
        for broken in (data[:-1], data[::-1], data[:2] * 3, ((True, data[0][1]),) + data[1:]):
            with self.assertRaises(Refusal):
                compare_one(factory, broken, 6)

    def test_lost_clock_tick(self):
        class LostTick(MutatingDouble):
            def update(self, boxes, image, resized):
                return np.empty((0, 5))

        with self.assertRaisesRegex(Refusal, "clock"):
            compare_one(LostTick, fixture("empty"), 4)

    def test_cross_scene_state_refuses(self):
        stale = MutatingDouble()
        stale.frame_count = 1
        with self.assertRaisesRegex(Refusal, "stale"):
            compare_one(lambda **_: stale, fixture(), 6)

    def test_wrong_role_or_changed_detection_hash(self):
        for raw, pin in [(b"", "f" * 64), (b"1,5,1,1,3,3,1,1,1\n", None)]:
            with self.assertRaises(Refusal):
                read_frames(raw, pin or sha(raw), 4)

    def test_malformed_native_output(self):
        track = np.array([[1., 1., 4., 4., 2.]])
        for bad in (np.repeat(track, 2, axis=0), track * .25, track * 0,
                    np.full((1, 5), np.inf), np.empty((0, 4))):
            with self.assertRaises(Refusal):
                snapshot(MutatingDouble(), bad)

    def test_archive_byte_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/replay.TE).write_bytes(bytes(replay.PINS["archives"][replay.TE]["zip_bytes"]))
            with self.assertRaisesRegex(Refusal, "changed source"):
                replay.archive(folder, replay.TE)

    def test_receipt_identity_and_source_bindings(self):
        raw = (HERE / "native_observations.json").read_bytes()
        self.assertEqual(sha(raw), "5fd5b5b23d4fc16fcf7dd0c6caccc246bd3cd54c67bf59086ee94734b501aa5c")
        d = json.loads(raw)
        for key in ("release_authorized", "native_portfolio_qualified", "scientific_acceptance",
                    "posterior_authority", "independent_acceptance"):
            self.assertIs(d[key], False)
        for rel, expected in d["source"].items():
            self.assertEqual(sha((HERE.parents[2] / rel).read_bytes()), expected, rel)
        self.assertIs(d["direct_wrapped_equal"], True)
        self.assertEqual(d["ocsort_config"], CONFIG)
        self.assertEqual(d["component_functions_only"], replay.FUNCTIONS)
        self.assertEqual(d["trackeval"]["native_archive_sha256"], json.loads(replay.LOCK.read_bytes())["archive_sha256"])
        self.assertEqual(set(d["cases"]), set(scenes()))
        for name, (count, rows) in scenes().items():
            case = d["cases"][name]
            self.assertEqual(case["frames"], count)
            self.assertEqual(case["detections_sha256"], sha(raw_bytes(rows)))
            self.assertEqual(case["tracks_per_frame"], list(map(len, replay.EXPECTED[name])))

    def test_recovered_census_and_older_locks(self):
        pins = replay.PINS["archives"]
        self.assertEqual(len(pins), 12)
        self.assertEqual(sum(pin["files"] for pin in pins.values()), 9610)

        def release(name):
            return json.loads((replay.LOCK.parent / name).read_bytes())

        existing = release("U08_NATIVE_SOURCE_LOCKS.json")
        for entry in existing.values():
            self.assertEqual(pins[entry["archive_name"]]["zip_sha256"], entry["archive_sha256"])
        self.assertEqual(pins["pytorch_geometric-master.zip"]["zip_sha256"],
                         release("U08B_NATIVE_GRAPH_LOCK.json")["pyg_archive_sha256"])
        self.assertEqual(pins["ByteTrack-main.zip"]["zip_sha256"],
                         release("U08C_BYTETRACK_NATIVE_LOCK.json")["bytetrack_archive"]["sha256"])
        self.assertNotEqual(pins["rf-detr-develop.zip"]["reported_commit"],
                            release("R02_DETECTOR_LOCK.json")["vendor_commit"])


if __name__ == "__main__":
    unittest.main()
