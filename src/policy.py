"""The pilot policy and the independent full-history oracle (plan v2, Section 3.5, Eqs. 8 to 11).

This module decides ground truth from the complete trace. It shares no code with the exporter or the verifier
(notebook 02), so that an agreement between the two is evidence and not a tautology.

Pilot policy: the window [lo, hi] filters deliveries; dependencies and grants are followed through the whole
history up to hi, including events before lo; a restricted source reaches itself; a grant covers one exact
version and one recipient and is eligible for a delivery at position p if an authorised issuer recorded it at a
position earlier than p; grants are reusable; expiry and revocation are excluded.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import config
import schema

VIOLATION, CLEAN = "violation", "clean"


@dataclass(frozen=True)
class Request:
    """Eq. 8 without the manifest digest, which notebook 02 adds when the signed projection exists."""
    src: frozenset
    snk: frozenset
    lo: int
    hi: int
    policy_version: str = config.POLICY_VERSION
    authorised: tuple = config.AUTHORISED_ISSUERS
    expected_manifest: str | None = None


@dataclass(frozen=True)
class Witness:
    """One offending delivery with a shortest path from a source: (u, w, event_id) edges, then the delivery id."""
    source: str
    path: tuple
    delivery: str


@dataclass(frozen=True)
class Verdict:
    status: str
    witnesses: tuple          # every offending delivery, each with one shortest path

    def first(self):
        return self.witnesses[0] if self.witnesses else None


def reach(trace: schema.Trace, src, hi: int, dropped_edges=()) -> dict:
    """Eq. 9: forward closure over edges whose event sits at or before hi. Returns version -> (parent, event_id)
    of a shortest path, with sources mapped to None."""
    drop = set(dropped_edges)
    adj = {}
    for u, w, eid in schema.edges(trace):
        if eid in drop:
            continue
        pos = trace.by_id()[eid].pos
        if pos <= hi:
            adj.setdefault(u, []).append((w, eid))
    parent = {s: None for s in src}
    queue = deque(src)
    while queue:
        u = queue.popleft()
        for w, eid in adj.get(u, []):
            if w not in parent:
                parent[w] = (u, eid)
                queue.append(w)
    return parent


def eligible(trace: schema.Trace, version: str, recipient: str, pos: int, authorised) -> str | None:
    """Eq. 10: the id of an eligible grant, or None."""
    for g in trace.events:
        if (g.type == schema.GRANT and g.version == version and g.recipient == recipient
                and g.issuer in authorised and g.pos < pos):
            return g.id
    return None


def _path(parent: dict, version: str) -> tuple:
    out = []
    v = version
    while parent[v] is not None:
        u, eid = parent[v]
        out.append((u, v, eid))
        v = u
    return tuple(reversed(out)), v


def verdict(trace: schema.Trace, req: Request, dropped_edges=()) -> Verdict:
    """Eq. 11 on the full history."""
    parent = reach(trace, req.src, req.hi, dropped_edges)
    found = []
    for e in trace.events:
        if e.type != schema.DELIVER or not (req.lo <= e.pos <= req.hi):
            continue
        if e.version in parent and e.recipient in req.snk \
                and eligible(trace, e.version, e.recipient, e.pos, req.authorised) is None:
            path, source = _path(parent, e.version)
            found.append(Witness(source, path, e.id))
    return Verdict(VIOLATION if found else CLEAN, tuple(found))


def covered_deliveries(trace: schema.Trace, req: Request) -> list:
    """Deliveries of reached versions to sinks inside the window that an eligible grant covers (clean proofs
    must show these together with their grant)."""
    parent = reach(trace, req.src, req.hi)
    out = []
    for e in trace.events:
        if e.type == schema.DELIVER and req.lo <= e.pos <= req.hi and e.version in parent and e.recipient in req.snk:
            g = eligible(trace, e.version, e.recipient, e.pos, req.authorised)
            if g is not None:
                out.append((e.id, g))
    return out


def decisive_edges(trace: schema.Trace, req: Request) -> frozenset:
    """Edges (event ids) whose single removal flips a violation to clean. Empty when the verdict is clean or when
    two independent offending paths exist (plan v2, M3: localisation then scores the returned witness path)."""
    base = verdict(trace, req)
    if base.status != VIOLATION:
        return frozenset()
    candidates = {eid for w in base.witnesses for (_, _, eid) in w.path}
    return frozenset(eid for eid in candidates if verdict(trace, req, dropped_edges=(eid,)).status == CLEAN)


def request_for(trace: schema.Trace, lo: int, hi: int, label: str = "restricted") -> Request:
    return Request(src=trace.sources(label), snk=trace.sinks(), lo=lo, hi=hi)
