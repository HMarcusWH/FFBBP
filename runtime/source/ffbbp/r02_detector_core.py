"""R02: pinned RF-DETR Small *core* inference for bounded development images.

This module does not import the upstream public package initializer or Supervision
facade. It executes the unchanged config, builder, forward, image-preparation and
postprocessing modules from a pinned upstream wheel. This narrower entrypoint is
explicit: it is not full RFDETR.predict qualification or Bayesian evidence.
"""
from __future__ import annotations

import hashlib
import importlib.machinery
import importlib.metadata
import io
import json
import math
import re
import sys
import types
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PROFILE = "R02_RFDETR_SMALL_CPU_CORE_V1"
SCHEMA = "FFBBP_R02_CANDIDATES_V1"
_POLICY = {
    "full_facade_qualified": False,
    "real_source_admission": False,
    "benchmark_qualified": False,
    "posterior_authority": False,
}
_HEX = re.compile(r"^[0-9a-f]{64}$")


class Refusal(ValueError):
    """Unsupported, substituted or malformed development input."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise Refusal("DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def strict_json(data: str | bytes) -> Any:
    def bad(_: str) -> None:
        raise Refusal("NONFINITE_JSON")
    try:
        return json.loads(data, object_pairs_hook=_pairs, parse_constant=bad)
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise Refusal("MALFORMED_JSON") from exc


def load_lock(path: str | Path | None = None) -> dict[str, Any]:
    path = Path(path) if path is not None else Path(__file__).resolve().parents[1] / "release/R02_DETECTOR_LOCK.json"
    lock = strict_json(path.read_bytes())
    if (lock.get("schema") != "FFBBP_R02_DETECTOR_LOCK_V1" or lock.get("profile") != PROFILE
        or any(lock.get(k) is not v for k, v in _POLICY.items())
        or lock.get("state_entries") != 488 or lock.get("resolution") != [512, 512]
        or lock.get("num_select") != 300 or lock.get("logit_slots") != 91
        or lock.get("unsafe_globals_allowlist") != ["types.SimpleNamespace"]
        or lock.get("antialias") is not False):
        raise Refusal("UNSUPPORTED_LOCK_PROFILE_OR_AUTHORITY")
    return lock


def _regular_file(path: Path, maximum: int) -> bytes:
    # This is validation within a trusted local worker, not an OS sandbox or a
    # proof against arbitrary concurrent filesystem replacement by an attacker.
    if path.is_symlink() or not path.is_file():
        raise Refusal("REGULAR_FILE_REQUIRED")
    if path.stat().st_size > maximum:
        raise Refusal("BYTE_BUDGET")
    data = path.read_bytes()
    if len(data) > maximum:
        raise Refusal("BYTE_BUDGET")
    return data


def validate_runtime(root: str | Path, lock: dict[str, Any]) -> dict[str, Any]:
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise Refusal("RUNTIME_ROOT")
    observed: dict[str, str] = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise Refusal("RUNTIME_SYMLINK")
        if path.is_file():
            # Python caches are not executable source identities; the worker
            # itself runs with PYTHONDONTWRITEBYTECODE=1.
            if "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            observed[path.relative_to(root).as_posix()] = sha256(path.read_bytes())
    if observed != lock["runtime_members"]:
        raise Refusal("RUNTIME_MEMBERSHIP_OR_BYTES")
    versions = {name: importlib.metadata.version(name) for name in lock["host_versions"]}
    if versions != lock["host_versions"]:
        raise Refusal("UNQUALIFIED_HOST_VERSION")
    return {"members": len(observed), "host_versions": versions,
            "runtime_map_sha256": sha256(canonical(observed))}


def validate_checkpoint(path: str | Path, lock: dict[str, Any]) -> str:
    data = _regular_file(Path(path), lock["checkpoint_bytes"])
    if len(data) != lock["checkpoint_bytes"] or sha256(data) != lock["checkpoint_sha256"]:
        raise Refusal("CHECKPOINT_IDENTITY")
    return lock["checkpoint_sha256"]


@dataclass(frozen=True)
class ImageRequest:
    source_id: str
    sha256: str
    width: int
    height: int
    role: str = "DEVELOPMENT_IMAGE"
    threshold: float = 0.5
    profile: str = PROFILE

    @classmethod
    def from_mapping(cls, value: dict[str, Any]) -> "ImageRequest":
        allowed = {"source_id", "sha256", "width", "height", "role", "threshold", "profile"}
        if not isinstance(value, dict) or set(value) - allowed:
            raise Refusal("UNKNOWN_REQUEST_FIELDS")
        try:
            request = cls(**value)
        except TypeError as exc:
            raise Refusal("MISSING_REQUEST_FIELDS") from exc
        request.validate()
        return request

    def validate(self) -> None:
        if self.profile != PROFILE or self.role != "DEVELOPMENT_IMAGE":
            raise Refusal("PROFILE_OR_DATA_ROLE")
        if not isinstance(self.source_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", self.source_id):
            raise Refusal("SOURCE_ID")
        if not isinstance(self.sha256, str) or not _HEX.fullmatch(self.sha256):
            raise Refusal("SOURCE_DIGEST")
        if any(type(v) is not int or v <= 0 for v in (self.width, self.height)):
            raise Refusal("IMAGE_DIMENSIONS")
        if type(self.threshold) not in (int, float) or not math.isfinite(self.threshold) or not 0 <= self.threshold <= 1:
            raise Refusal("THRESHOLD")


def decode_image(path: str | Path, request: ImageRequest, lock: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    from PIL import Image, UnidentifiedImageError
    request.validate()
    if request.width * request.height > lock["max_pixels"]:
        raise Refusal("PIXEL_BUDGET")
    data = _regular_file(Path(path), lock["max_image_bytes"])
    if sha256(data) != request.sha256:
        raise Refusal("IMAGE_IDENTITY")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as image:
                if image.format not in ("PNG", "JPEG"):
                    raise Refusal("ENCODING_NOT_ADMITTED")
                if image.size != (request.width, request.height):
                    raise Refusal("DECLARED_IMAGE_SHAPE")
                if getattr(image, "n_frames", 1) != 1:
                    raise Refusal("ANIMATED_IMAGE_NOT_ADMITTED")
                if image.mode not in ("RGB", "L"):
                    raise Refusal("IMAGE_MODE_NOT_ADMITTED")
                if image.getexif().get(274, 1) != 1:
                    raise Refusal("EXIF_ORIENTATION_NOT_ADMITTED")
                mode = image.mode
                image.load()
                rgb = image.convert("RGB").copy()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise Refusal("IMAGE_DECODE") from exc
    return rgb, {"source_id": request.source_id, "encoded_sha256": request.sha256,
                 "rgb_sha256": sha256(rgb.tobytes()), "width": rgb.width, "height": rgb.height,
                 "encoded_mode": mode, "decoded_mode": "RGB", "role": request.role}


def _bootstrap_core(root: Path) -> None:
    """Expose only the original lower-level package modules; no algorithm stub.

    The root convenience __init__.py is deliberately not executed. This scoped
    loader must never be represented as successful `from rfdetr import RFDETR`.
    """
    origin = str((root / "rfdetr").resolve())
    loaded = sys.modules.get("rfdetr")
    if loaded is not None:
        if getattr(loaded, "_ffbbp_r02_core_path", None) != origin:
            raise Refusal("FOREIGN_OR_FULL_FACADE_ALREADY_IMPORTED")
        return
    if any(name.startswith("rfdetr.") for name in sys.modules):
        raise Refusal("PRELOADED_NATIVE_CHILD_MODULE")
    package = types.ModuleType("rfdetr")
    package.__path__ = [origin]
    package.__package__ = "rfdetr"
    package.__spec__ = importlib.machinery.ModuleSpec("rfdetr", loader=None, is_package=True)
    package.__spec__.submodule_search_locations = [origin]
    package._ffbbp_r02_core_path = origin
    sys.modules["rfdetr"] = package


def validate_outputs(output: dict[str, Any], width: int, height: int, threshold: float) -> list[dict[str, Any]]:
    import numpy as np
    boxes = np.asarray(output["boxes"])
    scores = np.asarray(output["scores"])
    labels = np.asarray(output["labels"])
    n = len(scores)
    if n > 300 or boxes.shape != (n, 4) or scores.shape != (n,) or labels.shape != (n,):
        raise Refusal("OUTPUT_SHAPE")
    if labels.dtype.kind not in "iu" or not np.isfinite(boxes).all() or not np.isfinite(scores).all():
        raise Refusal("OUTPUT_TYPE_OR_FINITE")
    if ((scores <= np.float32(threshold)).any() or (scores > 1).any()
        or (labels < 0).any() or (labels >= 91).any()
        or (boxes < 0).any() or (boxes[:, [0, 2]] > width).any()
        or (boxes[:, [1, 3]] > height).any()
        or (boxes[:, 0] > boxes[:, 2]).any() or (boxes[:, 1] > boxes[:, 3]).any()
        or (np.diff(scores) > 0).any()):
        raise Refusal("OUTPUT_DOMAIN")
    return [{"logit_slot": int(labels[i]), "score": float(scores[i]),
             "xyxy": [float(v) for v in boxes[i]]} for i in range(n)]


class DetectorCore:
    """One trusted, sequential, CPU-only native model in a dedicated process."""

    def __init__(self, runtime: str | Path, checkpoint: str | Path, lock: dict[str, Any] | None = None):
        import torch
        self.lock = load_lock() if lock is None else lock
        self.runtime = Path(runtime)
        self.checkpoint = Path(checkpoint)
        self.runtime_receipt = validate_runtime(self.runtime, self.lock)
        validate_checkpoint(self.checkpoint, self.lock)
        if "deprecate" in sys.modules or "supervision" in sys.modules:
            # These are not required by the admitted core. Their absence is a
            # recorded component boundary, not a substitute implementation.
            raise Refusal("UNDECLARED_FACADE_CONTEXT")
        _bootstrap_core(self.runtime)
        from rfdetr.config import RFDETRSmallConfig
        from rfdetr.models import build_model_from_config
        from rfdetr.models.postprocess import PostProcess
        from rfdetr._prediction.core import PredictionContext, _prepare_batch
        torch.set_num_threads(1)
        if torch.get_default_dtype() != torch.float32:
            raise Refusal("DEFAULT_DTYPE")
        unsafe = torch.serialization.get_unsafe_globals_in_checkpoint(self.checkpoint)
        if sorted(unsafe) != self.lock["unsafe_globals_allowlist"]:
            raise Refusal("CHECKPOINT_PICKLE_GLOBALS")
        with torch.serialization.safe_globals([types.SimpleNamespace]):
            loaded = torch.load(self.checkpoint, weights_only=True, map_location="cpu")
        state = loaded.get("model")
        if not isinstance(state, dict) or len(state) != self.lock["state_entries"]:
            raise Refusal("CHECKPOINT_STATE")
        if any(not isinstance(v, torch.Tensor) or not torch.isfinite(v).all() for v in state.values()):
            raise Refusal("CHECKPOINT_TENSORS")
        self.config = RFDETRSmallConfig(device="cpu", pretrain_weights=str(self.checkpoint),
                                       compile=False, amp=False, gradient_checkpointing=False)
        rng = torch.random.get_rng_state()
        try:
            self.model = build_model_from_config(self.config)
        finally:
            torch.random.set_rng_state(rng)
        self.model.load_state_dict(state, strict=True)
        if any(not torch.equal(self.model.state_dict()[k], v) for k, v in state.items()):
            raise Refusal("CHECKPOINT_ASSIGNMENT")
        self.model.eval()
        self._state_identity = self.state_identity()
        self.postprocess = PostProcess(num_select=300)
        self.context = PredictionContext(self.config, torch.device("cpu"), (512, 512),
            self.lock["means"], self.lock["stds"], [], {}, 90, [], self.postprocess, self.model, {}, antialias=False)
        self.prepare = _prepare_batch
        self.load_receipt = {"state_entries": len(state), "strict_keys": True, "all_loaded_tensors_equal": True,
            "checkpoint_class_names": "GENERIC_CI_METADATA_NOT_USED_AS_TAXONOMY",
            "public_package_initializer_executed": False, "supervision_facade_executed": False}

    def state_identity(self) -> str:
        digest = hashlib.sha256()
        for key, value in sorted(self.model.state_dict().items()):
            digest.update(canonical([key, str(value.dtype), list(value.shape)]))
            digest.update(value.detach().cpu().contiguous().numpy().tobytes())
        return digest.hexdigest()

    def predict(self, image_path: str | Path, request: ImageRequest, *, tensors: bool = False) -> Any:
        import numpy as np
        import torch
        # Revalidate provenance before every image. We do not accept externally
        # prepared pixel arrays, model tensors or posterior-shaped results.
        validate_runtime(self.runtime, self.lock)
        validate_checkpoint(self.checkpoint, self.lock)
        if self.state_identity() != self._state_identity:
            raise Refusal("MODEL_STATE_CHANGED")
        rgb, source = decode_image(image_path, request, self.lock)
        before = source["rgb_sha256"]
        with torch.inference_mode():
            prepared = self.prepare(lambda: self.context, rgb, float(request.threshold),
                                    None, None, False, False)
            raw = self.model(prepared.batch_tensor)
            if raw["pred_logits"].shape != (1, 300, 91) or raw["pred_boxes"].shape != (1, 300, 4):
                raise Refusal("RAW_MODEL_SHAPE")
            if not torch.isfinite(raw["pred_logits"]).all() or not torch.isfinite(raw["pred_boxes"]).all():
                raise Refusal("RAW_MODEL_NONFINITE")
            decoded = self.postprocess(raw, prepared.target_sizes, score_threshold=float(request.threshold))[0]
        if self.state_identity() != self._state_identity:
            raise Refusal("MODEL_STATE_CHANGED")
        if sha256(rgb.tobytes()) != before:
            raise Refusal("IMAGE_MUTATED")
        arrays = {k: v.detach().cpu().numpy() for k, v in decoded.items()}
        result = {"schema": SCHEMA, "profile": PROFILE, "source": source,
            "vendor_commit": self.lock["vendor_commit"], "checkpoint_sha256": self.lock["checkpoint_sha256"],
            "runtime_map_sha256": self.runtime_receipt["runtime_map_sha256"], "loaded_state_sha256": self._state_identity,
            "threshold": float(request.threshold), "resolution": [512, 512],
            "coordinate_convention": "NATIVE_ZERO_BASED_XYXY_CLAMPED_TO_IMAGE; NO_ADAPTER_RECLIP",
            "score_semantics": "UNCALIBRATED_NATIVE_CLASSIFICATION_SCORE_NOT_BAYESIAN_EVIDENCE",
            "category_semantics": "RAW_91_SLOT_INDICES; NO_PERSON_IDENTITY; GENERIC_CI_NAMES_NOT_USED",
            "claims": dict(_POLICY), "load": self.load_receipt,
            "detections": validate_outputs(arrays, rgb.width, rgb.height, float(request.threshold)),
            "preprocessed_sha256": sha256(prepared.batch_tensor.cpu().numpy().tobytes()),
            "raw_logits_sha256": sha256(raw["pred_logits"].cpu().numpy().tobytes()),
            "raw_boxes_sha256": sha256(raw["pred_boxes"].cpu().numpy().tobytes())}
        canonical(result)
        if tensors:
            return result, {"preprocessed": prepared.batch_tensor.cpu().numpy().copy(),
                "pred_logits": raw["pred_logits"].cpu().numpy().copy(),
                "pred_boxes": raw["pred_boxes"].cpu().numpy().copy()}
        return result
