"""Private finite-count output and local, replayable budget ledger.

All policy, key, checkpoint and request identifiers belong to the controller.
Only the randomized integer in the receipt may be treated as a protected output.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from pathlib import Path
import re
import secrets
import sqlite3
from contextlib import closing
from dataclasses import dataclass

from .common import BudgetExceeded, Refusal, canonical

MECHANISM = "FFBBP_CAPPED_ENTITY_COUNT_Q_HALF_V1"
_ID = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,95}")
_HEX = re.compile(r"[0-9a-f]{64}")


def _require(ok, reason):
    if not ok:
        raise Refusal(reason)


def _cap(value):
    _require(type(value) is int and 1 <= value <= 256, "public count range")


def mass_row(count: int, cap: int) -> tuple[int, ...]:
    """Integer masses of min(cap, max(0, count + two_sided_geometric(1/2)))."""
    _cap(cap)
    _require(type(count) is int and 0 <= count <= cap, "count outside range")
    return tuple(1 << (cap - abs(j - count) + int(j in (0, cap))) for j in range(cap + 1))


def verify_mass_table(cap: int) -> dict:
    """Check every output atom for every possible neighbouring count, both ways."""
    _cap(cap)
    denominator = 3 << cap
    previous = None
    worst_numerator = 0
    for t in range(cap + 1):
        row = mass_row(t, cap)
        _require(sum(row) == denominator and min(row) > 0, "probability mass identity")
        worst_numerator = max(worst_numerator, sum(abs(j - t) * w for j, w in enumerate(row)))
        if previous is not None:
            _require(all(a <= 2*b and b <= 2*a for a, b in zip(row, previous)),
                     "neighbour likelihood-ratio bound")
        previous = row
    return {"mechanism": MECHANISM, "cap": cap, "denominator": denominator,
            "directed_atom_checks": 2 * cap * (cap + 1), "max_ratio": 2,
            "epsilon": "ln(2)", "delta": 0,
            "max_expected_absolute_noise_numerator": worst_numerator,
            "metric_target": "capped contributing-entity count"}


def _sample(bits: dict, cap: int) -> int:
    # Each stable entity contributes exactly one Boolean over the whole query.
    _require(type(bits) is dict and all(type(k) is str and k and type(v) is bool
                                       for k, v in bits.items()), "entity indicator domain")
    weights = mass_row(min(sum(bits.values()), cap), cap)
    ticket = secrets.randbelow(3 << cap)
    chosen = 0
    total = 0
    for weight in weights:
        total += weight
        chosen += int(ticket >= total)
    _require(total == 3 << cap and chosen <= cap, "mass calculation")
    return chosen


@dataclass(frozen=True)
class CountPolicy:
    study: str
    cap: int
    releases: int

    def __post_init__(self):
        _require(type(self.study) is str and _ID.fullmatch(self.study), "public study ID")
        _cap(self.cap)
        _require(type(self.releases) is int and 1 <= self.releases <= 32,
                 "release budget in ln(2) units")


class CountLedger:
    """One trusted curator, one ledger per protected population, no network endpoint."""

    def __init__(self, path, policy: CountPolicy, key: bytes):
        _require(type(policy) is CountPolicy and type(key) is bytes and len(key) == 32,
                 "pinned policy and 32-byte MAC key required")
        p = Path(path)
        _require(p.is_absolute() and p == p.resolve() and p.parent.is_dir() and
                 not p.parent.stat().st_mode & 0o077, "private ledger parent")
        self._file = p
        self._policy = policy
        self._key = key

    def _mac(self, *args):
        return hmac.new(self._key, canonical([MECHANISM, self._policy, *args]),
                        hashlib.sha256).hexdigest()

    def _connect(self):
        p = self._file
        _require(p.is_file() and p.resolve() == p and p.stat().st_nlink == 1 and
                 not (p.stat().st_mode | p.parent.stat().st_mode) & 0o077, "private ledger required")
        db = sqlite3.connect(p.as_uri() + "?mode=rw", uri=True, timeout=5.0)
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE")
        return db

    def initialize(self) -> str:
        """Create once. Never modify or implicitly recreate an existing ledger."""
        try:
            os.close(os.open(self._file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        except OSError as exc:
            raise Refusal("fresh private ledger required") from exc
        root = self._mac("genesis")
        with closing(self._connect()) as db, db:
            db.execute("CREATE TABLE policy (root TEXT PRIMARY KEY NOT NULL)")
            db.execute("INSERT INTO policy VALUES (?)", (root,))
            db.execute("CREATE TABLE draws (n INTEGER PRIMARY KEY, request TEXT UNIQUE NOT NULL, "
                       "output INTEGER NOT NULL, head TEXT NOT NULL)")
        return root

    def _history(self, db):
        root = self._mac("genesis")
        _require(db.execute("SELECT root FROM policy").fetchmany(2) == [(root,)], "policy binding")
        _require(not db.execute("SELECT 1 FROM sqlite_master WHERE type IN ('trigger','view')").fetchone(),
                 "ledger schema")
        rows = db.execute("SELECT n, request, output, head FROM draws ORDER BY n").fetchmany(
            self._policy.releases + 1)
        _require(len(rows) <= self._policy.releases, "budget ledger length")
        prev = root
        for seq, (n, name, value, head) in enumerate(rows, start=1):
            _require(type(n) is int and n == seq and type(name) is str and _ID.fullmatch(name)
                     and type(value) is int and 0 <= value <= self._policy.cap
                     and type(head) is str and _HEX.fullmatch(head)
                     and hmac.compare_digest(self._mac(prev, n, name, value), head), "ledger integrity")
            prev = head
        return rows, prev

    def draw(self, indicators: dict, *, request: str, expected_head: str) -> dict:
        """Commit before returning. Replaying a request never draws fresh noise."""
        _require(type(request) is str and _ID.fullmatch(request) and type(expected_head) is str
                 and _HEX.fullmatch(expected_head), "public request and external head required")
        with closing(self._connect()) as db, db:
            rows, head = self._history(db)
            previous = rows[-2][3] if len(rows) >= 2 else self._mac("genesis")
            # Permit a single lost-response retry at the previous controller checkpoint.
            lost_reply = bool(rows and rows[-1][1] == request and expected_head == previous)
            _require(expected_head == head or lost_reply, "stale or rolled back ledger")
            cached = {row[1]: row[2] for row in rows}
            if request in cached:
                output = cached[request]
                used = len(rows)
            else:
                used = len(rows) + 1
                if used > self._policy.releases:
                    raise BudgetExceeded("privacy budget exhausted")
                output = _sample(indicators, self._policy.cap)
                head = self._mac(head, used, request, output)
                db.execute("INSERT INTO draws VALUES (?,?,?,?)", (used, request, output, head))
                _require(self._history(db)[1] == head, "ledger readback")
        return {"value": output, "controller_head": head, "composed_ln2_units": used,
                "delta": 0, "full_release_authorized": False}
