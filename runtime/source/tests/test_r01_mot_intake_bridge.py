"""New bridge behavior; all adopted and selected predecessor tests stay unchanged."""
from __future__ import annotations
from dataclasses import replace
import copy
import hashlib
import json
from pathlib import Path

import pytest

from ffbbp.common import Refusal, BudgetExceeded, digest
from ffbbp.r01_mot_intake_bridge import PublicSource, prepare_source, track_source
from ffbbp.u08_mot_data import parse_table, Sequence
from ffbbp.u08_mot_native import public_detections, SequenceInfo, mot_result_bytes
from ffbbp.u08c_bytetrack import ByteTrackConfig, run_bytetrack

HASH = lambda data: hashlib.sha256(data).hexdigest()
NAME = "MOT17-02-FRCNN"


def metadata(name=NAME, frames=4, width=640, height=480, fps=30):
    return (f"[Sequence]\nname={name}\nimDir=img1\nframeRate={fps}\n"
            f"seqLength={frames}\nimWidth={width}\nimHeight={height}\nimExt=.jpg\n").encode()


def source(raw=b"1,-1,1,2,10,20,0.9\n3,-1,-4,3,5,6,0.2\n", **kwargs):
    ini = kwargs.pop("metadata_bytes", metadata())
    return PublicSource(NAME, ini, raw, HASH(ini), HASH(raw), **kwargs)


@pytest.mark.parametrize("role", ["EVALUATOR_TRUTH", "REFERENCE_TRACKS", "unknown", None, 0])
def test_evaluator_roles_refused_before_tracking(role):
    with pytest.raises(Refusal):
        prepare_source(replace(source(), role=role), ByteTrackConfig())


@pytest.mark.parametrize("field", ["metadata_sha256", "detection_sha256"])
@pytest.mark.parametrize("pin", ["0" * 64, "bad", "A" * 64, None])
def test_source_pin_refusal(field, pin):
    with pytest.raises(Refusal):
        prepare_source(replace(source(), **{field: pin}), ByteTrackConfig())


@pytest.mark.parametrize("field", ["metadata_bytes", "detection_bytes"])
def test_mutable_raw_bytearray_refused(field):
    s = source()
    with pytest.raises(Refusal):
        prepare_source(replace(s, **{field: bytearray(getattr(s, field))}), ByteTrackConfig())


def test_native_coordinates_are_not_worker_coordinates():
    s = source()
    p = prepare_source(s, ByteTrackConfig())
    a = p["native_frames"][0][0]
    b = p["public_worker_view"]["frames"][0]["detections"][0]
    assert a["tlwh"] == [1., 2., 10., 20.]
    assert b["xyxy"] == [0., 1., 10., 21.]
    assert p["native_frames"][2][0]["tlwh"] == [-4., 3., 5., 6.]
    assert p["receipt"]["empty_frames"] == 2
    assert all(v is False for v in p["receipt"]["scope"].values())
    assert p["receipt"]["same_raw_observation_two_derived_views"] is True


def test_blank_lines_preserve_original_source_row_identity():
    s = source(b"\n1,-1,1,2,10,20,0.9\n\n3,-1,1,2,10,20,0.2\n")
    p = prepare_source(s, ByteTrackConfig())
    assert p["native_frames"][0][0]["source_row"] == 2
    assert p["native_frames"][2][0]["source_row"] == 4


def test_identity_major_input_keeps_frame_index_and_row_order():
    s = source(b"3,-1,10,2,10,20,0.9\n1,-1,20,2,10,20,0.7\n")
    p = prepare_source(s, ByteTrackConfig())
    assert p["native_frames"][2][0]["source_row"] == 1
    assert p["native_frames"][0][0]["source_row"] == 2


@pytest.mark.parametrize("score", ["-1", "1.001", "nan", "inf"])
def test_no_silent_score_conversion(score):
    with pytest.raises(Refusal):
        prepare_source(source(f"1,-1,1,2,10,20,{score}\n".encode()), ByteTrackConfig())


def test_ten_columns_cannot_smuggle_3d_evidence():
    s = source(b"1,-1,1,2,10,20,0.9,1,2,3\n")
    with pytest.raises(Refusal):
        prepare_source(s, ByteTrackConfig())


def test_legacy_ten_column_public_records_are_retained():
    s = source(b"1,-1,1,2,10,20,0.9,-1,-1,-1\n")
    p = prepare_source(s, ByteTrackConfig())
    assert p["receipt"]["row_count"] == 1


@pytest.mark.parametrize("raw", [b"1,7,1,2,10,20,0.9\n", b"1,7,1,2,10,20,1,1,1\n"])
def test_explicit_ids_and_ground_truth_cannot_enter_public_route(raw):
    with pytest.raises(Refusal):
        prepare_source(source(raw), ByteTrackConfig())


@pytest.mark.parametrize("overrides", [{"fps": 241}, {"width": 10001}, {"height": 10001}])
def test_intersection_of_existing_metadata_limits(overrides):
    s = source(metadata_bytes=metadata(**overrides))
    with pytest.raises(Refusal):
        prepare_source(s, ByteTrackConfig())


def test_sequence_name_binding():
    with pytest.raises(Refusal):
        prepare_source(replace(source(), sequence_name="MOT17-04-FRCNN"), ByteTrackConfig())


def test_empty_file_is_four_empty_opportunities():
    p = prepare_source(source(b""), ByteTrackConfig())
    assert p["native_frames"] == [[], [], [], []]
    assert p["receipt"]["frame_count"] == p["receipt"]["empty_frames"] == 4


def test_original_native_parser_parity_and_input_immutability():
    s = source()
    before = (s.metadata_bytes, s.detection_bytes)
    p = prepare_source(s, ByteTrackConfig())
    assert p["native_frames"] == public_detections(s.detection_bytes, SequenceInfo.parse(s.metadata_bytes), s.detection_sha256)
    assert (s.metadata_bytes, s.detection_bytes) == before
    p["native_frames"][0][0]["tlwh"][0] = 999
    assert prepare_source(s, ByteTrackConfig())["native_frames"][0][0]["tlwh"][0] == 1


def test_bound_configuration_refusal_before_native_call():
    s = source(b"1,-1,1,2,10,20,0.9\n1,-1,40,2,10,20,0.9\n")
    with pytest.raises(BudgetExceeded):
        prepare_source(s, ByteTrackConfig(max_detections_per_frame=1))


def test_bridge_does_not_opt_in_to_native_execution():
    with pytest.raises(Refusal):
        track_source(source(), ByteTrackConfig())


def test_native_unchanged_path_matches_bridge():
    s = source(b"1,-1,10,10,10,20,0.95\n2,-1,10,10,10,20,0.2\n4,-1,10,10,10,20,0.95\n")
    config = ByteTrackConfig()
    p = prepare_source(s, config)
    expected = run_bytetrack(p["native_frames"], p["native_info"], config, allow_native_research=True)
    actual = track_source(s, config, allow_native_research=True)
    assert actual["output_rows"] == expected["output_rows"]
    assert actual["frame_trace"] == expected["frame_trace"]
    assert actual["observation_digest"] == expected["observation_digest"]
    assert actual["runtime"]["original_yolox_initializer_executed"] is True
    assert not actual["posterior_authority"]
    assert actual["intake_receipt"]["empty_frames"] == 1
    assert mot_result_bytes(actual["output_rows"], p["native_info"]) == mot_result_bytes(expected["output_rows"], p["native_info"])


def test_native_empty_sequence_keeps_opportunities():
    result = track_source(source(b""), ByteTrackConfig(), allow_native_research=True)
    assert len(result["frame_trace"]) == 4
    assert result["output_rows"] == []


def test_native_sequence_ids_reset_and_source_revision_is_bound():
    first = source(b"1,-1,10,10,10,20,0.95\n")
    second = source(b"2,-1,10,10,10,20,0.95\n")
    config = ByteTrackConfig()
    a = track_source(first, config, allow_native_research=True)
    b = track_source(first, config, allow_native_research=True)
    c = track_source(second, config, allow_native_research=True)
    assert a["output_rows"] == b["output_rows"]
    assert a["intake_receipt"]["content_digest"] != c["intake_receipt"]["content_digest"]
