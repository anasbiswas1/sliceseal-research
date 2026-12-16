"""Finite specification check of the two decision rules (plan v2, Sections 3.6 and 3.7).

A tiny policy model with one restricted source a and two other versions b and c: three possible dependency edges
(a to b, a to c, b to c), one possible external delivery per version and one possible earlier eligible grant per
version. Every fact is absent, present but hidden from the auditor, or present and shown: 3^9 combinations of a
history and a disclosed subset. Two rules are compared on every combination against a closed-form ground truth:

- visible facts only: treat what is shown as the whole history;
- ideal coverage: the clean rule may ask whether every opened outgoing list is complete, and the violation rule
  whether a candidate grant is truly absent (perfect answers standing in for the list openings of Section 3.3).

The guarded rule must never give a wrong decisive answer and must decide every intact history. The counts are a
property of this finite model, not error rates of any implementation; they pin the specification that the
verifier of notebook 02 must meet, and the enumeration doubles as a regression test for it.
"""
from __future__ import annotations

from collections import Counter
from itertools import product

EDGES = (("a", "b"), ("a", "c"), ("b", "c"))
DELIVERIES = tuple(("send", x) for x in "abc")
GRANTS = tuple(("grant", x) for x in "abc")
FACTS = EDGES + DELIVERIES + GRANTS

REFERENCE = {
    "intact_total": 512, "intact_clean": 285, "intact_violation": 227, "combinations": 19683,
    ("clean", "visible facts only"): {"clean": 8328, "violation": 2389, "incomplete": 0},
    ("violation", "visible facts only"): {"clean": 4601, "violation": 4365, "incomplete": 0},
    ("clean", "ideal coverage"): {"clean": 1740, "violation": 0, "incomplete": 8977},
    ("violation", "ideal coverage"): {"clean": 0, "violation": 3587, "incomplete": 5379},
}


def full_verdict(truth) -> str:
    reachable = {"a"}
    if ("a", "b") in truth:
        reachable.add("b")
    if ("a", "c") in truth or (("a", "b") in truth and ("b", "c") in truth):
        reachable.add("c")
    for x in reachable:
        if ("send", x) in truth and ("grant", x) not in truth:
            return "violation"
    return "clean"


def evaluate(visible, truth):
    """The naive rule on the visible facts and the guarded rule with ideal coverage answers."""
    seen, pending = {"a"}, ["a"]
    complete = True
    unapproved_in_view = set()
    while pending:
        x = pending.pop()
        keys = {(u, v) for u, v in EDGES if u == x} | {("send", x)}
        outgoing = visible & keys
        if outgoing != (truth & keys):          # ideal answer: is the opened outgoing list complete?
            complete = False
        for kind, target in outgoing:
            if kind == "send":
                if ("grant", x) not in visible:
                    unapproved_in_view.add(x)
            elif target not in seen:
                seen.add(target)
                pending.append(target)
    naive = "violation" if unapproved_in_view else "clean"
    if any(("grant", x) not in truth for x in unapproved_in_view):   # ideal answer: is the grant truly absent?
        guarded = "violation"
    elif complete and not unapproved_in_view:
        guarded = "clean"
    else:
        guarded = "incomplete"
    return naive, guarded


def run() -> dict:
    counts, intact = Counter(), Counter()
    for states in product(range(3), repeat=len(FACTS)):       # 0 absent, 1 present but hidden, 2 shown
        truth = {f for f, s in zip(FACTS, states) if s}
        view = {f for f, s in zip(FACTS, states) if s == 2}
        correct = full_verdict(truth)
        naive, guarded = evaluate(view, truth)
        if naive != full_verdict(view) or guarded not in {correct, "incomplete"}:
            raise AssertionError((truth, view, correct, naive, guarded))
        if view == truth:
            if guarded != correct:
                raise AssertionError(("intact", truth, guarded))
            intact[correct] += 1
        counts[(correct, "visible facts only", naive)] += 1
        counts[(correct, "ideal coverage", guarded)] += 1
    table = {}
    for rule in ("visible facts only", "ideal coverage"):
        for truth in ("clean", "violation"):
            table[(truth, rule)] = {v: counts[(truth, rule, v)] for v in ("clean", "violation", "incomplete")}
    table["intact_total"] = sum(intact.values())
    table["intact_clean"] = intact["clean"]
    table["intact_violation"] = intact["violation"]
    table["combinations"] = sum(counts.values()) // 2
    return table


def matches_reference(table: dict) -> bool:
    return all(table[k] == v for k, v in REFERENCE.items())


def as_json(table: dict) -> dict:
    out = {}
    for k, v in table.items():
        out[" | ".join(k) if isinstance(k, tuple) else k] = v
    return out
