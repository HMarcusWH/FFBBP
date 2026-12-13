"""R03 controlled repeated-still images -> genuine pretrained detector -> ByteTrack.

This narrow development bridge retains per-frame source and category provenance,
never treats scores as calibrated likelihoods or sequence-local IDs as identity.
It does not execute MOT17 image frames, fuse a posterior, or qualify real motion.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
import math
import re

from .r02_detector_core import DetectorCore, ImageRequest, Refusal as DetectorRefusal, sha256, canonical
from .u08_mot_native import SequenceInfo, mot_result_bytes
from .u08c_bytetrack import ByteTrackConfig, run_bytetrack

SCHEMA = "FFBBP_R03_CONTROLLED_IMAGE_TO_TRACK_V1"
ROLE = "CONTROLLED_REPEATED_STILL_DEVELOPMENT"
MAX_SEQUENCES = 2
MAX_TOTAL_FRAMES = 8
MAX_ROWS_PER_FRAME = 128
_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
_HEX = re.compile(r"^[0-9a-f]{64}$")

class Refusal(ValueError):
    """Fail-closed profile, source, score or coordinate refusal."""

@dataclass(frozen=True)
class Frame:
    frame: int
    filename: str
    source_sha256: str
    width: int
    height: int

    @classmethod
    def parse(cls, obj: Any) -> "Frame":
        if not isinstance(obj, dict) or set(obj) != {"frame", "filename", "source_sha256", "width", "height"}:
            raise Refusal("FRAME_FIELDS")
        try:
            frame = cls(**obj)
        except TypeError as exc:
            raise Refusal("FRAME_SCHEMA") from exc
        frame.validate()
        return frame

    def validate(self) -> None:
        if type(self.frame) is not int or self.frame <= 0 or self.frame > MAX_TOTAL_FRAMES:
            raise Refusal("FRAME_NUMBER")
        if (type(self.filename) is not str or not _ID.fullmatch(Path(self.filename).stem)
            or self.filename not in {"chelsea.png", "coffee.png", "astronaut.png", "camera.png"}
            or Path(self.filename).name != self.filename):
            raise Refusal("FRAME_FILENAME")
        if type(self.source_sha256) is not str or not _HEX.fullmatch(self.source_sha256):
            raise Refusal("FRAME_DIGEST")
        if any(type(v) is not int or v < 1 or v > 4096 for v in (self.width, self.height)):
            raise Refusal("FRAME_DIMENSIONS")
        if self.width * self.height > 4_194_304:
            raise Refusal("FRAME_PIXELS")

@dataclass(frozen=True)
class Scene:
    name: str
    fps: float
    role: str
    frames: tuple[Frame, ...]

    @classmethod
    def parse(cls, obj: Any) -> "Scene":
        if not isinstance(obj, dict) or set(obj) != {"name", "fps", "role", "frames"}:
            raise Refusal("SCENE_FIELDS")
        if not isinstance(obj["frames"], list):
            raise Refusal("SCENE_FRAME_ARRAY")
        try:
            value = cls(name=obj["name"], fps=obj["fps"], role=obj["role"],
                        frames=tuple(Frame.parse(f) for f in obj["frames"]))
        except (KeyError, TypeError) as exc:
            raise Refusal("SCENE_SCHEMA") from exc
        value.validate()
        return value

    def validate(self) -> None:
        if type(self.name) is not str or not _ID.fullmatch(self.name):
            raise Refusal("SCENE_NAME")
        if self.role != ROLE:
            raise Refusal("SCENE_DATA_ROLE")
        if type(self.fps) not in (float, int) or not math.isfinite(self.fps) or not 0 < self.fps <= 60:
            raise Refusal("SCENE_NOMINAL_FPS")
        if type(self.frames) is not tuple or not 1 <= len(self.frames) <= 4:
            raise Refusal("SCENE_FRAME_BUDGET")
        for i, f in enumerate(self.frames, 1):
            if type(f) is not Frame:
                raise Refusal("SCENE_FRAME_TYPE")
            f.validate()
            if f.frame != i:
                raise Refusal("SCENE_NONCONTIGUOUS_FRAMES")
            if (f.width, f.height) != (self.frames[0].width, self.frames[0].height):
                raise Refusal("SCENE_MISMATCHED_DIMENSIONS")
        if any((f.filename, f.source_sha256) != (self.frames[0].filename, self.frames[0].source_sha256)
               for f in self.frames):
            # R03 specifically tests a repeated-still sequence; no video assertion.
            raise Refusal("SCENE_NOT_REPEATED_STILL")


def parse_protocol(value: Any) -> tuple[Scene, ...]:
    if not isinstance(value, dict) or set(value) != {"schema", "role", "scenes", "detector_threshold", "posterior_authority", "real_motion_qualified"}:
        raise Refusal("PROTOCOL_FIELDS")
    if value["schema"] != SCHEMA or value["role"] != ROLE or value["posterior_authority"] is not False or value["real_motion_qualified"] is not False:
        raise Refusal("PROTOCOL_AUTHORITY")
    t = value["detector_threshold"]
    if type(t) not in (int,float) or not math.isfinite(t) or t != .5:
        raise Refusal("PROTOCOL_FROZEN_THRESHOLD")
    if not isinstance(value["scenes"], list) or not 1 <= len(value["scenes"]) <= MAX_SEQUENCES:
        raise Refusal("PROTOCOL_SEQUENCE_BUDGET")
    scenes = tuple(Scene.parse(v) for v in value["scenes"])
    if len(set(s.name for s in scenes)) != len(scenes) or sum(len(s.frames) for s in scenes) > MAX_TOTAL_FRAMES:
        raise Refusal("PROTOCOL_DUPLICATE_OR_BUDGET")
    return scenes


def boxes_to_native(detections: Any, width: int, height: int, start_row: int, threshold: float=.5) -> list[dict]:
    """Use already validated native detector coordinates, without reclipping.

    Each output is an uncalibrated candidate, never an observation likelihood.
    """
    if any(type(v) is not int or v <= 0 for v in (width, height, start_row)):
        raise Refusal("NATIVE_COORDINATE_DOMAIN")
    if type(threshold) not in (float,int) or not math.isfinite(threshold) or threshold != .5:
        raise Refusal("NATIVE_THRESHOLD")
    if type(detections) is not list or len(detections) > MAX_ROWS_PER_FRAME:
        raise Refusal("NATIVE_ROW_BUDGET")
    result = []
    for i, r in enumerate(detections):
        if type(r) is not dict or set(r) != {"logit_slot", "score", "xyxy"}:
            raise Refusal("NATIVE_DETECTION_FIELDS")
        box, score, category = r["xyxy"], r["score"], r["logit_slot"]
        if type(category) is not int or not 0 <= category < 91 or type(box) not in (list,tuple) or len(box) != 4:
            raise Refusal("NATIVE_CATEGORY_OR_BOX")
        if (type(score) not in (float,int) or not math.isfinite(score) or not threshold < score <= 1
            or any(type(v) not in (float,int) or not math.isfinite(v) for v in box)):
            raise Refusal("NATIVE_SCORE_OR_NONFINITE")
        x1,y1,x2,y2 = box
        if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
            raise Refusal("NATIVE_DEGENERATE_OR_OUTSIDE_BOX")
        result.append({"source_row":start_row+i,"tlwh":[float(x1),float(y1),float(x2-x1),float(y2-y1)],"score":float(score)})
    return result


def scene_detections(scene: Scene, images: Path, detector: DetectorCore, threshold=.5) -> tuple[list[list[dict]],list[dict],list[dict]]:
    scene.validate()
    if type(detector) is not DetectorCore:
        raise Refusal("GENUINE_R02_DETECTOR_REQUIRED")
    frames, ancestry, receipts, source_row = [], [], [], 1
    for f in scene.frames:
        image = images / f.filename
        request = ImageRequest(f"{scene.name}_{f.frame}", f.source_sha256, f.width, f.height, threshold=threshold)
        output = detector.predict(image, request)
        native = boxes_to_native(output["detections"], f.width, f.height, source_row, threshold)
        for j, record in enumerate(native):
            ancestry.append({"source_row":record["source_row"],"scene":scene.name,"frame":f.frame,
                             "image_sha256":f.source_sha256,"category_slot":output["detections"][j]["logit_slot"],
                             "native_detection_score":record["score"],"calibrated":False})
        source_row += len(native)
        frames.append(native)
        receipts.append({"frame":f.frame,"filename":f.filename,"encoded_sha256":f.source_sha256,
                         "rgb_sha256":output["source"]["rgb_sha256"],
                         "loaded_state_sha256":output["loaded_state_sha256"],
                         "preprocessed_sha256":output["preprocessed_sha256"],
                         "raw_logits_sha256":output["raw_logits_sha256"],
                         "raw_boxes_sha256":output["raw_boxes_sha256"],
                         "detections":output["detections"],"detector_schema":output["schema"]})
    return frames, ancestry, receipts


def run_scene(scene: Scene, images: Path, detector: DetectorCore, config: ByteTrackConfig) -> dict:
    if type(config) is not ByteTrackConfig or config.track_thresh != .5:
        raise Refusal("R03_TRACKER_FROZEN_CONFIG")
    frames, ancestry, receipts = scene_detections(scene, images, detector)
    info = SequenceInfo(scene.name, len(frames), scene.frames[0].width, scene.frames[0].height, scene.fps)
    comparison = run_bytetrack(frames, info, config, allow_native_research=True)
    rows = comparison.pop("output_rows")
    data = mot_result_bytes(rows, info)
    return {"schema":SCHEMA,"scene":asdict(scene),"input_receipts":receipts,
            "native_detections":frames,"detection_ancestry":ancestry,"tracking_rows":rows,
            "tracking_output_sha256":sha256(data),"tracker_trace":comparison["frame_trace"],
            "tracker_runtime":comparison["runtime"],
            "score_semantics":"UNTRAINED_CALIBRATION; DETECTOR_SCORE_NOT_BAYESIAN_EVIDENCE",
            "identity":"SEQUENCE_LOCAL_TRACK_IDS_ONLY","real_motion_qualified":False,
            "posterior_authority":False,"privacy_qualified":False,"production_authorized":False,
            "input_type":"REPEATED_STILL_IMAGE_DEVELOPMENT_NOT_MOT17_VIDEO"}
