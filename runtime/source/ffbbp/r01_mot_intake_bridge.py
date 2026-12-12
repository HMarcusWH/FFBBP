"""Join the preserved U08-A public-input validator to the selected U08-C tracker.

This is an explicitly local comparator route. The parser's zero-based half-open
worker view is NOT passed to BYTETracker: its existing source-MOT LTWH convention
is retained exactly. Both views derive from one observation, not two likelihoods.
No image detector, calibrated clock, physical identity, or posterior admission is
established by this module.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib

from ffbbp.common import Refusal, digest
from ffbbp.u08_mot_data import Sequence, parse_table, require_sha
from ffbbp.u08_mot_native import SequenceInfo, public_detections
from ffbbp.u08c_bytetrack import ByteTrackConfig, run_bytetrack, validate_frames

SCHEMA = "FFBBP_R01_ROLE_TYPED_MOT_TO_NATIVE_BYTETRACK_V1"


@dataclass(frozen=True)
class PublicSource:
    """Raw immutable input plus caller-supplied integrity pins, not a rights grant."""

    sequence_name: str
    metadata_bytes: bytes
    detection_bytes: bytes
    metadata_sha256: str
    detection_sha256: str
    role: str = "PUBLIC_DETECTIONS"


def prepare_source(source: PublicSource, config: ByteTrackConfig) -> dict:
    """Revalidate raw inputs and derive two named, non-interchangeable views.

    Limits are the intersection of the existing intake and native contracts.
    Scores outside the native [0, 1] input interval refuse; they are never clipped,
    normalized, or interpreted as calibrated detection probabilities.
    """
    if type(source) is not PublicSource or type(config) is not ByteTrackConfig:
        raise Refusal("R01_TYPED_SOURCE_AND_CONFIGURATION_REQUIRED")
    if source.role != "PUBLIC_DETECTIONS":
        raise Refusal("R01_EVALUATOR_OR_REFERENCE_INPUT_REFUSED")
    if type(source.metadata_bytes) is not bytes or type(source.detection_bytes) is not bytes:
        raise Refusal("R01_IMMUTABLE_RAW_BYTES_REQUIRED")
    expected_metadata = require_sha(source.metadata_sha256)
    expected_detections = require_sha(source.detection_sha256)
    if hashlib.sha256(source.metadata_bytes).hexdigest() != expected_metadata:
        raise Refusal("R01_METADATA_IDENTITY_MISMATCH")
    sequence = Sequence.from_ini(source.metadata_bytes, source.sequence_name)
    table = parse_table(
        source.detection_bytes, sequence, "PUBLIC_DETECTIONS",
        expected_sha256=expected_detections, max_bytes=64_000_000, max_rows=200_000,
    )
    info = SequenceInfo.parse(source.metadata_bytes)
    if (info.name, info.frames, info.width, info.height, info.fps) != (
        sequence.name, sequence.frames, sequence.width, sequence.height, sequence.nominal_fps
    ):
        raise Refusal("R01_SEQUENCE_PARSERS_DISAGREE")
    worker = table.worker_view()
    native = public_detections(source.detection_bytes, info, expected_detections)
    observation_digest = validate_frames(native, info, config)
    # Assert correspondence, but do NOT obtain native boxes by a floating-point
    # round trip through XYXY. Reuse the original raw-MOT parser for native input.
    for i, (public_frame, native_frame) in enumerate(zip(worker["frames"], native), 1):
        if public_frame["frame"] != i or len(public_frame["detections"]) != len(native_frame):
            raise Refusal("R01_FRAME_VIEW_MISMATCH")
        for public, record in zip(public_frame["detections"], native_frame):
            x, y, width, height = record["tlwh"]
            if (public["xyxy"] != [x - 1, y - 1, x - 1 + width, y - 1 + height]
                    or public["detector_score"] != record["score"]):
                raise Refusal("R01_COORDINATE_OR_SCORE_VIEW_MISMATCH")
    receipt = {
        "schema": SCHEMA,
        "sequence": asdict(sequence),
        "physical_sequence": sequence.physical_sequence,
        "input_role": source.role,
        "metadata_sha256": expected_metadata,
        "detection_sha256": expected_detections,
        "public_worker_view_digest": worker["content_digest"],
        "native_observation_digest": observation_digest,
        "configuration_digest": digest(asdict(config)),
        "row_count": len(table.rows),
        "frame_count": sequence.frames,
        "empty_frames": sum(not frame for frame in native),
        "worker_coordinates": "ZERO_BASED_HALF_OPEN_PIXEL_XYXY",
        "native_coordinates": "SOURCE_MOT_LTWH_UNCHANGED",
        "same_raw_observation_two_derived_views": True,
        "scope": {
            "raw_images_executed": False,
            "trained_checkpoint_executed": False,
            "score_calibrated_as_probability": False,
            "physical_clock_calibrated": False,
            "global_person_identity": False,
            "bayesian_likelihood_added": False,
            "posterior_authority": False,
            "os_enforced_truth_isolation": False,
            "production_authorized": False,
        },
    }
    receipt["content_digest"] = digest(receipt)
    return {"receipt": receipt, "public_worker_view": worker,
            "native_info": info, "native_frames": native}


def track_source(source: PublicSource, config: ByteTrackConfig,
                 *, allow_native_research: bool = False) -> dict:
    """Execute the original selected native path after current raw revalidation.

    Caller-supplied prepared arrays or receipts are deliberately not accepted.
    Every invocation reparses the bound raw bytes. No cached digest authorizes
    modified observations.
    """
    prepared = prepare_source(source, config)
    result = run_bytetrack(
        prepared["native_frames"], prepared["native_info"], config,
        allow_native_research=allow_native_research,
    )
    if result["observation_digest"] != prepared["receipt"]["native_observation_digest"]:
        raise Refusal("R01_NATIVE_OBSERVATION_BINDING_CHANGED")
    result["intake_receipt"] = prepared["receipt"]
    result["integration_schema"] = SCHEMA
    return result
