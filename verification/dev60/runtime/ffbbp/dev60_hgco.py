"""Reconstructible functional checkpoints of the N29/N30 two-epoch law.

The N30 database remains the only commit owner. A checkpoint is a projection
of an externally pinned generation, never a new evidence input. Retain the
token separately. Local hashes do not authenticate an untrusted database.
"""
from __future__ import annotations

import math
import sys
from collections import defaultdict

from . import n29_variable_hgco as law
from . import n30_durable_replay as journal_api
from .evidence_graph import EvidenceGraph, EvidenceNode
from ffbbp_research_reference import n29_independent_variable_oracle as oracle

Refusal = journal_api.Refusal
digest = journal_api.digest
canonical = journal_api.canonical
SCHEMA = "FFBBP_DEV60_N29_FUNCTIONAL_CHECKPOINT_V1"
TOLERANCE = 1e-12


def _snapshot(journal, token):
    if not __debug__:
        raise Refusal("the inherited reference requires assertions enabled")
    if type(journal) is not journal_api.RevisionJournal or journal.db.in_transaction:
        raise Refusal("expected a dedicated N30 journal outside a transaction")
    case, current = journal.snapshot()
    if type(token) is not dict or canonical(current) != canonical(token):
        raise journal_api.StaleGeneration("pin the full current source generation")
    return case, current


def _graph(case, token, report):
    bundles, ledger = law.validate(case)
    if canonical(ledger) != canonical(report["factor_ledger"]):
        raise Refusal("posterior and ancestry disagree")
    graph = EvidenceGraph()
    inactive = []
    for entry in ledger:
        family, epoch = entry["family"], entry["epoch"]
        row = bundles[family][0 if family == "O" else epoch]
        for sensor, op in row.items():
            root = op["raw_origin_id"]
            if root is not None:
                slot = journal_api.slot_name(family, epoch, sensor)
                graph.add(EvidenceNode(root, "SOURCE", digest(
                    [slot, token["revisions"][slot], op])))
        if not entry["root_ids"]:
            # An entirely unavailable opportunity contributes the unit likelihood.
            inactive.append(entry["factor_id"])
            continue
        node = EvidenceNode(entry["factor_id"], "FACTOR", digest(entry),
                            tuple(entry["root_ids"]),
                            likelihood_semantics=law.MODEL_ID + "/" + family)
        graph.add(node)
        graph.admit_factor(node.node_id, model_digest=case["model_sha256"], epoch=epoch)
    # No derived value can enter an update. These references only identify
    # candidates and their current parent. No stale feature values are reused.
    for proposal in case["derived_proposals"]:
        root = proposal["raw_origin_id"]
        graph.add(EvidenceNode("proposal:" + proposal["proposal_id"], "PROPOSAL",
                               digest([proposal, graph.nodes[root].content_digest]), (root,)))
    return {"graph_sha256": graph.graph_digest, "factor_count": len(graph.factors),
            "unit_likelihoods": inactive, "proposal_count": len(case["derived_proposals"]),
            "root_count": sum(n.kind == "SOURCE" for n in graph.nodes.values())}


def _functionals(joint):
    """Project the actual smoothed law, preserving count, group and origin ties."""
    cells = defaultdict(list)
    for (s, t, a, b), mass in joint.items():
        if not math.isfinite(mass) or mass < 0:
            raise Refusal("invalid joint probability")
        for family, value in (
            ("cardinality", (s[0].bit_count(), t[0].bit_count())),
            ("group", (s[2], t[2])),
            ("field", (s[1], t[1])),
            ("origins", (a, b)),
            ("births_and_losses", ((t[0] & ~s[0]).bit_count(), (s[0] & ~t[0]).bit_count())),
        ):
            cells[(family, value)].append(mass)
    result = {}
    for (family, value), terms in sorted(cells.items()):
        result.setdefault(family, {})[canonical(value)] = math.fsum(terms)
    if not result or any(abs(math.fsum(row.values()) - 1) >= TOLERANCE
                         for row in result.values()):
        raise Refusal("non-normalized smoothed projection")
    return result


def _check_count_tails(case):
    """The owner and oracle subtract near-equal terms for censored counts.

    Recheck against the positive Poisson series before trusting agreement.
    N29 bounds each C intensity by 5. Beyond k=64 the terms decrease by
    a factor of at least 13, with omitted mass below 1e-44 of the k=2 term.
    """
    for row in case["C"]:
        for op in row:
            if op["event"] != "OVERFLOW_2PLUS":
                continue
            for field in (-1, 1):
                for nuisance in (-1, 1):
                    rate = law.c.intensity(int(field == 1), nuisance, op)
                    if not 0 < rate <= 5:
                        raise Refusal("invalid censored count intensity")
                    terms = [math.exp(-rate) * rate * rate / 2]
                    for k in range(3, 65):
                        terms.append(terms[-1] * rate / k)
                    expected = law.C_REPORT_NONZERO * math.fsum(terms)
                    state = (0, field, 0, -1, -1, nuisance)
                    actual = law.C_factor(state, op)
                    # Allow for four count slots and subsequent normalization.
                    if expected < sys.float_info.min or not math.isclose(
                            actual, expected, rel_tol=TOLERANCE / 16, abs_tol=0.0):
                        raise Refusal("unresolved censored count tail")


def _check_support(case, report, joint):
    # The frozen W3 prior and all transitions are strictly positive. Each
    # single H return permits clutter and every live entity. Every other
    # return admits exactly one origin. Shared underflow can fool both runs.
    count = 1
    for row in case["H"]:
        singles = sum(op["event"] == "SINGLE" for op in row)
        count *= sum((1 + s[0].bit_count()) ** singles for s in law.h.STATES)
    if len(joint) != count or min(joint.values()) * report["evidence_density"] < sys.float_info.min:
        raise Refusal("lost or subnormal joint path mass")


def _prepare(journal, token):
    case, current = _snapshot(journal, token)
    _check_count_tails(case)
    try:
        report, joint = law.run(case)
    except law.Refusal as exc:
        raise Refusal("N29 did not resolve this posterior") from exc
    _check_support(case, report, joint)
    if (report["posterior_owner"] != "ONE_SHARED_HGCO_JOINT_INFERENCE"
            or report["claim"] != "SOFT_ONLY" or report["case_sha256"] != current["case_sha256"]):
        raise Refusal("incompatible posterior owner or claim")
    graph = _graph(case, current, report)
    observed = _functionals(joint)
    try:
        review = oracle.review(case, report, joint)
        _, reference, _ = oracle.exhaustive(case)
        expected = _functionals(reference)
    except AssertionError as exc:
        raise Refusal("full joint oracle disagreement") from exc
    if (observed.keys() != expected.keys() or
            any(row.keys() != expected[name].keys() for name, row in observed.items())):
        raise Refusal("different smoothed support")
    delta = max(abs(mass - expected[name][key]) for name, row in observed.items()
                for key, mass in row.items())
    if not delta < TOLERANCE:
        raise Refusal("smoothed functional disagreement")
    prepared = {"generation": current["generation"], "head": current["head"],
                "case_sha": current["case_sha256"], "report": report, "review": review,
                "joint_sha": journal._joint_digest(joint)}
    projection = {"schema": SCHEMA, "owner": report["posterior_owner"],
                  "claim": "SOFT_ONLY", "independent_acceptance": False,
                  "source_token_sha256": digest(current), "ancestry": graph,
                  "full_joint_entries": len(joint), "functionals": observed,
                  "max_functional_abs_difference": delta}
    return prepared, projection


def _readback(journal, token, prepared, projection):
    stored = journal.latest_receipt()
    if stored is None:
        raise Refusal("no committed verified posterior")
    core = {k: prepared[k] for k in ("generation", "head", "case_sha", "joint_sha")}
    core.update(report_json=canonical(prepared["report"]), oracle_json=canonical(prepared["review"]))
    if (stored["receipt_sha256"] != digest(core) or stored["joint_sha"] != prepared["joint_sha"]
            or stored["generation"] != token["generation"] or stored["head"] != token["head"]
            or stored["case_sha256"] != token["case_sha256"]):
        raise Refusal("receipt does not bind the reconstructed law")
    _snapshot(journal, token)
    return dict(projection, receipt=stored)


def commit_checkpoint(journal, token):
    """Commit through N30's existing compare-and-recompute transaction only."""
    prepared, projection = _prepare(journal, token)
    journal.commit_verified(prepared)
    return _readback(journal, token, prepared, projection)


def verify_checkpoint(journal, token, checkpoint):
    """Read-only replay of every value and the persisted receipt for this token."""
    prepared, projection = _prepare(journal, token)
    actual = _readback(journal, token, prepared, projection)
    if type(checkpoint) is not dict or canonical(checkpoint) != canonical(actual):
        raise Refusal("checkpoint differs from full source replay")
    return True
