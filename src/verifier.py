"""Algorithm 3, the auditor's verifier (plan v2, Sections 3.6 and 4.3), and the independent graph checker.

The verifier never imports the oracle (src/policy.py) or the exporter: it recomputes every lookup from the request it
received on its own channel, checks every proof against the signed manifest, and returns violation (with the verified
offending path), clean, or incomplete with a reason. Nothing the exporter asserts is taken on trust; there is no flag
the exporter can set to make the verifier decide.

Methods it verifies: SliceSeal (outgoing lists and grant lists), the complete-excerpt baseline B8 (per-artifact
categories), the backward clean proof A4 (recipient lists and creation lists), and the sealed whole window B5s.
"""
from __future__ import annotations

import hashlib
from collections import deque

import projection as pj
import schema

VIOLATION, CLEAN, INCOMPLETE = "violation", "clean", "incomplete"


class Fail(Exception):
    pass


def _result(outcome, reason="", path=(), delivery=None, source=None, lookups=0):
    return {"outcome": outcome, "reason": reason, "path": list(path), "delivery": delivery, "source": source,
            "lookups": lookups}


def _check_header(X, q, pk):
    M = X.get("manifest")
    if not isinstance(M, dict) or hashlib.sha256(schema.canon(M)).hexdigest() != q["manifest_digest"]:
        raise Fail("manifest does not match the expected snapshot")
    try:
        sig = bytes.fromhex(X.get("signature", ""))
    except ValueError:
        raise Fail("signature unreadable")
    if not pj.verify_signature(pk, schema.canon(M), sig):
        raise Fail("signature")
    if M.get("policy_version") != q["policy_version"] or q["hi"] > M.get("snapshot", -1) or q["lo"] > q["hi"]:
        raise Fail("request outside the manifest's scope or policy")
    return M


def _check_events(X, M):
    """Every disclosed event must be in the signed event tree at its claimed index."""
    rho_e = bytes.fromhex(M["rho_e"])
    n = M["n_events"]
    by_tok, positions = {}, set()
    for k, pe in X.get("events", {}).items():
        idx = int(k)
        proof = [bytes.fromhex(h) for h in X.get("event_proofs", {}).get(k, [])]
        if not pj.verify_inclusion(schema.canon(pe), idx, n, proof, rho_e):
            raise Fail(f"event at index {idx} is not in the signed log")
        if pe["id"] in by_tok or pe["pos"] in positions:
            raise Fail("duplicate event")
        by_tok[pe["id"]] = pe
        positions.add(pe["pos"])
    return by_tok


def _check_lists(X, M, by_tok):
    """Every opened list must be the committed list: its leaf in the commitment tree, its root, its count, unique
    increasing positions, and each entry tied to a disclosed event that really holds that role."""
    rho_c = bytes.fromhex(M["rho_c"])
    nc = M["n_commit"]
    opened = {}
    for L in X.get("lists", []):
        key = tuple(L["k"])
        leaf = schema.canon({"k": list(key), "n": L["n"], "r": L["r"]})
        if not pj.verify_inclusion(leaf, int(L["ci"]), nc, [bytes.fromhex(h) for h in L["proof"]], rho_c):
            raise Fail(f"list {key[0]} is not the committed list")
        entries = L["entries"]
        if len(entries) != L["n"] or pj.list_root(entries).hex() != L["r"]:
            raise Fail(f"list {key[0]} count or root mismatch")
        last = 0
        for e in entries:
            if e["pos"] <= last:
                raise Fail(f"list {key[0]}: repeated or unordered entry")
            last = e["pos"]
            pe = by_tok.get(e["e"])
            if pe is None:
                raise Fail(f"list {key[0]}: entry without its event")
            if pe["pos"] != e["pos"] or pj.event_digest(pe) != e["d"]:
                raise Fail(f"list {key[0]}: entry does not match its event")
            if (key, e["role"]) not in pj.roles_of(pe):
                raise Fail(f"list {key[0]}: event does not hold the claimed role")
        if key in opened:
            raise Fail("list opened twice")
        opened[key] = entries
    return opened


def _eligible_grant(g, version, recipient, before, authorised):
    return (g is not None and g["type"] == schema.GRANT and g["version"] == version and g["recipient"] == recipient
            and g["issuer"] in authorised and g["pos"] < before)


def _step(pe, current):
    """The artifact a path edge leads to, or None if the event does not take `current` as its input."""
    if pe["type"] in (schema.READ, schema.DERIVE) and current in pe["inputs"]:
        return pe["output"]
    if pe["type"] == schema.HANDOFF and pe["transferred"] == current:
        return pe["output"]
    return None


def _verify_violation(X, q, by_tok, opened, grant_key_kind):
    w = X.get("witness") or {}
    src, snk, auth = set(q["src"]), set(q["snk"]), set(q["authorised"])
    current = w.get("source")
    if current not in src:
        raise Fail("witness does not start at a restricted source")
    last_pos, artifacts = 0, [current]
    for t in w.get("path", []):
        pe = by_tok.get(t)
        if pe is None or pe["pos"] > q["hi"] or pe["pos"] <= last_pos:
            raise Fail("witness edge missing or out of order")
        nxt = _step(pe, current)
        if nxt is None:
            raise Fail("witness edges do not connect")
        current, last_pos = nxt, pe["pos"]
        artifacts.append(current)
    d = by_tok.get(w.get("delivery"))
    if (d is None or d["type"] != schema.DELIVER or d["version"] != current or d["recipient"] not in snk
            or not (q["lo"] <= d["pos"] <= q["hi"]) or d["pos"] <= last_pos):
        raise Fail("witness delivery does not match the request")
    if grant_key_kind == "grant":
        key = ("grant", current, d["recipient"])
        if key not in opened:
            raise Fail("grant list for the delivery not opened")
        grants = [by_tok[e["e"]] for e in opened[key]]
    else:                                                     # complete categories: every artifact on the path
        for a in artifacts:
            if ("cat", a) not in opened:
                raise Fail("category of a witness artifact not opened")
        grants = [by_tok[e["e"]] for e in opened[("cat", current)] if e["role"] == "grant"]
    if any(_eligible_grant(g, current, d["recipient"], d["pos"], auth) for g in grants):
        raise Fail("an eligible grant exists for the witness delivery")
    return _result(VIOLATION, path=w.get("path", []), delivery=d["id"], source=w.get("source"), lookups=len(opened))


def _verify_clean_forward(X, q, by_tok, opened, kind):
    src, snk, auth = set(q["src"]), set(q["snk"]), set(q["authorised"])
    cover = X.get("cover", {})
    reached, queue = set(src), deque(sorted(src))
    while queue:
        v = queue.popleft()
        key = (kind, v)
        if key not in opened:
            raise Fail("a reached artifact's list is not opened")
        for e in opened[key]:
            if e["pos"] > q["hi"]:
                continue
            pe = by_tok[e["e"]]
            if e["role"] in ("input", "transfer"):
                if pe["output"] not in reached:
                    reached.add(pe["output"])
                    queue.append(pe["output"])
            elif e["role"] == "deliver" and q["lo"] <= pe["pos"] <= q["hi"] and pe["recipient"] in snk:
                if kind == "out":
                    g = by_tok.get(cover.get(pe["id"]))
                    ok = _eligible_grant(g, v, pe["recipient"], pe["pos"], auth)
                else:
                    ok = any(_eligible_grant(by_tok[x["e"]], v, pe["recipient"], pe["pos"], auth)
                             for x in opened[key] if x["role"] == "grant")
                if not ok:
                    raise Fail("a reached delivery to a forbidden recipient has no eligible grant")
    return _result(CLEAN, lookups=len(opened))


def _verify_clean_backward(X, q, by_tok, opened):
    src, snk, auth = set(q["src"]), set(q["snk"]), set(q["authorised"])
    cover = X.get("cover", {})
    for r in sorted(snk):
        key = ("sink", r)
        if key not in opened:
            raise Fail("a forbidden recipient's delivery list is not opened")
        for e in opened[key]:
            pe = by_tok[e["e"]]
            if not (q["lo"] <= pe["pos"] <= q["hi"]):
                continue
            if _eligible_grant(by_tok.get(cover.get(pe["id"])), pe["version"], r, pe["pos"], auth):
                continue
            stack, seen = [pe["version"]], set()
            while stack:
                a = stack.pop()
                if a in seen:
                    continue
                seen.add(a)
                ck = ("create", a)
                if ck not in opened:
                    raise Fail("an ancestor's creation list is not opened")
                if not opened[ck]:
                    if a in src:
                        raise Fail("an uncovered delivery descends from a restricted source")
                    continue
                c = by_tok[opened[ck][0]["e"]]
                stack.extend(c["inputs"] if c["type"] in (schema.READ, schema.DERIVE) else [c["transferred"]])
    return _result(CLEAN, lookups=len(opened))


def verify(X: dict, q: dict, pk: bytes) -> dict:
    """Ver(X, q, pk) of Eq. 12; never raises, every failure is an incomplete outcome with its reason."""
    try:
        M = _check_header(X, q, pk)
        method = X.get("method", "sliceseal")
        if method == "b5s":
            return _verify_whole(X, q, M)
        by_tok = _check_events(X, M)
        opened = _check_lists(X, M, by_tok)
        mode = X.get("mode")
        if mode == VIOLATION:
            return _verify_violation(X, q, by_tok, opened, "cat" if method == "b8" else "grant")
        if mode == CLEAN:
            if method == "b8":
                return _verify_clean_forward(X, q, by_tok, opened, "cat")
            if method == "a4":
                return _verify_clean_backward(X, q, by_tok, opened)
            return _verify_clean_forward(X, q, by_tok, opened, "out")
        raise Fail("no mode")
    except Fail as f:
        return _result(INCOMPLETE, reason=str(f))
    except (KeyError, TypeError, ValueError, AttributeError, IndexError) as f:
        return _result(INCOMPLETE, reason=f"malformed export ({type(f).__name__})")


# ---------- the sealed whole window (B5s) and the independent graph checker ----------
def _verify_whole(X, q, M):
    events = X.get("all_events", [])
    tree = pj.MerkleTree([schema.canon(pe) for pe in events])
    if len(events) != M["n_events"] or tree.root.hex() != M["rho_e"]:
        raise Fail("the window does not reproduce the signed root and count")
    return graph_verdict(events, q)


def graph_verdict(events, q) -> dict:
    """An independent implementation of the pilot policy over a list of event dictionaries (used for the
    whole-window baselines); it shares no code with src/policy.py."""
    src, snk, auth = set(q["src"]), set(q["snk"]), set(q["authorised"])
    parent = {s: None for s in src}
    order = sorted(events, key=lambda pe: pe["pos"])
    changed = True
    while changed:                                  # fixed point; events are few
        changed = False
        for pe in order:
            if pe["pos"] > q["hi"]:
                continue
            if pe["type"] in (schema.READ, schema.DERIVE):
                for u in pe["inputs"]:
                    if u in parent and pe["output"] not in parent:
                        parent[pe["output"]] = (u, pe["id"]); changed = True
            elif pe["type"] == schema.HANDOFF and pe["transferred"] in parent and pe["output"] not in parent:
                parent[pe["output"]] = (pe["transferred"], pe["id"]); changed = True
    grants = [pe for pe in order if pe["type"] == schema.GRANT]
    for pe in order:
        if pe["type"] != schema.DELIVER or not (q["lo"] <= pe["pos"] <= q["hi"]):
            continue
        if pe["version"] in parent and pe["recipient"] in snk:
            if not any(_eligible_grant(g, pe["version"], pe["recipient"], pe["pos"], auth) for g in grants):
                path, v = [], pe["version"]
                while parent[v] is not None:
                    u, eid = parent[v]
                    path.append(eid); v = u
                return _result(VIOLATION, path=list(reversed(path)), delivery=pe["id"], source=v)
    return _result(CLEAN)
