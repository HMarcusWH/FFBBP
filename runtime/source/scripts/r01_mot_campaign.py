#!/usr/bin/env python3
"""Exercise reconciled public intake -> unchanged native tracking -> evaluation.

Only public detections and metadata are decoded before prediction freeze. The
same compressed source archive contains truth; this is a coordinator data-flow
boundary, not an OS sandbox against malicious workers. No raw-image detector or
checkpoint is run, and these seven training scenes are development material.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from ffbbp.common import Refusal, write_json
from ffbbp.r01_mot_intake_bridge import PublicSource, prepare_source, track_source
from ffbbp.u08_mot_data import CheckedArchive
from ffbbp.u08_mot_native import SequenceInfo, public_detections, mot_result_bytes, evaluate_trackeval
from ffbbp.u08c_bytetrack import ByteTrackConfig, admit_bytetrack
from ffbbp_research_reference.u08c_native_oracle import direct_tracker_rows

SEQUENCES = tuple(f"MOT17-{n}-FRCNN" for n in ("02", "04", "05", "09", "10", "11", "13"))
SHA = lambda data: hashlib.sha256(data).hexdigest()
STAMP = lambda: datetime.now(timezone.utc).isoformat()


def frozen_input(root: Path, contract: dict, name: str) -> PublicSource:
    if name not in contract["sequences"]:
        raise Refusal("R01_SEQUENCE_NOT_IN_FROZEN_PROTOCOL")
    pins = contract["sequences"][name]
    return PublicSource(name, (root / "observations" / name / "seqinfo.ini").read_bytes(),
                        (root / "observations" / name / "det.txt").read_bytes(),
                        pins["metadata_sha256"], pins["detection_sha256"])


def worker(args):
    root = Path(args.out)
    if SHA(Path(args.config).read_bytes()) != args.config_sha256:
        raise Refusal("R01_PROTOCOL_CHANGED")
    contract = json.loads(Path(args.config).read_text())
    if args.mode == "evaluate":
        freeze = json.loads((root / "PREDICTION_FREEZE.json").read_text())
        for name, pin in freeze["predictions"].items():
            if SHA((root / "predictions" / "bytetrack" / "data" / (name + ".txt")).read_bytes()) != pin:
                raise Refusal("R01_FROZEN_PREDICTIONS_CHANGED")
        for name, pin in json.loads((root / "EVALUATOR_INPUTS.json").read_text())["ground_truth"].items():
            if SHA((root / "evaluator_only" / name / "gt" / "gt.txt").read_bytes()) != pin:
                raise Refusal("R01_EVALUATOR_INPUT_CHANGED")
        infos = [SequenceInfo(**item["native_info"]) for item in contract["sequences"].values()]
        result = evaluate_trackeval(args.trackeval, contract["trackeval_manifest"],
                                    root / "evaluator_only", root / "predictions", infos,
                                    tracker_name="bytetrack")
        write_json(root / "EVALUATION.json", result)
        return
    s = frozen_input(root, contract, args.sequence)
    config = ByteTrackConfig(**contract["configuration"])
    if args.mode == "direct":
        # Deliberately do not call the new bridge for the comparison route.
        if SHA(s.metadata_bytes) != s.metadata_sha256:
            raise Refusal("R01_DIRECT_METADATA_CHANGED")
        info = SequenceInfo.parse(s.metadata_bytes)
        frames = public_detections(s.detection_bytes, info, s.detection_sha256)
        admit_bytetrack(allow_native_research=True)
        rows = direct_tracker_rows(frames, info, config)
        dest = root / "direct_native" / args.sequence
        dest.mkdir(parents=True, exist_ok=False)
        (dest / "predictions.txt").write_bytes(mot_result_bytes(rows, info))
        write_json(dest / "RECEIPT.json", {"same_upstream_algorithm": True,
                   "new_intake_bridge_used": False, "output_rows": len(rows)})
        return
    result = track_source(s, config, allow_native_research=True)
    info = SequenceInfo.parse(s.metadata_bytes)
    rows = result.pop("output_rows")
    data = mot_result_bytes(rows, info)
    dest = root / "predictions" / "bytetrack" / "data"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / (args.sequence + ".txt")).write_bytes(data)
    result.update(output_row_count=len(rows), prediction_sha256=SHA(data))
    write_json(root / "predictions" / (args.sequence + "_receipt.json"), result)


def invoke(source, root, name, command):
    log = root / "logs" / name
    log.mkdir(parents=True, exist_ok=False)
    env = os.environ.copy()
    env.update(PYTHONPATH=str(source), PYTHONDONTWRITEBYTECODE="1", OPENBLAS_NUM_THREADS="1",
               OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1")
    code, timedout = None, False
    start, elapsed = STAMP(), time.monotonic()
    with (log / "stdout.txt").open("wb") as so, (log / "stderr.txt").open("wb") as se:
        try:
            code = subprocess.run(command, cwd=source, env=env, stdout=so, stderr=se, timeout=300).returncode
        except subprocess.TimeoutExpired:
            timedout = True
    write_json(log / "terminal.json", {"argv": command, "exit_code": code, "timeout": timedout,
                "start_utc": start, "end_utc": STAMP(), "elapsed_seconds": time.monotonic() - elapsed})
    if code != 0 or timedout:
        raise RuntimeError("R01 native campaign failed: " + name)


def campaign(args):
    root = Path(args.out)
    if root.exists():
        raise Refusal("R01_NEW_CAMPAIGN_DIRECTORY_REQUIRED")
    archive = CheckedArchive(args.dataset, args.dataset_sha256)
    source = Path(__file__).resolve().parents[1]
    script = Path(__file__).resolve()
    configuration = ByteTrackConfig()
    evaluator_lock = json.loads((source / "release/U08_NATIVE_SOURCE_LOCKS.json").read_text())["trackeval"]
    contract = {"schema": "FFBBP_R01_RECONCILED_MOT_PROTOCOL_V1", "frozen_utc": STAMP(),
                "dataset_sha256": archive.pin, "configuration": asdict(configuration),
                "sequence_ids": list(SEQUENCES), "sequences": {},
                "trackeval_manifest": evaluator_lock["manifest"],
                "split": "TRAIN_DEVELOPMENT_NOT_UNTOUCHED_CONFIRMATION",
                "prediction_comparator": "SAME_UPSTREAM_TRACKER_SEPARATE_PARSER_AND_LOOP",
                "raw_image_execution": False, "trained_checkpoint_execution": False,
                "posterior_admission": False, "production_authorized": False}
    prepared = {}
    for name in SEQUENCES:
        ini = archive.read(f"train/{name}/seqinfo.ini")
        raw = archive.read(f"train/{name}/det/det.txt")
        s = PublicSource(name, ini, raw, SHA(ini), SHA(raw))
        p = prepare_source(s, configuration)
        prepared[name] = s
        contract["sequences"][name] = {"metadata_sha256": s.metadata_sha256,
                "detection_sha256": s.detection_sha256, "native_info": asdict(p["native_info"]),
                "input_rows": p["receipt"]["row_count"], "empty_frames": p["receipt"]["empty_frames"],
                "public_view_digest": p["receipt"]["public_worker_view_digest"]}
    root.mkdir(parents=True, exist_ok=False)
    for name, s in prepared.items():
        dest = root / "observations" / name
        dest.mkdir(parents=True)
        (dest / "seqinfo.ini").write_bytes(s.metadata_bytes)
        (dest / "det.txt").write_bytes(s.detection_bytes)
    protocol_path = root / "FROZEN_PROTOCOL.json"
    write_json(protocol_path, contract)
    protocol_sha = SHA(protocol_path.read_bytes())
    predictions, rows = {}, {}
    for name in SEQUENCES:
        for mode in ("bridge", "direct"):
            command = [sys.executable, "-B", str(script), "--mode", mode, "--out", str(root),
                       "--config", str(protocol_path), "--config-sha256", protocol_sha, "--sequence", name]
            invoke(source, root, mode + "_" + name, command)
        a = (root / "predictions" / "bytetrack" / "data" / (name + ".txt")).read_bytes()
        b = (root / "direct_native" / name / "predictions.txt").read_bytes()
        if a != b:
            raise Refusal("R01_BRIDGE_DIRECT_NATIVE_MISMATCH")
        predictions[name] = SHA(a)
        rows[name] = len(a.splitlines())
        print(json.dumps({"sequence": name, "prediction_parity": True, "rows": rows[name]}), flush=True)
    write_json(root / "PREDICTION_FREEZE.json", {"utc": STAMP(), "protocol_sha256": protocol_sha,
                "predictions": predictions, "truth_members_decoded": False})
    gt = {}
    for name in SEQUENCES:
        raw = archive.read(f"train/{name}/gt/gt.txt")
        dest = root / "evaluator_only" / name / "gt"
        dest.mkdir(parents=True)
        (dest / "gt.txt").write_bytes(raw)
        gt[name] = SHA(raw)
    write_json(root / "EVALUATOR_INPUTS.json", {"utc": STAMP(), "ground_truth": gt,
                "role": "EVALUATOR_ONLY_AFTER_PREDICTION_FREEZE"})
    invoke(source, root, "evaluate", [sys.executable, "-B", str(script), "--mode", "evaluate",
            "--out", str(root), "--config", str(protocol_path), "--config-sha256", protocol_sha,
            "--trackeval", args.trackeval])
    result = {"schema": "FFBBP_R01_NATIVE_INTAKE_INTEGRATION_ACCEPTANCE_V1", "accepted": True,
              "sequence_ids": list(SEQUENCES), "distinct_physical_sequences": 7,
              "frames": sum(c["native_info"]["frames"] for c in contract["sequences"].values()),
              "input_detections": sum(c["input_rows"] for c in contract["sequences"].values()),
              "output_rows": rows, "prediction_sha256": predictions,
              "evaluation_sha256": SHA((root / "EVALUATION.json").read_bytes()),
              "all_bridge_direct_prediction_bytes_equal": True,
              "truth_decoded_only_after_prediction_freeze": True,
              "scope": "LOCAL_DEVELOPMENT_COMPARATOR_NOT_IMAGE_DETECTOR_OR_POSTERIOR_QUALIFICATION",
              "programme_release": "DENY_FULL_RELEASE"}
    write_json(root / "ACCEPTANCE.json", result)
    print(json.dumps(result), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=("campaign", "bridge", "direct", "evaluate"), default="campaign")
    p.add_argument("--out", required=True)
    p.add_argument("--dataset")
    p.add_argument("--dataset-sha256")
    p.add_argument("--trackeval")
    p.add_argument("--config")
    p.add_argument("--config-sha256")
    p.add_argument("--sequence")
    a = p.parse_args()
    if a.mode == "campaign":
        if not a.dataset or not a.dataset_sha256 or not a.trackeval:
            p.error("campaign requires --dataset, --dataset-sha256 and --trackeval")
        campaign(a)
    else:
        if not a.config or not a.config_sha256 or (a.mode in ("bridge", "direct") and not a.sequence):
            p.error("worker requires pinned --config and a sequence for tracking")
        if a.mode == "evaluate" and not a.trackeval:
            p.error("evaluate requires --trackeval")
        worker(a)


if __name__ == "__main__":
    main()
