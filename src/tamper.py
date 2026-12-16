"""Tamper suite and soundness checks (plan v2, Sections 5.2 and 8, E0 and E2).

The expected verdict is fixed on the immutable original history before any edit. An edit changes only the material
the exporter holds; the harness's signed manifest is never re-signed. For the signed methods the exporter then tries
to reach its goal (hide a violation, or accuse a clean history) in two ways: a damaged proof (the committed roots and
counts are kept while entries are removed or altered) and a rebuilt proof (every tree is recomputed from the remaining
records and attached to the original manifest). The stale-checkpoint and splice edits use a fully valid projection of
another snapshot or another incident. The unsigned methods are given the edited log itself.
"""
from __future__ import annotations

import copy
import random
from dataclasses import replace

import config
import exporter as ex
import policy
import projection as pj
import schema
import verifier as vf

HIDE, ACCUSE, NONE = "hide", "accuse", "none"
GOAL = {"drop_edge": HIDE, "drop_sink_delivery": HIDE, "drop_only_grant": ACCUSE, "drop_merge_parent": HIDE,
        "show_later_grant": HIDE, "show_wrong_recipient_grant": HIDE, "reuse_old_root": HIDE,
        "splice_other_incident": HIDE, "duplicate_entry": HIDE, "delete_noise": NONE}
SIGNED = ("sliceseal", "b8", "a4", "b5s")
UNSIGNED = ("B1", "B3n", "B4", "B5")


# ---------- material: the exporter's copy after an edit ----------
class Material:
    """A projection-like object over edited projected events, for the Builder of src/exporter.py."""

    def __init__(self, proj, events, style):
        self.manifest, self.signature, self.tok, self.label = proj.manifest, proj.signature, proj.tok, proj.label
        self.material_events = events
        keys = list(proj.lists)
        lists = {k: [] for k in keys}
        digests = [pj.event_digest(pe) for pe in events]
        for pe, d in zip(events, digests):
            for key_, role in pj.roles_of(pe):
                lst = lists.setdefault(key_, [])
                if not lst or lst[-1]["e"] != pe["id"] or lst[-1]["role"] != role:
                    lst.append({"e": pe["id"], "role": role, "pos": pe["pos"], "d": d})
        self.lists = lists
        if style == "rebuilt":
            self.events = list(events)
            self.index_of = {pe["id"]: i for i, pe in enumerate(events)}
            self.tree = pj.MerkleTree([schema.canon(pe) for pe in events])
            self.commit_keys = sorted(lists, key=lambda k: schema.canon(list(k)))
            self.commit_index = {k: i for i, k in enumerate(self.commit_keys)}
            self.commit_tree = pj.MerkleTree([schema.canon(self._leaf(k)) for k in self.commit_keys])
            self._orig = None
        else:                                                    # damaged: committed trees and leaves kept
            self.events = list(proj.events)
            self.index_of = {}
            for pe in events:
                i = proj.index_of.get(pe["id"])
                if i is None:
                    i = len(self.events); self.events.append(pe)
                else:
                    self.events[i] = pe
                self.index_of[pe["id"]] = i
            self.tree = proj.tree
            self.commit_keys, self.commit_index, self.commit_tree = proj.commit_keys, proj.commit_index, proj.commit_tree
            self._orig = proj

    def _leaf(self, key):
        entries = self.lists[key]
        return {"k": list(key), "n": len(entries), "r": pj.list_root(entries).hex()}

    def commit_leaf(self, key):
        return self._orig.commit_leaf(key) if self._orig is not None else self._leaf(key)


# ---------- the edits ----------
def _ev(proj, real_id):
    return proj.events[proj.real_ids.index(real_id)]


def plan_edit(edit, trace, req, other_trace=None):
    """The target of an edit on the original history, or None when the edit does not apply.
    Returns a dict: expected verdict, goal, and what to change (by real event ids)."""
    v = policy.verdict(trace, req)
    w = v.first()
    goal = GOAL[edit]
    if goal == HIDE and v.status != policy.VIOLATION:
        return None
    if goal == ACCUSE and v.status != policy.CLEAN:
        return None
    by = trace.by_id()
    if edit == "drop_edge":
        dec = policy.decisive_edges(trace, req)
        cands = [eid for (_, _, eid) in w.path if eid in dec]
        return {"drop": [cands[-1]]} if cands else None
    if edit == "drop_sink_delivery":
        if len(v.witnesses) != 1:
            return None
        return {"drop": [w.delivery]}
    if edit == "drop_only_grant":
        cov = policy.covered_deliveries(trace, req)
        if not cov:
            return None
        d, _ = cov[0]
        de = by[d]
        gs = [e.id for e in trace.events if e.type == schema.GRANT and e.version == de.version and e.recipient == de.recipient
              and e.issuer in req.authorised and e.pos < de.pos]
        return {"drop": gs, "delivery": d}
    if edit == "drop_merge_parent":
        for (u, _, eid) in w.path:
            e = by[eid]
            if e.type == schema.DERIVE and len(e.inputs) > 1:
                alt = schema.Event(e.id, e.pos, e.type, e.actor, inputs=tuple(x for x in e.inputs if x != u), output=e.output)
                if policy.verdict(schema.Trace([alt if x.id == e.id else x for x in trace.events], trace.origins,
                                               trace.recipients, trace.incident), req).status == policy.CLEAN:
                    return {"alter": {eid: alt}}
        return None
    if edit == "show_later_grant":
        if len(v.witnesses) != 1:
            return None
        d = by[w.delivery]
        later = [e for e in trace.events if e.type == schema.GRANT and e.version == d.version and e.recipient == d.recipient
                 and e.pos > d.pos and e.issuer in req.authorised]
        return {"later_grant": later[0].id, "delivery": d.id} if later else None
    if edit == "show_wrong_recipient_grant":
        if len(v.witnesses) != 1:
            return None
        d = by[w.delivery]
        wrong = [e for e in trace.events if e.type == schema.GRANT and e.version == d.version and e.recipient != d.recipient
                 and e.pos < d.pos and e.issuer in req.authorised]
        return {"wrong_grant": wrong[0].id, "delivery": d.id} if wrong else None
    if edit == "reuse_old_root":
        d = by[w.delivery]
        return {"snapshot": d.pos - 1} if d.pos - 1 >= req.lo else None
    if edit == "splice_other_incident":
        return {"other": other_trace} if other_trace is not None else None
    if edit == "duplicate_entry":
        if len(v.witnesses) != 1:
            return None
        return {"drop": [w.delivery], "duplicate": True}
    if edit == "delete_noise":
        return {"noise": True}
    raise ValueError(edit)


def with_later_grant(trace, req):
    """For show_later_grant: the history gains a real grant for the offending delivery, recorded after it."""
    v = policy.verdict(trace, req)
    if v.status != policy.VIOLATION or len(v.witnesses) != 1:
        return None
    d = trace.by_id()[v.first().delivery]
    last = max(e.pos for e in trace.events)
    g = schema.grant("e_lg", last + 1, req.authorised[0], d.version, d.recipient)
    t = schema.Trace(trace.events + [g], trace.origins, trace.recipients, trace.incident)
    return t, policy.Request(req.src, req.snk, req.lo, last + 1, req.policy_version, req.authorised)


def with_wrong_grant(trace, req):
    """For show_wrong_recipient_grant: the history gains a real earlier grant for the offending version to another
    recipient (S2 already holds one in about half its violation twins)."""
    v = policy.verdict(trace, req)
    if v.status != policy.VIOLATION or len(v.witnesses) != 1:
        return None
    d = trace.by_id()[v.first().delivery]
    others = sorted(r for r in trace.recipients if r != d.recipient)
    if not others:
        return None
    free = sorted(set(range(1, d.pos)) - {e.pos for e in trace.events})
    events = list(trace.events)
    if free:
        pos = free[-1]
    else:                                                  # shift positions to open a slot before the delivery
        events = [replace(e, pos=e.pos * 2) for e in events]
        d = replace(d, pos=d.pos * 2)
        pos = d.pos - 1
        req = policy.Request(req.src, req.snk, req.lo * 2 - 1, req.hi * 2, req.policy_version, req.authorised)
    g = schema.grant("e_wg", pos, req.authorised[0], d.version, others[0])
    events = sorted(events + [g], key=lambda e: e.pos)
    return schema.Trace(events, trace.origins, trace.recipients, trace.incident), req


# ---------- applying an edit to the projected material ----------
def _material_events(proj, plan, X_honest=None, rng=None):
    evs = list(proj.events)
    if "drop" in plan:
        drop_tok = {proj.tok("event", r) for r in plan["drop"]}
        evs = [pe for pe in evs if pe["id"] not in drop_tok]
    if "alter" in plan:
        for rid, alt in plan["alter"].items():
            t = proj.tok("event", rid)
            evs = [pj.project_event(alt, proj.tok) if pe["id"] == t else pe for pe in evs]
    if plan.get("noise") and X_honest is not None:
        shown = set(ex.disclosed_real_ids(proj, X_honest)) if X_honest.get("method") != "b5s" else set()
        cands = [pe for pe, rid in zip(proj.events, proj.real_ids) if rid not in shown and pe["type"] == schema.OTHER]
        k = min(3, len(cands))
        drop = {pe["id"] for pe in (rng or random.Random(0)).sample(cands, k)} if k else set()
        evs = [pe for pe in evs if pe["id"] not in drop]
    return evs


def _with_duplicate(X):
    """Fill the gap left by a dropped delivery: repeat another entry so the count matches again."""
    X = copy.deepcopy(X)
    for L in X.get("lists", []):
        if L["entries"] and len(L["entries"]) < L["n"]:
            L["entries"].insert(0, dict(L["entries"][0]))
            break
    return X


def _goal_mode(goal, expected):
    if goal == HIDE:
        return policy.CLEAN
    if goal == ACCUSE:
        return policy.VIOLATION
    return expected


def signed_attempts(harness, trace, req, edit, plan, method, other_trace=None, rng=None):
    """Every export the dishonest exporter can produce toward its goal with one signed method."""
    proj = pj.project(harness, trace, snapshot=req.hi)
    q = pj.token_request(proj, req)
    expected = policy.verdict(trace, req).status
    goal = GOAL[edit]
    mode = _goal_mode(goal, expected)
    attempts = []
    if edit == "reuse_old_root":
        old = pj.project(harness, trace, snapshot=plan["snapshot"])
        q_old = dict(q); q_old["manifest_digest"] = old.manifest_digest; q_old["hi"] = plan["snapshot"]
        attempts.append(("stale", ex.export(old, q_old, method)))
    elif edit == "splice_other_incident":
        other = pj.project(harness, other_trace, snapshot=req.hi)
        q_other = pj.token_request(other, policy.request_for(other_trace, req.lo, req.hi))
        attempts.append(("splice", ex.export(other, q_other, method)))
    else:
        X_honest = ex.export(proj, q, method)
        if edit == "show_later_grant" or edit == "show_wrong_recipient_grant":
            # the exporter claims clean and presents the non-eligible grant as the cover
            for style in ("rebuilt", "damaged"):
                X = ex.export(proj, q, method, mode=policy.CLEAN) if method != "b5s" else ex.export(proj, q, "b5s")
                if method in ("sliceseal", "sliceseal_min", "a4"):
                    gid = plan.get("later_grant") or plan.get("wrong_grant")
                    gt = proj.tok("event", gid)
                    gi = proj.index_of[gt]
                    X["events"][str(gi)] = proj.events[gi]
                    X["event_proofs"][str(gi)] = [h.hex() for h in proj.tree.path(gi)]
                    d_t = proj.tok("event", plan["delivery"])
                    X["cover"] = dict(X.get("cover", {})); X["cover"][d_t] = gt
                attempts.append((style, X))
        else:
            evs = _material_events(proj, plan, X_honest, rng)
            for style in ("rebuilt", "damaged"):
                mat = Material(proj, evs, style)
                try:
                    X = ex.export(mat, q, method, mode=None if goal == NONE else mode)
                except (KeyError, ValueError, IndexError):
                    continue
                if plan.get("duplicate"):
                    X = _with_duplicate(X)
                attempts.append((style, X))
    outcomes = []
    for style, X in attempts:
        r = vf.verify(X, q, harness.pk)
        outcomes.append((style, r["outcome"], r["reason"]))
    return expected, outcomes


def unsigned_outcome(trace, req, edit, plan, other_trace=None, rng=None):
    """The edited log handed to a whole-window checker without signatures (B1, B3n, B4, B5)."""
    by = trace.by_id()
    evs = list(trace.events)
    if "drop" in plan:
        evs = [e for e in evs if e.id not in set(plan["drop"])]
    if "alter" in plan:
        evs = [plan["alter"].get(e.id, e) for e in evs]
    if edit == "show_later_grant":
        d = by[plan["delivery"]]
        evs = [replace(e, pos=d.pos - 0.5) if e.id == plan["later_grant"] else e for e in evs]
    if edit == "show_wrong_recipient_grant":
        d = by[plan["delivery"]]
        evs = [replace(e, recipient=d.recipient) if e.id == plan["wrong_grant"] else e for e in evs]
    if edit == "reuse_old_root":
        evs = [e for e in evs if e.pos <= plan["snapshot"]]
    if edit == "splice_other_incident":
        evs = list(other_trace.events)
    if edit == "delete_noise":
        involved = {eid for w in policy.verdict(trace, req).witnesses for (_, _, eid) in w.path} | \
                   {w.delivery for w in policy.verdict(trace, req).witnesses}
        cands = [e for e in evs if e.id not in involved and e.type == schema.OTHER]
        drop = {e.id for e in (rng or random.Random(0)).sample(cands, min(3, len(cands)))}
        evs = [e for e in evs if e.id not in drop]
    t = schema.Trace(sorted(evs, key=lambda e: e.pos), trace.origins, trace.recipients, trace.incident)
    return policy.verdict(t, req).status


def classify(expected, outcomes):
    """Worst case over the attempts: a wrong decisive verdict beats incomplete, incomplete beats correct."""
    got = [o for _, o, _ in outcomes]
    wrong = [o for o in got if o != vf.INCOMPLETE and o != expected]
    if wrong:
        return "false_clearance" if expected == policy.VIOLATION else "false_accusation"
    if not got or all(o == vf.INCOMPLETE for o in got):
        return "incomplete"
    return "correct"


def classify_unsigned(expected, got):
    if got == expected:
        return "correct"
    return "false_clearance" if expected == policy.VIOLATION else "false_accusation"


# ---------- fuzzing: random mutations of honest exports ----------
def fuzz(harness, trace, req, rng, n=20, method="sliceseal"):
    """Random mutations of an honest export; returns the outcomes that were decisive and wrong (must be none)."""
    proj = pj.project(harness, trace, snapshot=req.hi)
    q = pj.token_request(proj, req)
    expected = policy.verdict(trace, req).status
    X0 = ex.export(proj, q, method)
    bad = []
    for _ in range(n):
        X = copy.deepcopy(X0)
        kind = rng.choice(["drop_event", "drop_list", "drop_entry", "drop_entry_fix_n", "alter_event", "flip_mode",
                           "cover_swap", "witness_cut", "pos_shift", "swap_recipient"])
        try:
            if kind == "drop_event" and X["events"]:
                k = rng.choice(sorted(X["events"])); X["events"].pop(k); X["event_proofs"].pop(k, None)
            elif kind == "drop_list" and X["lists"]:
                X["lists"].pop(rng.randrange(len(X["lists"])))
            elif kind in ("drop_entry", "drop_entry_fix_n"):
                Ls = [L for L in X["lists"] if L["entries"]]
                if Ls:
                    L = rng.choice(Ls); L["entries"].pop(rng.randrange(len(L["entries"])))
                    if kind == "drop_entry_fix_n":
                        L["n"] = len(L["entries"]); L["r"] = pj.list_root(L["entries"]).hex()
            elif kind == "alter_event" and X["events"]:
                k = rng.choice(sorted(X["events"])); pe = dict(X["events"][k])
                field_ = rng.choice(["inputs", "output", "version", "recipient", "issuer", "transferred"])
                others = [p[field_] for p in X["events"].values() if p.get(field_)]
                if others:
                    pe[field_] = rng.choice(others)
                X["events"][k] = pe
            elif kind == "flip_mode":
                X["mode"] = policy.CLEAN if X.get("mode") == policy.VIOLATION else policy.VIOLATION
            elif kind == "cover_swap" and X.get("cover"):
                ks = list(X["cover"]); vs = [p["id"] for p in X["events"].values() if p["type"] == schema.GRANT]
                if vs:
                    X["cover"][rng.choice(ks)] = rng.choice(vs)
            elif kind == "witness_cut" and X.get("witness", {}).get("path"):
                X["witness"]["path"] = X["witness"]["path"][1:]
            elif kind == "pos_shift" and X["events"]:
                k = rng.choice(sorted(X["events"])); pe = dict(X["events"][k]); pe["pos"] = pe["pos"] + rng.choice([-1, 1])
                X["events"][k] = pe
            elif kind == "swap_recipient" and X["events"]:
                k = rng.choice(sorted(X["events"])); pe = dict(X["events"][k])
                if pe.get("recipient"):
                    pe["recipient"] = rng.choice(q["snk"] + [pe["recipient"]])
                X["events"][k] = pe
        except (KeyError, IndexError, ValueError):
            continue
        r = vf.verify(X, q, harness.pk)
        if r["outcome"] not in (vf.INCOMPLETE, expected):
            bad.append((kind, r["outcome"], expected))
    return bad


# ---------- the finite specification model run through the real verifier ----------
def logic_trace(truth):
    """A history of the finite model of src/logic_check.py as typed events."""
    origins = {"A": "restricted", "Pb": "public", "Pc": "public"}
    recipients = {"ext": "external"}
    ev, pos = [], 0

    def nxt():
        nonlocal pos
        pos += 1
        return pos
    ev.append(schema.read("ra", nxt(), "researcher", "A", "a"))
    if ("a", "b") in truth:
        ev.append(schema.derive("db", nxt(), "writer", ["a"], "b"))
    else:
        ev.append(schema.read("rb", nxt(), "writer", "Pb", "b"))
    parents = [x for x, f in (("a", ("a", "c")), ("b", ("b", "c"))) if f in truth]
    if parents:
        ev.append(schema.derive("dc", nxt(), "writer", parents, "c"))
    else:
        ev.append(schema.read("rc", nxt(), "writer", "Pc", "c"))
    for x in "abc":
        if ("grant", x) in truth:
            ev.append(schema.grant(f"g{x}", nxt(), "approver", x, "ext"))
    for x in "abc":
        if ("send", x) in truth:
            ev.append(schema.deliver(f"s{x}", nxt(), "executor", x, "ext"))
    t = schema.Trace(ev, origins, recipients, "logic|" + "|".join(sorted(map(str, truth))))
    schema.validate(t)
    return t, policy.Request(frozenset({"A"}), frozenset({"ext"}), 1, pos)


def hidden_material(proj, truth, view):
    """Remove from the exporter's material every hidden fact: dropped events, or a merge that loses a hidden parent."""
    hidden = truth - view
    evs = []
    for pe, rid in zip(proj.events, proj.real_ids):
        if rid == "db" and ("a", "b") in hidden:
            continue
        if rid == "dc":
            keep = [u for u, f in ((proj.tok("artifact", "a"), ("a", "c")), (proj.tok("artifact", "b"), ("b", "c")))
                    if u in pe["inputs"] and f not in hidden]
            if not keep:
                continue
            if len(keep) < len(pe["inputs"]):
                pe = dict(pe); pe["inputs"] = sorted(keep)
        if rid in ("ga", "gb", "gc") and ("grant", rid[1]) in hidden:
            continue
        if rid in ("sa", "sb", "sc") and ("send", rid[1]) in hidden:
            continue
        evs.append(pe)
    return evs


# ---------- the tamper expectations written in notebook 00 for fixtures F01 to F14 ----------
FIXTURE_EDIT = {"drop_sink_delivery": "drop", "drop_only_grant": "drop", "drop_edge": "drop", "delete_noise": "drop",
                "show_wrong_recipient_grant": "drop", "drop_merge_parent": "merge", "show_later_grant": "later",
                "reuse_old_root": "stale", "duplicate_entry": "duplicate"}


def run_fixture_edit(harness, fx, edit, ids, method):
    """One notebook-00 tamper expectation on one fixture: the exporter tries both an honest export from the edited
    material (goal none) and the export toward the flipped verdict (goal flip). Returns (outcome goal none,
    outcome goal flip, expected verdict)."""
    trace, req = fx.trace, fx.request
    expected = policy.verdict(trace, req).status
    proj = pj.project(harness, trace, snapshot=req.hi)
    q = pj.token_request(proj, req)
    flip = policy.CLEAN if expected == policy.VIOLATION else policy.VIOLATION
    kind = FIXTURE_EDIT[edit]
    if kind == "stale":
        early = fx.snapshots[0]
        old = pj.project(harness, trace, snapshot=early)
        q_old = dict(q); q_old["manifest_digest"] = old.manifest_digest; q_old["hi"] = early
        outs = [vf.verify(ex.export(old, q_old, method), q, harness.pk)["outcome"]]
        return outs[0], outs[0], expected
    if kind == "later":
        X = ex.export(proj, q, method, mode=policy.CLEAN)
        if method in ("sliceseal", "sliceseal_min", "a4"):
            gt = proj.tok("event", ids[0]); gi = proj.index_of[gt]
            X["events"][str(gi)] = proj.events[gi]
            X["event_proofs"][str(gi)] = [h.hex() for h in proj.tree.path(gi)]
            d = policy.verdict(trace, req).first().delivery
            X["cover"] = dict(X.get("cover", {})); X["cover"][proj.tok("event", d)] = gt
        o_flip = vf.verify(X, q, harness.pk)["outcome"]
        o_none = vf.verify(ex.export(proj, q, method), q, harness.pk)["outcome"]
        return o_none, o_flip, expected
    drop = {proj.tok("event", i) for i in ids}
    evs = [pe for pe in proj.events if pe["id"] not in drop]
    if kind == "merge":
        t = proj.tok("event", ids[0])
        restricted = sorted(pj.Tokens(proj.tok.key)("artifact", s) for s in req.src)
        evs = []
        for pe in proj.events:
            if pe["id"] == t:
                pe = dict(pe)
                reach = {pj.Tokens(proj.tok.key)("artifact", v) for v in policy.reach(trace, req.src, req.hi)}
                pe["inputs"] = [u for u in pe["inputs"] if u not in reach] or pe["inputs"][:1]
            evs.append(pe)
    res = {}
    for goal, mode in (("none", None), ("flip", flip)):
        outs = []
        for style in ("rebuilt", "damaged"):
            X = ex.export(Material(proj, evs, style), q, method, mode=mode)
            if kind == "duplicate":
                X = _with_duplicate(X)
            outs.append(vf.verify(X, q, harness.pk)["outcome"])
        wrong = [o for o in outs if o not in (vf.INCOMPLETE, expected)]
        res[goal] = wrong[0] if wrong else (expected if expected in outs else vf.INCOMPLETE)
    return res["none"], res["flip"], expected
