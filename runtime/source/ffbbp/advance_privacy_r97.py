"""Read-only precheck for scoped, externally signed R97 evidence digests.

This is a new transport layer over the unchanged R97 return requirements.
Authentic administration, the truth of signed statements and scientific
admissibility always require separate review. No caller receives a grant.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from . import p1_external_enrollment_v1 as auth
from . import r93_external_custody_v1 as r93
from .p1_c4b_cgroup import find_cgroup2_mount
from .p1_c3_store import Refusal as MountRefusal

SCHEMA = "FFBBP_R97_REDACTED_INTAKE_V1"
REQUIREMENTS_SHA256 = "d373acc0eea0095b7c3256ad9aca9f168b11313ca597ed9e687209fdb25cc2ab"
CHECKPOINT_SHA256 = "353e6bb89c521b69929fe7a0641bc3943f23ff54bc3dbbb037d0d709fde25796"
ROLE_MAP = {
    "publisher": ("lineage_reviewer",),
    "custodians": ("custodian_a", "custodian_b", "offsite_consumer"),
    "host": ("host_admin", "host_assessor"),
    "science": ("study_owner", "recording_custodian", "inference_operator", "evaluator"),
}
ROLES = tuple(role for group in ROLE_MAP.values() for role in group)


def _require(ok, reason):
    if not ok:
        raise auth.Refusal(reason)


def _hex(value):
    auth.hex64(value)
    _require(value != "0"*64, "PLACEHOLDER_DIGEST")
    return value


def requirements(raw: bytes) -> dict:
    _require(type(raw) is bytes and hashlib.sha256(raw).hexdigest() == REQUIREMENTS_SHA256,
             "R97_CONTRACT_CHANGED")
    return auth.obj(auth.strict_loads(raw), ROLE_MAP, "R97_TRACKS")


def empty_report(contract: bytes) -> dict:
    req = requirements(contract)
    return {
        "schema": SCHEMA, "requirements_sha256": REQUIREMENTS_SHA256,
        "checkpoint_sha256": CHECKPOINT_SHA256,
        "tracks": {g: {"status": "NOT_SUPPLIED", "required_slots": len(r["required_return"])}
                   for g, r in req.items()},
        "status": "BLOCKED_EXTERNAL_DEPENDENCIES",
        "programme": r93.RELEASE, "full_release_authorized": False,
        "independence_established": False, "real_sources_authorized": False,
        "host_admitted": False, "protected_evaluation_accepted": False,
    }


def local_preflight(source_root) -> dict:
    """Never create cgroups. A visible mount still requires unchanged C4B exercises."""
    policy = r93.policy(Path(source_root).resolve()/"release"/"P1_R93_EXTERNAL_CUSTODY_WITNESS_POLICY_V1.json")
    try:
        _, rw = find_cgroup2_mount(Path("/proc/self/mountinfo").read_text(),
                                   Path("/sys/fs/cgroup"))
        status = "RW_MOUNT_ONLY_UNTESTED" if rw else "READ_ONLY"
    except (MountRefusal, OSError):
        status = "NO_VERIFIED_CGROUP2_MOUNT"
    return {"r93_policy_sha256": r93.POLICY_SHA, "signer_threshold": policy["signer_threshold"],
            "local_mount": status, "write_probe_performed": False, "host_admitted": False,
            "off_host_custody_proven": False}


def signed_message(scope_hash, root_hash, gate, role, decision, attachments):
    return auth.canonical({"schema": SCHEMA, "scope_sha256": scope_hash,
                           "trust_sha256": root_hash, "gate": gate, "role": role,
                           "decision": decision, "attachments": attachments})


def _trust(trust, pinned, now_ns):
    auth.obj(trust, ("schema", "keys", "valid_from_ns", "expires_ns", "revoked"),
             "TRUST_FIELDS")
    _require(trust["schema"] == SCHEMA and auth.sha(trust) == _hex(pinned), "TRUST_PIN")
    auth.interval(trust["valid_from_ns"], trust["expires_ns"], "TRUST_VALIDITY")
    _require(trust["valid_from_ns"] <= auth.integer(now_ns) < trust["expires_ns"], "TRUST_STALE")
    keys = auth.obj(trust["keys"], ROLES, "ROLE_ROSTER")
    _require(type(trust["revoked"]) is list and all(_hex(v) for v in trust["revoked"]),
             "REVOCATIONS")
    seen = set()
    for value in keys.values():
        _hex(value)
        _require(value not in seen and value not in trust["revoked"], "REUSED_OR_REVOKED_KEY")
        seen.add(value)
    return keys


def assess(contract: bytes, packet_raw: bytes, trust_raw: bytes, files: dict[str, bytes],
           *, expected_trust_sha256: str, expected_scope_sha256: str, now_ns: int) -> dict:
    """Verify redacted bytes supplied offline. Pin trust and scope out of band.

    Attachment names are logical slots e.g. publisher.01. No paths, downloads,
    secrets, raw weights, observations or protected labels belong in this API.
    """
    result = empty_report(contract)
    packet = auth.obj(auth.strict_loads(packet_raw), ("scope", "tracks"), "PACKET_SCHEMA")
    trust = auth.strict_loads(trust_raw)
    keys = _trust(trust, expected_trust_sha256, now_ns)
    scope = auth.obj(packet["scope"], ("schema", "requirements_sha256", "checkpoint_sha256",
                     "candidate_sha256", "population_sha256", "protocol_sha256",
                     "prior_head_sha256", "challenge_sha256"), "SCOPE_FIELDS")
    _require(scope["schema"] == SCHEMA and scope["requirements_sha256"] == REQUIREMENTS_SHA256
             and scope["checkpoint_sha256"] == CHECKPOINT_SHA256 and
             auth.sha(scope) == _hex(expected_scope_sha256), "SCOPE_MISMATCH")
    for field in scope:
        if field.endswith("_sha256"):
            _hex(scope[field])
    tracks = packet["tracks"]
    _require(type(tracks) is dict and tracks and set(tracks) <= set(ROLE_MAP), "TRACKS")
    _require(type(files) is dict and all(type(k) is str and type(v) is bytes and
             0 < len(v) <= 4_000_000 for k, v in files.items()), "REDACTED_BYTES")
    used = set()
    result["scope_sha256"] = expected_scope_sha256
    result["trust_sha256"] = expected_trust_sha256
    for gate, item in tracks.items():
        auth.obj(item, ("decision", "attachments", "signatures"), "TRACK_SCHEMA")
        decision = item["decision"]
        _require(decision in ("PASS", "UNKNOWN", "FAIL"), "DECISION_REQUIRED")
        entry = result["tracks"][gate]
        slots = {f"{gate}.{n:02}" for n in range(1, entry["required_slots"] + 1)}
        attachments = item["attachments"]
        _require(type(attachments) is dict and set(attachments) <= slots, "WRONG_SLOT")
        if decision == "PASS":
            _require(set(attachments) == slots, "INCOMPLETE_EVIDENCE")
        for slot, digest in attachments.items():
            _require(slot in files and hashlib.sha256(files[slot]).hexdigest() == _hex(digest),
                     "ATTACHMENT_MISMATCH")
            used.add(slot)
        signatures = auth.obj(item["signatures"], ROLE_MAP[gate], "SIGNER_QUORUM")
        for role, sig in signatures.items():
            _require(type(sig) is str and re.fullmatch("[0-9a-f]{128}", sig), "SIGNATURE_ENCODING")
            msg = signed_message(expected_scope_sha256, expected_trust_sha256, gate, role,
                                 decision, attachments)
            try:
                Ed25519PublicKey.from_public_bytes(bytes.fromhex(keys[role])).verify(
                    bytes.fromhex(sig), msg)
            except (InvalidSignature, ValueError) as exc:
                raise auth.Refusal("SIGNATURE_MISMATCH") from exc
        entry.update(status="SIGNED_STATEMENT_REQUIRES_REVIEW", issuer_claim=decision,
                     verified_signatures=len(signatures), hashed_attachments=len(attachments))
    _require(set(files) == used, "UNBOUND_FILES")
    if all(t.get("issuer_claim") == "PASS" for t in result["tracks"].values()):
        result["status"] = "COMPLETE_ENVELOPES_AWAIT_INDEPENDENT_REVIEW"
    return result
