"""Reconstruct the full synthetic N29 law from one externally pinned N30 generation.

Rows and columns index (physical state, paired H origins) at the two epochs.
A matrix entry gives the smoothed probability of that complete labelled path.
The terminal field and nuisance select the conditional Gaussian for the latent
operator variable. This is the entire mixture, including cross-time dependence.

N30 owns the single durable transaction. Its source log and verified receipt
suffice for exact local reconstruction. Keep the token outside the database.
A prior token is usable only with the current pin for archived replay. This
interface cannot authenticate a replacement database, extend the registered
clock or admit external sources.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
import json
import math

import numpy as np

from . import dev60_hgco as checkpoint
from . import n29_variable_hgco as law
from . import n30_durable_replay as journal_api

Refusal = journal_api.Refusal
SCHEMA = "FFBBP_DEV61_N29_FULL_POSTERIOR_V1"
TOLERANCE = checkpoint.TOLERANCE


def _components(case, reference):
    """Check each joint Gaussian component against the precision-form oracle."""
    ops = {op["sensor"]: op for op in case["O"]}
    result = []
    for field in (-1, 1):
        for nuisance in (-1, 1):
            state = (0, field, 0, -1, -1, nuisance)
            evidence, mean, cov = law.O_conditional(state, ops)
            target, mu, sigma = reference[field, nuisance]
            if not (math.isfinite(evidence) and evidence > 0 and
                    math.isclose(evidence, target, rel_tol=TOLERANCE) and
                    np.all(np.isfinite(mean)) and np.all(np.isfinite(cov)) and
                    np.allclose(mean, mu, atol=TOLERANCE, rtol=TOLERANCE) and
                    np.allclose(cov, sigma, atol=TOLERANCE, rtol=TOLERANCE) and
                    np.allclose(cov, cov.T, atol=TOLERANCE, rtol=0)):
                raise Refusal("conditional operator disagreement")
            result.append({"field": field, "nuisance": nuisance,
                           "mean": mean.tolist(), "covariance": cov.tolist()})
    return result


def _path_matrix(joint, reference):
    # Every valid state/origin pair at epoch zero can be followed by every
    # valid pair at epoch one, including paths with births, losses or regrouping.
    first = sorted({(s, a) for s, _, a, _ in joint})
    last = sorted({(t, b) for _, t, _, b in joint})
    if not joint or joint.keys() != reference.keys() or len(first) * len(last) != len(joint):
        raise Refusal("incomplete joint path support")
    matrix = []
    for s, a in first:
        row = []
        for t, b in last:
            p, q = joint[s, t, a, b], reference[s, t, a, b]
            # An absolute tolerance alone can hide a large relative error
            # in an unlikely path. Every positive path must agree.
            if not (math.isfinite(p) and p > 0 and math.isclose(p, q, rel_tol=TOLERANCE)):
                raise Refusal("relative path mass disagreement")
            row.append(p)
        matrix.append(row)
    if abs(math.fsum(p for row in matrix for p in row) - 1) >= TOLERANCE:
        raise Refusal("joint path mass is not one")

    def labels(pairs):
        return [{"state": list(state), "origins": origins} for state, origins in pairs]

    return {"state_fields": ["live_mask", "field", "grouped", "w0", "w1", "nuisance"],
            "rows": labels(first), "columns": labels(last), "probabilities": matrix}


def _prepare(journal, token):
    case, pin = checkpoint._snapshot(journal, token)
    return _assemble(case, checkpoint._prepare(journal, pin, include_laws=True))


def _assemble(case, checked):
    work, projection, joint, reference, operators = checked
    evidence = work["report"]["evidence_density"]
    if not (math.isfinite(evidence) and evidence > 0 and math.isclose(
            evidence, work["review"]["independent_evidence"], rel_tol=TOLERANCE)):
        raise Refusal("relative evidence disagreement")
    return work, dict(projection, schema=SCHEMA, physical_times=case["physical_times"],
                      evidence_density=evidence, path_law=_path_matrix(joint, reference),
                      conditional_operator=_components(case, operators),
                      source_class=case["source_class"], arithmetic="BINARY64",
                      release_authorized=False)


def commit_posterior(journal, token):
    """Verify every path before asking N30 to recompute and commit once."""
    work, posterior = _prepare(journal, token)
    journal.commit_verified(work)
    return checkpoint._readback(journal, token, work, posterior)


def replay_posterior(journal, token):
    """Return all posterior coordinates for a committed current generation, read only."""
    work, posterior = _prepare(journal, token)
    return checkpoint._readback(journal, token, work, posterior)


def replay_archived(journal, current_token, earlier_token):
    """Check a prior committed law under a separately pinned current head.

    Read the complete chain and the requested prefix in one SQLite snapshot.
    The following event's checked parent authenticates the prefix relative
    to the current token. Never move the journal head, issue an old receipt
    or trust a cached posterior. An uncommitted prefix cannot be replayed.
    """
    _, now = checkpoint._snapshot(journal, current_token)
    g = earlier_token.get("generation") if type(earlier_token) is dict else None
    if type(g) is not int or not 0 <= g < now["generation"]:
        raise Refusal("expected a strictly earlier generation")
    con = journal.db
    con.execute("BEGIN")
    try:
        # N30 checks every baseline, event, revision and hash in this snapshot.
        _, bound = journal.snapshot()
        if bound != now:
            raise journal_api.StaleGeneration("source changed during archived replay")
        case = json.loads(con.execute("SELECT baseline_json FROM journal_meta WHERE id=1").fetchone()[0])
        head, = con.execute("SELECT previous_head FROM journal_events WHERE gen=?", (g + 1,)).fetchone()
        revisions = dict.fromkeys(now["revisions"], 0)
        for slot, rev, action, payload in con.execute(
                "SELECT slot, revision, action, payload_json FROM journal_events WHERE gen<=? ORDER BY gen",
                (g,)):
            journal_api._apply(case, slot, action, json.loads(payload) if payload is not None else None)
            revisions[slot] = rev
        pin = dict(now, generation=g, head=head, case_sha256=case["case_sha256"], revisions=revisions)
        if journal_api.canonical(pin) != journal_api.canonical(earlier_token):
            raise journal_api.StaleGeneration("prior pin is not a prefix of this history")
        stored = con.execute(
            "SELECT head, case_sha, report_json, oracle_json, joint_sha, receipt_sha "
            "FROM verified_receipts WHERE generation=?", (g,)).fetchone()
        if stored is None:
            raise Refusal("no committed posterior at prior generation")
    finally:
        con.rollback()

    work, posterior = _assemble(case, checkpoint._prepare_case(journal, case, pin, include_laws=True))
    core = {k: work[k] for k in ("generation", "head", "case_sha", "joint_sha")}
    report = journal_api.canonical(work["report"])
    oracle = journal_api.canonical(work["review"])
    checksum = journal_api.digest(dict(core, report_json=report, oracle_json=oracle))
    if stored != (head, pin["case_sha256"], report, oracle, work["joint_sha"], checksum):
        raise journal_api.JournalCorrupt("prior receipt differs from full source replay")
    checkpoint._snapshot(journal, now)
    return dict(posterior, receipt={"generation": g, "head": head, "case_sha256": pin["case_sha256"],
                                    "joint_sha": work["joint_sha"], "receipt_sha256": checksum})


def verify_posterior(journal, token, posterior):
    """Check the entire external JSON record by direct reconstruction from sources."""
    actual = replay_posterior(journal, token)
    if type(posterior) is not dict or journal_api.canonical(actual) != journal_api.canonical(posterior):
        raise Refusal("full posterior differs from replay")
    return True


def association_bounds(journal, token, *, retain, factor_ppm=0):
    """Keep the top K complete H-origin histories and quantify the loss.

    Group all paths by their *pair* of origins, leaving all physical states
    in a retained history. P is the exact renormalization of the issued
    binary64 weights. Q conditions P on retained histories S. Thus their
    total variation is P(S complement).

    Assume a target with unchanged support whose unnormalized path weights
    are perturbed by a factor in [1-e, 1+e] per active H/C/O epoch bundle,
    where e is factor_ppm / 1,000,000. For n bundles the product lies in
    [L,H] = [(1-e)^n, (1+e)^n]. Without assuming independence, bound omitted
    probability by scaling the two partition sums in opposite directions.
    On S, target mass dominates P*L/H and Q dominates P, so their overlap is
    at least P(S)*L/H. This is a conditional sensitivity analysis on finite
    paths. It provides no validation of the assumed perturbation radius.
    """
    if type(retain) is not int or not 1 <= retain <= 81:
        raise Refusal("retain must be an integer from 1 to 81")
    if type(factor_ppm) is not int or not 0 <= factor_ppm < 1_000_000:
        raise Refusal("invalid factor perturbation")
    posterior = replay_posterior(journal, token)
    law_matrix = posterior["path_law"]
    scores = defaultdict(int)
    # Every binary64 value is an integer multiple of 2**-1074. Sum in
    # these units so no low-mass origin can disappear in a subtraction.
    scale = 1 << 1074
    for start, row in zip(law_matrix["rows"], law_matrix["probabilities"]):
        for end, p in zip(law_matrix["columns"], row):
            numerator, denominator = p.as_integer_ratio()
            scores[start["origins"], end["origins"]] += numerator * (scale // denominator)
    selected = sorted(scores, key=lambda pair: (-scores[pair], pair))[:retain]
    total = sum(scores.values())
    kept = sum(scores[pair] for pair in selected)
    removed = total - kept
    n = posterior["ancestry"]["factor_count"]
    low, high = (1_000_000 - factor_ppm)**n, (1_000_000 + factor_ppm)**n
    return {
        "schema": "FFBBP_DEV61_N29_ASSOCIATION_SENSITIVITY_V1",
        "source_token_sha256": posterior["source_token_sha256"],
        "receipt_sha256": posterior["receipt"]["receipt_sha256"],
        "origin_histories": len(scores), "retain": retain,
        "retained": [{"origins": list(pair), "probability": str(Fraction(scores[pair], kept))}
                     for pair in selected],
        "nominal_joint_tv": str(Fraction(removed, total)),
        "active_bundles": n, "assumed_factor_ppm": factor_ppm,
        "target_omission_interval": [
            str(Fraction(removed * low, removed * low + kept * high)),
            str(Fraction(removed * high, removed * high + kept * low))],
        "target_joint_tv_upper": str(1 - Fraction(kept * low, total * high)),
        "scope": "FINITE_N29_PATHS_CONDITIONAL_ON_FACTOR_RATIOS",
        "upstream_radius_verified": False, "independent_acceptance": False,
        "claim": "SOFT_ONLY", "release_authorized": False,
    }
