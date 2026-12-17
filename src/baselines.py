"""Export styles B1 to B8, the ablations A1 to A4 and their checkers (plan v2, Section 6).

Each method produces, for one trace and one request, a decision (violation, clean, or unknown/incomplete), an
optional witness path, and a view: which real events the auditor sees and which complete lists it holds. The views
feed the disclosure probes (src/probes.py) and the linkage attacker (src/attacker.py).

B1 full log with real names; B2 typed placeholders; B3 a fresh token per mention; B3n numbered placeholders stable
within one trace; B4 one global pseudonym key; B5 incident tokens over the whole window; B5s B5 with the signed
projection (whole-root check); B7 an answer-only oracle; B7w a harness-signed verdict with its witness path; B8
complete per-artifact signed excerpts; A1 inclusion proofs without coverage (sound and naive readings); A2 SliceSeal
with global tokens; A4 the backward clean proof. B6 (LLM ledgers) runs in notebook 07.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import exporter as ex
import policy
import probes
import projection as pj
import schema
import verifier as vf

UNKNOWN = "unknown"
WHOLE_WINDOW = ("B1", "B3n", "B4", "B5", "B5s")
METHODS = ("B1", "B2", "B2c", "B2p", "B3", "B3n", "B4", "B5", "B5s", "B7", "B7w", "B8", "A1s", "A1n", "A2", "A4",
           "SliceSeal-F", "SliceSeal-M")
SIGNED_METHODS = {"SliceSeal-F": "sliceseal", "SliceSeal-M": "sliceseal_min", "A2": "sliceseal_min", "B8": "b8",
                  "A4": "a4", "B5s": "b5s"}
COLLAPSED = {"B3": "B2", "B3n": "B5"}            # same decisions and same view information (plan v2, Section 6)


View = probes.View


@dataclass
class Result:
    method: str
    decision: str
    path: list = field(default_factory=list)          # real event ids of the witness path
    delivery: str | None = None
    view: View = field(default_factory=View)
    bytes: int = 0
    proof_bytes: int = 0
    lookups: int = 0
    seconds: float = 0.0


def b2_checker(trace: schema.Trace, lo: int, hi: int) -> str:
    """Sound reading of a placeholder view: clean only when no delivery to an external recipient falls in the
    window; otherwise the view cannot settle the question (identity links are gone)."""
    for e in trace.events:
        if e.type == schema.DELIVER and lo <= e.pos <= hi and trace.recipients.get(e.recipient) == "external":
            return UNKNOWN
    return policy.CLEAN


def _real_path(proj, tok_path):
    rev = proj.tok.rev
    return [rev[t][1] for t in tok_path]


def _whole_view(trace, kind="real", proj=None, key_tokens=None):
    v = View(events={e.id for e in trace.events}, whole=True)
    if proj is not None:
        v.tokens = {k: t for k, t in proj.tok.fwd.items() if k[0] != "event"}
    elif kind == "real":
        v.tokens = {}
        for e in trace.events:
            for k in _entities(e):
                v.tokens[k] = k[1]
    return v


def _entities(e: schema.Event):
    out = [("agent", e.actor)]
    for f in ("sender", "receiver", "issuer"):
        if getattr(e, f):
            out.append(("agent", getattr(e, f)))
    for f in ("output", "transferred", "version"):
        if getattr(e, f):
            out.append(("artifact", getattr(e, f)))
    out += [("artifact", u) for u in e.inputs]
    if e.recipient:
        out.append(("recipient", e.recipient))
    return out


def numbered_tokens(trace: schema.Trace) -> dict:
    """B3n: DOC-1, AGENT-1, RECIPIENT-1 in order of first appearance within the trace."""
    count, toks = {}, {}
    for e in trace.events:
        for k in _entities(e):
            if k not in toks:
                count[k[0]] = count.get(k[0], 0) + 1
                toks[k] = f"{k[0].upper()}-{count[k[0]]}"
    return toks


def _signed_view(proj, X):
    toks = {}
    rev = proj.tok.rev
    for pe in (X.get("events", {}) or {}).values():
        for f in ("actor", "sender", "receiver", "issuer", "output", "transferred", "version", "recipient"):
            t = pe.get(f)
            if t:
                toks[rev[t]] = t
        for t in pe.get("inputs", []):
            toks[rev[t]] = t
    return View(events=ex.disclosed_real_ids(proj, X), complete=ex.complete_keys(proj, X), tokens=toks)


def run(method: str, trace: schema.Trace, req: policy.Request, harness: pj.Harness, proj=None, proj_global=None,
        q=None) -> Result:
    """One honest export and its decision. proj: the incident projection (made once); proj_global: the same history
    projected under the global key (B4, A2)."""
    if method in SIGNED_METHODS:
        P = proj_global if method == "A2" else proj
        Q = pj.token_request(P, req) if method == "A2" else q
        m = SIGNED_METHODS[method]
        t0 = time.perf_counter()
        X = ex.export(P, Q, m)
        r = vf.verify(X, Q, harness.pk)
        secs = time.perf_counter() - t0
        sz = ex.export_bytes(X)
        if method == "B5s":
            view = _whole_view(trace, proj=P)
            path = _real_path(P, r["path"]) if r["outcome"] == policy.VIOLATION else []
        else:
            view = _signed_view(P, X)
            path = _real_path(P, r["path"]) if r["outcome"] == policy.VIOLATION else []
        dec = r["outcome"]
        return Result(method, dec, path, P.tok.rev[r["delivery"]][1] if r.get("delivery") else None, view,
                      sz["bytes"], sz["proof_bytes"], r.get("lookups", 0), secs)
    v = policy.verdict(trace, req)
    w = v.first()
    wpath = [eid for (_, _, eid) in w.path] if w else []
    if method in ("B1", "B3n", "B4", "B5"):
        if method == "B1":
            view = _whole_view(trace, "real")
        elif method == "B3n":
            view = View(events={e.id for e in trace.events}, whole=True, tokens=numbered_tokens(trace))
        elif method == "B4":
            view = _whole_view(trace, proj=proj_global)
        else:
            view = _whole_view(trace, proj=proj)
        nbytes = sum(len(schema.canon(schema.audit_view(e))) for e in trace.events if e.pos <= req.hi)
        return Result(method, v.status, wpath if v.status == policy.VIOLATION else [],
                      w.delivery if w else None, view, nbytes)
    if method in ("B2", "B3", "B2c", "B2p"):
        d = b2_checker(trace, req.lo, req.hi)
        if method == "B2c" and d == UNKNOWN:
            d = policy.VIOLATION
        if method == "B2p" and d == UNKNOWN:
            d = policy.CLEAN
        return Result(method, d, view=View())
    if method == "B7":
        return Result(method, v.status, view=View(), bytes=64)
    if method == "B7w":
        ev = set(wpath) | ({w.delivery} if w else set())
        view = View(events=ev, tokens={k: t for k, t in proj.tok.fwd.items()
                                       if k[0] != "event" and any(k in _entities(e) for e in trace.events if e.id in ev)})
        return Result(method, v.status, wpath if w else [], w.delivery if w else None, view, bytes=64 + 200 * len(ev))
    if method in ("A1s", "A1n"):
        if method == "A1s":                     # inclusion only: no list openings, nothing is certifiable
            return Result(method, UNKNOWN, view=View())
        ev = set(wpath) | ({w.delivery} if w else set())
        return Result(method, v.status, wpath if w else [], w.delivery if w else None, View(events=ev))
    raise ValueError(method)


def run_all(trace: schema.Trace, req: policy.Request, harness: pj.Harness, methods=METHODS) -> dict:
    t0 = time.perf_counter()
    proj = pj.project(harness, trace, snapshot=req.hi)
    t_proj = time.perf_counter() - t0
    proj_global = pj.project(harness, trace, snapshot=req.hi, key=harness.global_key())
    q = pj.token_request(proj, req)
    out = {m: run(m, trace, req, harness, proj, proj_global, q) for m in methods}
    out["_projection_seconds"] = t_proj
    out["_proj"] = proj
    return out
