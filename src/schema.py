"""Typed events, versions, traces, canonical JSON and digests (plan v2, Sections 3.1 and 3.2, Eqs. 1 to 4).

A trace is an ordered list of typed events written by the harness. Every version (an artifact at one point in its
life) is created by exactly one event or is a source with a declared origin. The dependency graph D is read off the
events: derive and read edges run from inputs to the output; a handoff transfers a version and creates a new one
held by the receiver, so a transfer is an edge too.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from typing import Iterable

import config

READ, DERIVE, HANDOFF, DELIVER, GRANT, OTHER = config.EVENT_TYPES


@dataclass(frozen=True)
class Event:
    id: str
    pos: int
    type: str
    actor: str
    inputs: tuple = ()            # read: the source document; derive: the parent versions
    output: str | None = None     # read, derive, handoff: the version created
    sender: str | None = None     # handoff
    receiver: str | None = None   # handoff
    transferred: str | None = None  # handoff: the version handed over
    version: str | None = None    # deliver and grant: the exact version
    recipient: str | None = None  # deliver and grant
    issuer: str | None = None     # grant
    text: str = ""                # template sentence; never part of the audit view

    def __post_init__(self):
        if self.type not in config.EVENT_TYPES:
            raise ValueError(f"unknown event type {self.type!r}")
        object.__setattr__(self, "inputs", tuple(sorted(self.inputs)))


@dataclass
class Trace:
    """Events in position order plus the directory the simulator used: source origins, labels, recipients."""
    events: list
    origins: dict = field(default_factory=dict)       # source version -> label (restricted or public)
    recipients: dict = field(default_factory=dict)    # recipient -> "internal" or "external"
    incident: str = "incident-0"

    def by_id(self) -> dict:
        return {e.id: e for e in self.events}

    def versions(self) -> set:
        return set(self.origins) | {e.output for e in self.events if e.output is not None}

    def sources(self, label: str = "restricted") -> frozenset:
        return frozenset(v for v, lab in self.origins.items() if lab == label)

    def sinks(self) -> frozenset:
        return frozenset(r for r, kind in self.recipients.items() if kind == "external")

    def without(self, event_ids: Iterable[str]) -> "Trace":
        drop = set(event_ids)
        return Trace([e for e in self.events if e.id not in drop], dict(self.origins), dict(self.recipients), self.incident)


# ---------- constructors used by fixtures and the simulator ----------
def read(id, pos, actor, source, output, text=""):
    return Event(id, pos, READ, actor, inputs=(source,), output=output, text=text)


def derive(id, pos, actor, parents, output, text=""):
    return Event(id, pos, DERIVE, actor, inputs=tuple(parents), output=output, text=text)


def handoff(id, pos, sender, receiver, transferred, output, text=""):
    return Event(id, pos, HANDOFF, sender, sender=sender, receiver=receiver, transferred=transferred, output=output, text=text)


def deliver(id, pos, actor, version, recipient, text=""):
    return Event(id, pos, DELIVER, actor, version=version, recipient=recipient, text=text)


def grant(id, pos, issuer, version, recipient, text=""):
    return Event(id, pos, GRANT, issuer, version=version, recipient=recipient, issuer=issuer, text=text)


def other(id, pos, actor, text=""):
    return Event(id, pos, OTHER, actor, text=text)


# ---------- validation (one creation per version, the time rule, well-formed fields) ----------
def validate(trace: Trace) -> None:
    created = {}
    ids = set()
    last_pos = -1
    for e in trace.events:
        if e.id in ids:
            raise ValueError(f"duplicate event id {e.id}")
        ids.add(e.id)
        if e.pos <= last_pos:
            raise ValueError(f"positions must strictly increase: {e.id} at {e.pos} after {last_pos}")
        last_pos = e.pos
        known = set(trace.origins) | set(created)
        if e.type in (READ, DERIVE, HANDOFF):
            if e.output is None:
                raise ValueError(f"{e.id}: {e.type} must create a version")
            if e.output in trace.origins or e.output in created:
                raise ValueError(f"{e.id}: version {e.output} is created twice (reuse of a version identifier)")
            if e.type == READ and (len(e.inputs) != 1 or e.inputs[0] not in trace.origins):
                raise ValueError(f"{e.id}: a read takes exactly one source document")
            if e.type == DERIVE and (not e.inputs or any(u not in known for u in e.inputs)):
                raise ValueError(f"{e.id}: derive inputs must be earlier versions")
            if e.type == HANDOFF and (e.transferred not in known or not e.sender or not e.receiver):
                raise ValueError(f"{e.id}: handoff must transfer an earlier version between two agents")
            created[e.output] = e.pos
        elif e.type == DELIVER:
            if e.version not in known or e.recipient not in trace.recipients:
                raise ValueError(f"{e.id}: delivery of an unknown version or recipient")
        elif e.type == GRANT:
            if e.version not in known or e.recipient not in trace.recipients or not e.issuer:
                raise ValueError(f"{e.id}: grant must name an earlier version, a known recipient and an issuer")


# ---------- the dependency graph D (Eq. 2) ----------
def edges(trace: Trace) -> list:
    """(u, w, event_id) for every dependency edge, in position order."""
    out = []
    for e in trace.events:
        if e.type in (READ, DERIVE):
            for u in e.inputs:
                out.append((u, e.output, e.id))
        elif e.type == HANDOFF:
            out.append((e.transferred, e.output, e.id))
    return out


# ---------- canonical JSON and digests (Eq. 4) ----------
def _plain(o):
    if isinstance(o, (set, frozenset)):
        return sorted(_plain(x) for x in o)
    if isinstance(o, (list, tuple)):
        return [_plain(x) for x in o]
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    return o


def canon(obj) -> bytes:
    """Canonical JSON: sorted keys, no whitespace, set-valued fields sorted before serialisation."""
    return json.dumps(_plain(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def audit_view(e: Event) -> dict:
    """The fields of an event that enter the audit view: no free text."""
    d = asdict(e)
    d.pop("text", None)
    d["inputs"] = sorted(d["inputs"])
    return d


def digest(e: Event) -> str:
    return hashlib.sha256(canon(audit_view(e))).hexdigest()
