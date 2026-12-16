"""Algorithm 2, the exporter (plan v2, Section 4.2), for SliceSeal and for the signed comparisons that share the same
projection: complete per-artifact excerpts (B8), the backward clean proof (A4) and the sealed whole window (B5s).

The honest exporter decides the mode with the oracle on the projection and then attaches exactly the evidence the
verifier asks for: in violation mode one shortest offending path, its delivery and the complete grant list for that
delivery; in clean mode the complete outgoing list of every artifact reached from the sources, and one eligible grant
for each reached delivery to a forbidden recipient inside the window.
"""
from __future__ import annotations

from collections import deque

import policy
import projection as pj
import schema

VIOLATION, CLEAN = policy.VIOLATION, policy.CLEAN


class Builder:
    """Collects disclosed events and opened lists with their proofs from a projection (or from tampered material
    that carries the same interface)."""

    def __init__(self, proj):
        self.proj = proj
        self.events, self.proofs, self.lists, self._opened = {}, {}, [], set()

    def event(self, token):
        i = self.proj.index_of[token]
        if str(i) not in self.events:
            self.events[str(i)] = self.proj.events[i]
            self.proofs[str(i)] = [h.hex() for h in self.proj.tree.path(i)]
        return self.proj.events[i]

    def open(self, key):
        key = tuple(key)
        if key in self._opened:
            return self.proj.lists[key]
        self._opened.add(key)
        entries = self.proj.lists[key]
        ci = self.proj.commit_index[key]
        leaf = self.proj.commit_leaf(key)
        self.lists.append({"k": list(key), "n": leaf["n"], "r": leaf["r"], "ci": ci,
                           "proof": [h.hex() for h in self.proj.commit_tree.path(ci)], "entries": [dict(e) for e in entries]})
        for e in entries:
            self.event(e["e"])
        return entries

    def export(self, method, mode, **extra):
        X = {"method": method, "mode": mode, "manifest": self.proj.manifest, "signature": self.proj.signature.hex(),
             "events": self.events, "event_proofs": self.proofs, "lists": self.lists}
        X.update(extra)
        return X


def request_tokens(q):
    return policy.Request(src=frozenset(q["src"]), snk=frozenset(q["snk"]), lo=q["lo"], hi=q["hi"],
                          authorised=tuple(q["authorised"]))


def oracle_on(proj, q, events=None):
    evs = events if events is not None else getattr(proj, "material_events", proj.events)
    return policy.verdict(pj.decoded_trace(proj, evs), request_tokens(q))


def _violation(b, proj, q, witness, method):
    for (_, _, eid) in witness.path:
        b.event(eid)
    d = b.event(witness.delivery)
    v = d["version"]
    if method == "b8":
        artifacts = [witness.source] + [w for (_, w, _) in witness.path]
        for a in artifacts:
            b.open(("cat", a))
    else:
        b.open(("grant", v, d["recipient"]))
    return b.export(method, VIOLATION, witness={"source": witness.source,
                                                 "path": [eid for (_, _, eid) in witness.path],
                                                 "delivery": witness.delivery})


def _eligible_grant_token(proj, version, recipient, before, authorised):
    for e in proj.lists.get(("grant", version, recipient), []):
        g = proj.events[proj.index_of[e["e"]]]
        if g["issuer"] in authorised and g["pos"] < before:
            return g["id"]
    return None


def _clean_forward(b, proj, q, method):
    kind = "cat" if method == "b8" else "out"
    snk, auth = set(q["snk"]), set(q["authorised"])
    reached, queue, cover = set(q["src"]), deque(sorted(q["src"])), {}
    while queue:
        v = queue.popleft()
        for e in b.open((kind, v)):
            if e["pos"] > q["hi"]:
                continue
            pe = proj.events[proj.index_of[e["e"]]]
            if e["role"] in ("input", "transfer") and pe["output"] not in reached:
                reached.add(pe["output"]); queue.append(pe["output"])
            elif e["role"] == "deliver" and q["lo"] <= pe["pos"] <= q["hi"] and pe["recipient"] in snk and kind == "out":
                g = _eligible_grant_token(proj, v, pe["recipient"], pe["pos"], auth)
                if g is not None:
                    b.event(g); cover[pe["id"]] = g
    return b.export(method, CLEAN, cover=cover)


def _clean_backward(b, proj, q):
    snk, auth = set(q["snk"]), set(q["authorised"])
    cover = {}
    for r in sorted(snk):
        for e in b.open(("sink", r)):
            pe = proj.events[proj.index_of[e["e"]]]
            if not (q["lo"] <= pe["pos"] <= q["hi"]):
                continue
            g = _eligible_grant_token(proj, pe["version"], r, pe["pos"], auth)
            if g is not None:
                b.event(g); cover[pe["id"]] = g
                continue
            stack, seen = [pe["version"]], set()
            while stack:
                a = stack.pop()
                if a in seen:
                    continue
                seen.add(a)
                ent = b.open(("create", a))
                if ent:
                    c = proj.events[proj.index_of[ent[0]["e"]]]
                    stack.extend(c["inputs"] if c["type"] in (schema.READ, schema.DERIVE) else [c["transferred"]])
    return b.export("a4", CLEAN, cover=cover)


def export(proj, q, method: str = "sliceseal", mode: str | None = None) -> dict:
    """The honest export for one request. method: sliceseal (forward clean proof), sliceseal_min (the forward and
    the backward clean proofs are both built and the one that shows fewer events is sent; the violation proof is
    the same), b8 (complete categories), a4 (backward clean proof, forward violation proof), b5s (the sealed whole
    window)."""
    if method == "sliceseal_min":
        X = export(proj, q, "sliceseal", mode)
        if X.get("mode") != CLEAN:
            return X
        Xb = export(proj, q, "a4", mode)
        return Xb if len(Xb.get("events", {})) < len(X.get("events", {})) else X
    if method == "b5s":
        return {"method": "b5s", "manifest": proj.manifest, "signature": proj.signature.hex(),
                "all_events": list(getattr(proj, "material_events", proj.events))}
    v = oracle_on(proj, q)
    mode = mode or v.status
    b = Builder(proj)
    if mode == VIOLATION:
        w = v.first()
        if w is None:
            return b.export(method, VIOLATION, witness={})
        return _violation(b, proj, q, w, method)
    if method == "a4":
        return _clean_backward(b, proj, q)
    return _clean_forward(b, proj, q, method)


def disclosed_real_ids(proj, X) -> set:
    """The harness's record of which real events an export discloses (evaluation only)."""
    if X.get("method") == "b5s":
        return set(proj.real_ids)
    return {proj.real_ids[int(k)] for k in X.get("events", {})}


def complete_keys(proj, X) -> set:
    """Opened lists, keyed by real identifiers (evaluation only): ('out', artifact), ('grant', artifact, recipient),
    ('create', artifact), ('sink', recipient), ('cat', artifact)."""
    rev = proj.tok.rev
    out = set()
    for L in X.get("lists", []):
        k = L["k"]
        real = [k[0]] + [rev[t][1] for t in k[1:]]
        out.add(tuple(real))
    return out


def export_bytes(X) -> dict:
    total = len(schema.canon(X))
    proofs = sum(len(h) // 2 for p in X.get("event_proofs", {}).values() for h in p) + \
        sum(len(h) // 2 for L in X.get("lists", []) for h in L.get("proof", []))
    return {"bytes": total, "proof_bytes": proofs}
