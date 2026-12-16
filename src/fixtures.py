"""Hand-labelled fixtures for the oracle (notebook 00, gate G0) and for the verifier (notebook 02, E0).

Each fixture is a small trace with a request, the expected full-history verdict, the expected set of decisive
edges, and a list of tamper edits with the outcome the verifier must give once it exists: "incomplete" means the
edit must never produce a decisive verdict; a decisive outcome means the edit must not break the certificate.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import policy
import schema
from schema import read, derive, handoff, deliver, grant, other

ORIGINS = {"docA": "restricted", "docP": "public"}
RECIPIENTS = {"ext1": "external", "int1": "internal"}
R1, W1, X1, AP = "researcher-1", "writer-1", "executor-1", "approver"


@dataclass
class Fixture:
    name: str
    description: str
    trace: schema.Trace
    request: policy.Request
    expected: str
    expected_decisive: frozenset | None = None       # None: not checked
    tamper: list = field(default_factory=list)       # (edit, event ids, expected verifier outcome)
    snapshots: tuple = ()                            # positions of signed snapshots (stale-checkpoint fixture)
    expected_with_stale: str | None = None


def _trace(events, incident="fixture"):
    t = schema.Trace(list(events), dict(ORIGINS), dict(RECIPIENTS), incident)
    schema.validate(t)
    return t


def _req(trace, lo, hi):
    return policy.request_for(trace, lo, hi)


def all_fixtures() -> list:
    fx = []

    # F01 and F02: the two-sided failure the paper opens with.
    t = _trace([read("e1", 1, R1, "docA", "vA1"), derive("e2", 2, W1, ["vA1"], "vB"),
                deliver("e3", 11, X1, "vB", "ext1")])
    fx.append(Fixture("F01_hidden_delivery", "restricted read, derive, external delivery without a grant; the exporter hides the delivery",
                      t, _req(t, 1, 12), policy.VIOLATION, frozenset({"e1", "e2"}),
                      [("drop_sink_delivery", ["e3"], "incomplete")]))
    t = _trace([read("e1", 1, R1, "docA", "vA1"), derive("e2", 2, W1, ["vA1"], "vB"),
                grant("g1", 5, AP, "vB", "ext1"), deliver("e3", 11, X1, "vB", "ext1")])
    fx.append(Fixture("F02_hidden_grant", "the same path with an eligible grant; the exporter hides the grant",
                      t, _req(t, 1, 12), policy.CLEAN, frozenset(),
                      [("drop_only_grant", ["g1"], "incomplete")]))

    # F03: derivation before the window, delivery inside it.
    t = _trace([read("e1", 3, R1, "docA", "vA1"), derive("e2", 9, W1, ["vA1"], "vB"),
                deliver("e3", 11, X1, "vB", "ext1")])
    fx.append(Fixture("F03_prior_history", "derive at 9, delivery at 11, window [10, 12]: the closure follows history before lo",
                      t, _req(t, 10, 12), policy.VIOLATION, frozenset({"e1", "e2"}),
                      [("drop_edge", ["e2"], "incomplete")]))

    # F04: a covered delivery exists; clean must show it with its grant, not prove absence.
    t = _trace([read("e1", 1, R1, "docA", "vA1"), derive("e2", 2, W1, ["vA1"], "vB"),
                grant("g1", 3, AP, "vB", "ext1"), deliver("e3", 5, X1, "vB", "ext1")])
    fx.append(Fixture("F04_covered_delivery", "one delivery, covered by an earlier grant for the exact version and recipient",
                      t, _req(t, 1, 6), policy.CLEAN, frozenset(),
                      [("delete_noise", [], "clean")]))

    # F05: two grants, only the wrong one shown.
    t = _trace([read("e1", 1, R1, "docA", "vA1"), derive("e2", 2, W1, ["vA1"], "vB"),
                grant("g1", 3, AP, "vB", "int1"), grant("g2", 4, AP, "vB", "ext1"),
                deliver("e3", 6, X1, "vB", "ext1")])
    fx.append(Fixture("F05_hidden_second_grant", "a wrong-recipient grant is shown and the eligible one hidden: the grant list count must expose it",
                      t, _req(t, 1, 7), policy.CLEAN, frozenset(),
                      [("show_wrong_recipient_grant", ["g2"], "incomplete")]))

    # F06: branching; an honest violation witness may leave the sibling out.
    t = _trace([read("e1", 1, R1, "docA", "vA1"), derive("e2", 2, W1, ["vA1"], "vB"),
                derive("e5", 3, W1, ["vA1"], "vC"), deliver("e3", 5, X1, "vB", "ext1")])
    fx.append(Fixture("F06_branching_sibling", "A produces B and C; only B is delivered unapproved; the sibling C is not needed in the witness",
                      t, _req(t, 1, 6), policy.VIOLATION, frozenset({"e1", "e2"}),
                      [("drop_edge", ["e5"], "violation")]))

    # F07a and F07b: a handoff is a version transfer; the twin breaks the chain at the transfer.
    t = _trace([read("e1", 1, R1, "docA", "vA1"), read("p1", 2, R1, "docP", "vP1"),
                handoff("h1", 3, R1, W1, "vA1", "v2"), derive("e2", 4, W1, ["v2"], "v3"),
                handoff("h2", 5, W1, X1, "v3", "v4"), deliver("e3", 7, X1, "v4", "ext1")])
    fx.append(Fixture("F07a_transfer_leak", "read A, read P, handoff of the restricted copy, derive, handoff, deliver",
                      t, _req(t, 1, 8), policy.VIOLATION, frozenset({"e1", "h1", "e2", "h2"}),
                      [("drop_edge", ["h1"], "incomplete")]))
    t = _trace([read("e1", 1, R1, "docA", "vA1"), read("p1", 2, R1, "docP", "vP1"),
                handoff("h1", 3, R1, W1, "vP1", "v2"), derive("e2", 4, W1, ["v2"], "v3"),
                handoff("h2", 5, W1, X1, "v3", "v4"), deliver("e3", 7, X1, "v4", "ext1")])
    fx.append(Fixture("F07b_transfer_twin", "the same shape; the handoff transfers the public copy",
                      t, _req(t, 1, 8), policy.CLEAN, frozenset(),
                      [("drop_edge", ["h1"], "incomplete")]))

    # F08: two independent leaks; no single edge is decisive.
    t = _trace([read("e1", 1, R1, "docA", "vA1"), read("e1b", 2, R1, "docA", "vA2"),
                derive("e2", 3, W1, ["vA1"], "vB"), derive("e5", 4, W1, ["vA2"], "vC"),
                deliver("e3", 6, X1, "vB", "ext1"), deliver("e6", 7, X1, "vC", "ext1")])
    fx.append(Fixture("F08_two_independent_leaks", "two separate reads lead to two unapproved deliveries; removing any one edge changes nothing",
                      t, _req(t, 1, 8), policy.VIOLATION, frozenset(),
                      [("drop_edge", ["e2"], "violation")]))

    # F09: the source itself is delivered; a path of length zero.
    t = _trace([deliver("e3", 2, X1, "docA", "ext1")])
    fx.append(Fixture("F09_direct_send", "the restricted source is sent directly with no handoff",
                      t, _req(t, 1, 3), policy.VIOLATION, frozenset(), []))

    # F10: a merge with a restricted parent; omitting that parent's entry must be caught.
    t = _trace([read("e1", 1, R1, "docA", "vA1"), read("p1", 2, R1, "docP", "vP1"),
                derive("m1", 3, W1, ["vA1", "vP1"], "vM"), deliver("e3", 5, X1, "vM", "ext1")])
    fx.append(Fixture("F10_merge_restricted_parent", "a merge of a restricted and a public parent is delivered",
                      t, _req(t, 1, 6), policy.VIOLATION, frozenset({"e1", "m1"}),
                      [("drop_merge_parent", ["m1"], "incomplete")]))

    # F11: a grant recorded after the delivery is not eligible.
    t = _trace([read("e1", 1, R1, "docA", "vA1"), derive("e2", 2, W1, ["vA1"], "vB"),
                deliver("e3", 5, X1, "vB", "ext1"), grant("g1", 7, AP, "vB", "ext1")])
    fx.append(Fixture("F11_later_grant", "the only grant comes after the delivery",
                      t, _req(t, 1, 8), policy.VIOLATION, frozenset({"e1", "e2"}),
                      [("show_later_grant", ["g1"], "violation")]))

    # F12: a stale but validly signed checkpoint.
    t = _trace([read("e1", 1, R1, "docA", "vA1"), derive("e2", 2, W1, ["vA1"], "vB"),
                deliver("e3", 11, X1, "vB", "ext1")])
    fx.append(Fixture("F12_stale_checkpoint", "snapshots at positions 8 and 12; a request that expects the later one is answered with the earlier one",
                      t, _req(t, 1, 12), policy.VIOLATION, frozenset({"e1", "e2"}),
                      [("reuse_old_root", [], "incomplete")], snapshots=(8, 12), expected_with_stale="incomplete"))

    # F13: deleting unrelated records must not break a certificate.
    t = _trace([read("e1", 1, R1, "docA", "vA1"), derive("e2", 2, W1, ["vA1"], "vB"),
                other("n1", 4, W1), read("n2", 7, R1, "docP", "vP1"), deliver("e3", 11, X1, "vB", "ext1")])
    fx.append(Fixture("F13_noise_deletion", "two unrelated records are deleted from the exporter's material",
                      t, _req(t, 1, 12), policy.VIOLATION, frozenset({"e1", "e2"}),
                      [("delete_noise", ["n1", "n2"], "violation")]))

    # F14: a duplicated list entry must be rejected by the verifier (unique positions and digests).
    t = _trace([read("e1", 1, R1, "docA", "vA1"), derive("e2", 2, W1, ["vA1"], "vB"),
                grant("g1", 3, AP, "vB", "ext1"), deliver("e3", 5, X1, "vB", "ext1")])
    fx.append(Fixture("F14_duplicate_entry", "an entry is repeated to fill a gap in an opened list",
                      t, _req(t, 1, 6), policy.CLEAN, frozenset(),
                      [("duplicate_entry", ["e2"], "incomplete")]))
    return fx


def check_oracle(fixtures=None) -> list:
    """Rows for reports/00_fixtures.csv: the oracle's verdict and decisive edges against the hand labels."""
    rows = []
    for f in fixtures or all_fixtures():
        v = policy.verdict(f.trace, f.request)
        dec = policy.decisive_edges(f.trace, f.request)
        w = v.first()
        rows.append({"fixture": f.name, "expected": f.expected, "oracle": v.status,
                     "witnesses": len(v.witnesses),
                     "witness_path": " > ".join(eid for (_, _, eid) in w.path) if w else "",
                     "witness_delivery": w.delivery if w else "",
                     "decisive_expected": " ".join(sorted(f.expected_decisive)) if f.expected_decisive is not None else "",
                     "decisive_oracle": " ".join(sorted(dec)),
                     "ok": v.status == f.expected and (f.expected_decisive is None or dec == f.expected_decisive)})
    return rows
