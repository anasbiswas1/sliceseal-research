"""Disclosure probes (plan v2, Section 5.2 and Section 7, M5 and M5i).

Per trace, 20 true and 20 false yes-or-no questions about activity outside the audited core: did agent g read
document d; was version v delivered to recipient r; was a grant issued for v to r; did agent g hand anything to h;
does y descend from x. Every method gets the same auxiliary knowledge (the auditor can name every entity), so the
measure is how many facts an export settles. A "yes" needs a disclosed event that shows it; a "no" needs a complete
list that rules it out (or the whole window). Every settled answer is checked against the truth.
"""
from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field

import config
import policy
import schema

KINDS = ("read", "delivered", "granted", "handed", "related")
YES, NO, UNKNOWN = "yes", "no", "unknown"


@dataclass
class View:
    """What an auditor holds after one export: the real events it sees, the complete lists it holds (keyed by real
    identifiers), whether the whole window is shown as complete, and the identifiers it sees (for linkage)."""
    events: set = field(default_factory=set)
    complete: set = field(default_factory=set)
    whole: bool = False
    tokens: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Probe:
    kind: str
    args: tuple
    truth: bool
    zone: str            # near: touches the closure of the restricted sources; other: elsewhere


def _descendants(trace, x):
    adj = {}
    for u, w, _ in schema.edges(trace):
        adj.setdefault(u, []).append(w)
    seen, q = {x}, deque([x])
    while q:
        a = q.popleft()
        for b in adj.get(a, []):
            if b not in seen:
                seen.add(b); q.append(b)
    return seen - {x}


def make(trace: schema.Trace, req: policy.Request, core_events=(), seed=0) -> list:
    r = random.Random(seed)
    closure = set(policy.reach(trace, req.src, req.hi))
    core = set(core_events)
    agents = sorted({e.actor for e in trace.events} | {e.receiver for e in trace.events if e.receiver})
    docs = sorted(trace.origins)
    versions = sorted(trace.versions() - set(trace.origins))
    recips = sorted(trace.recipients)
    facts = {k: set() for k in KINDS}
    for e in trace.events:
        if e.type == schema.READ:
            facts["read"].add(((e.actor, e.inputs[0]), e.id in core))
        elif e.type == schema.DELIVER:
            facts["delivered"].add(((e.version, e.recipient), e.id in core))
        elif e.type == schema.GRANT:
            facts["granted"].add(((e.version, e.recipient), e.id in core))
        elif e.type == schema.HANDOFF:
            facts["handed"].add(((e.sender, e.receiver), e.id in core))
    true_sets = {k: {a for a, _ in v} for k, v in facts.items()}
    true_cands = {k: sorted({a for a, c in v if not c}) for k, v in facts.items()}
    rel_true = []
    for x in versions + docs:
        for y in sorted(_descendants(trace, x)):
            rel_true.append((x, y))
    true_sets["related"] = set(rel_true)
    true_cands["related"] = rel_true

    def zone(kind, args):
        arts = [a for a in args if a in closure or a in req.src]
        return "near" if (kind != "handed" and arts) else "other"

    def false_cand(kind):
        for _ in range(200):
            if kind == "read":
                a = (r.choice(agents), r.choice(docs))
            elif kind in ("delivered", "granted"):
                if not versions:
                    return None
                a = (r.choice(versions), r.choice(recips))
            elif kind == "handed":
                a = (r.choice(agents), r.choice(agents))
                if a[0] == a[1]:
                    continue
            else:
                if len(versions) < 2:
                    return None
                a = (r.choice(versions + docs), r.choice(versions))
                if a[0] == a[1]:
                    continue
            if a not in true_sets[kind]:
                return a
        return None

    out, used = [], set()
    for truth, n in ((True, config.PROBES_TRUE), (False, config.PROBES_FALSE)):
        got, rounds = 0, 0
        while got < n and rounds < 50:
            rounds += 1
            for kind in KINDS:
                if got >= n:
                    break
                if truth:
                    cands = [a for a in true_cands[kind] if (kind, a) not in used]
                    if not cands:
                        continue
                    a = r.choice(cands)
                else:
                    a = false_cand(kind)
                    if a is None or (kind, a) in used:
                        continue
                used.add((kind, a))
                out.append(Probe(kind, a, truth, zone(kind, a)))
                got += 1
    return out


def answer(p: Probe, view, trace: schema.Trace) -> str:
    """What the export settles about one probe."""
    if view.whole:
        return YES if p.truth else NO
    by = trace.by_id()
    shown = [by[i] for i in view.events if i in by]
    C = view.complete
    if p.kind == "read":
        g, d = p.args
        if any(e.type == schema.READ and e.actor == g and e.inputs[0] == d for e in shown):
            return YES
        return NO if (("out", d) in C or ("cat", d) in C) else UNKNOWN
    if p.kind == "delivered":
        v, rc = p.args
        if any(e.type == schema.DELIVER and e.version == v and e.recipient == rc for e in shown):
            return YES
        return NO if (("out", v) in C or ("cat", v) in C or ("sink", rc) in C) else UNKNOWN
    if p.kind == "granted":
        v, rc = p.args
        if any(e.type == schema.GRANT and e.version == v and e.recipient == rc for e in shown):
            return YES
        return NO if (("grant", v, rc) in C or ("cat", v) in C) else UNKNOWN
    if p.kind == "handed":
        g, h = p.args
        if any(e.type == schema.HANDOFF and e.sender == g and e.receiver == h for e in shown):
            return YES
        return UNKNOWN
    if p.kind == "related":
        x, y = p.args
        adj, parents = {}, {}
        for e in shown:
            if e.type in (schema.READ, schema.DERIVE):
                for u in e.inputs:
                    adj.setdefault(u, []).append(e.output)
                parents[e.output] = list(e.inputs)
            elif e.type == schema.HANDOFF:
                adj.setdefault(e.transferred, []).append(e.output)
                parents[e.output] = [e.transferred]
        seen, q, closed = {x}, deque([x]), True
        while q:
            a = q.popleft()
            if not (("out", a) in C or ("cat", a) in C):
                closed = False
            for b in adj.get(a, []):
                if b not in seen:
                    seen.add(b); q.append(b)
        if y in seen:
            return YES
        if closed:
            return NO
        # backward: the complete creation chain of y does not contain x
        seen, stack, closed = set(), [y], True
        while stack:
            a = stack.pop()
            if a in seen:
                continue
            seen.add(a)
            if not (("create", a) in C or ("cat", a) in C):
                closed = False
                break
            stack.extend(parents.get(a, []))
        if closed and x not in seen:
            return NO
        return UNKNOWN
    raise ValueError(p.kind)


def score(probes, view, trace) -> dict:
    """delta (Eq. 17) overall and by zone, with every settled answer checked against the truth; plus the share
    a simple guess gets right on the unsettled probes (M5i: true if every named entity appears in the view)."""
    settled, wrong = [], 0
    by_zone = {"near": [0, 0], "other": [0, 0]}
    guess_right = guess_n = 0
    by = trace.by_id()
    seen_entities = set()
    for i in view.events:
        e = by.get(i)
        if e is None:
            continue
        seen_entities |= {e.actor, e.sender, e.receiver, e.issuer, e.output, e.transferred, e.version, e.recipient,
                          *e.inputs}
    for p in probes:
        a = answer(p, view, trace)
        ok = a != UNKNOWN
        if ok and (a == YES) != p.truth:
            wrong += 1
        settled.append(ok)
        by_zone[p.zone][0] += ok
        by_zone[p.zone][1] += 1
        if not ok:
            guess = all(x in seen_entities for x in p.args)
            guess_right += guess == p.truth
            guess_n += 1
    n = len(probes)
    return {"delta": sum(settled) / n if n else float("nan"), "settled": sum(settled), "n": n, "wrong": wrong,
            "delta_near": by_zone["near"][0] / by_zone["near"][1] if by_zone["near"][1] else float("nan"),
            "delta_other": by_zone["other"][0] / by_zone["other"][1] if by_zone["other"][1] else float("nan"),
            "n_near": by_zone["near"][1], "guess_acc_unsettled": guess_right / guess_n if guess_n else float("nan"),
            "n_unsettled": guess_n}
