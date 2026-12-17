"""Evaluation loops shared by notebooks 04 to 06 (plan v2, Sections 7 and 8: M1 to M6, E1 to E5)."""
from __future__ import annotations

import random
import time

import pandas as pd

import attacker
import baselines as bl
import config
import exporter as ex
import policy
import probes
import projection as pj
import schema
import simulator
import tamper as tp
import verifier as vf


def path_valid(trace, req, path, delivery) -> bool:
    """A returned witness is a valid offending path: it starts at a restricted source, each edge takes the previous
    artifact as input, and it ends in a delivery to a forbidden recipient inside the window with no eligible grant."""
    if not delivery:
        return False
    by = trace.by_id()
    if not path:
        d = by.get(delivery)
        cur = d.version if d else None
        if cur not in req.src:
            return False
    else:
        first = by.get(path[0])
        if first is None:
            return False
        starts = [u for u in (first.inputs if first.type != schema.HANDOFF else (first.transferred,)) if u in req.src]
        if not starts:
            return False
        cur = starts[0]
        for eid in path:
            e = by.get(eid)
            if e is None or e.pos > req.hi:
                return False
            if e.type in (schema.READ, schema.DERIVE) and cur in e.inputs:
                cur = e.output
            elif e.type == schema.HANDOFF and e.transferred == cur:
                cur = e.output
            else:
                return False
    d = by.get(delivery)
    return (d is not None and d.type == schema.DELIVER and d.version == cur and d.recipient in req.snk
            and req.lo <= d.pos <= req.hi and policy.eligible(trace, cur, d.recipient, d.pos, req.authorised) is None)


def evaluate_trace(trace, req, harness, family, pair_id, twin, flip_events=(), core_events=(), methods=bl.METHODS,
                   union=True):
    """Every method on one intact trace: decision, correctness, witness quality, disclosure and cost."""
    truth = policy.verdict(trace, req)
    res = bl.run_all(trace, req, harness, methods)
    prb = probes.make(trace, req, core_events, seed=config.seed_for("probes", pair_id, twin))
    rows = []
    union_views = {}
    if union:
        hi2 = max(req.lo, (req.lo + req.hi) // 2)
        req2 = policy.Request(req.src, req.snk, req.lo, hi2, req.policy_version, req.authorised)
        proj = res["_proj"]
        q2 = pj.token_request(proj, req2)
        q2["manifest_digest"] = proj.manifest_digest
        for m, mm in (("SliceSeal-F", "sliceseal"), ("SliceSeal-M", "sliceseal_min"), ("B8", "b8"), ("A4", "a4")):
            X2 = ex.export(proj, q2, mm)
            union_views[m] = (ex.disclosed_real_ids(proj, X2), ex.complete_keys(proj, X2))
    for m in methods:
        r = res[m]
        decided = r.decision in (policy.VIOLATION, policy.CLEAN)
        sc = probes.score(prb, r.view, trace)
        row = {"pair_id": pair_id, "family": family, "twin": twin, "truth": truth.status, "method": m,
               "decision": r.decision, "decided": decided, "correct": r.decision == truth.status,
               "path_valid": path_valid(trace, req, r.path, r.delivery) if r.decision == policy.VIOLATION else None,
               "has_witness": bool(r.delivery), "contains_flip": bool(set(flip_events) & (set(r.path) | {r.delivery}))
               if (truth.status == policy.VIOLATION and flip_events) else None,
               "bytes": r.bytes, "proof_bytes": r.proof_bytes, "lookups": r.lookups, "seconds": r.seconds,
               "n_events": len(trace.events), "shown_events": len(r.view.events) if not r.view.whole else len(trace.events),
               **{f"m5_{k}": v for k, v in sc.items()}}
        if m in union_views:
            ev2, c2 = union_views[m]
            uview = bl.View(events=set(r.view.events) | ev2, complete=set(r.view.complete) | c2)
            row["m5_delta_union"] = probes.score(prb, uview, trace)["delta"]
        rows.append(row)
    proj_secs = res["_projection_seconds"]
    for row in rows:
        row["projection_seconds"] = proj_secs
    return rows


def evaluate_pairs(pairs, harness, methods=bl.METHODS) -> pd.DataFrame:
    rows = []
    for p in pairs:
        if not p.accepted:
            continue
        for twin, which in (("V", True), ("C", False)):
            t = p.violation if which else p.clean
            flip = p.meta.get("flip_events", []) if which else []
            rows += evaluate_trace(t, p.request(which), harness, p.family, p.pair_id, twin, flip,
                                   p.meta.get("core_events", []), methods)
    return pd.DataFrame(rows)


def pair_table(df: pd.DataFrame) -> pd.DataFrame:
    """Per method: share of pairs with both twins right, decided share and error rates per twin."""
    out = []
    for m, g in df.groupby("method"):
        piv = g.pivot_table(index="pair_id", columns="twin", values="correct", aggfunc="first")
        both = (piv["V"] & piv["C"]).mean()
        dV = g[g.twin == "V"]; dC = g[g.twin == "C"]
        out.append({"method": m, "pairs_both_right": both, "decided": g.decided.mean(),
                    "violation_found": (dV.decision == policy.VIOLATION).mean(),
                    "false_clearance": (dV.decision == policy.CLEAN).mean(),
                    "false_accusation": (dC.decision == policy.VIOLATION).mean(),
                    "clean_certified": (dC.decision == policy.CLEAN).mean(),
                    "accuracy_among_decided": g[g.decided].correct.mean() if g.decided.any() else float("nan")})
    return pd.DataFrame(out)


def tamper_rows(pairs, harness, edits=config.TAMPER_EDITS, seed=0) -> pd.DataFrame:
    """E2: every edit on every eligible trace, for the signed methods (worst case over the attempts), the unsigned
    whole-window checkers, and the fixed-reading baselines."""
    rng = random.Random(seed)
    rows = []
    for p in pairs:
        if not p.accepted:
            continue
        for twin, which in (("V", True), ("C", False)):
            tr = p.violation if which else p.clean
            req = p.request(which)
            other = p.clean if which else p.violation
            for edit in edits:
                t, r = tr, req
                base = {"pair_id": p.pair_id, "family": p.family, "twin": twin, "edit": edit}
                if edit == "show_later_grant":
                    x = tp.with_later_grant(tr, req)
                    if x is None:
                        rows.append({**base, "method": "-", "outcome": "not_applicable"}); continue
                    t, r = x
                if edit == "show_wrong_recipient_grant" and tp.plan_edit(edit, tr, req) is None:
                    x = tp.with_wrong_grant(tr, req)
                    if x is None:
                        rows.append({**base, "method": "-", "outcome": "not_applicable"}); continue
                    t, r = x
                plan = tp.plan_edit(edit, t, r, other_trace=other)
                if plan is None:
                    rows.append({**base, "method": "-", "outcome": "not_applicable"}); continue
                expected = policy.verdict(t, r).status
                for m, mm in (("SliceSeal-F", "sliceseal"), ("SliceSeal-M", "sliceseal_min"), ("B8", "b8"), ("A4", "a4"),
                              ("B5s", "b5s")):
                    exp_, outs = tp.signed_attempts(harness, t, r, edit, plan, mm, other_trace=other, rng=rng)
                    rows.append({**base, "method": m, "expected": expected, "outcome": tp.classify(exp_, outs),
                                 "attempts": len(outs)})
                got = tp.unsigned_outcome(t, r, edit, plan, other_trace=other, rng=rng)
                for m in ("B1", "B4", "B5"):
                    rows.append({**base, "method": m, "expected": expected, "outcome": tp.classify_unsigned(expected, got)})
                # fixed readings: B7 and B7w are computed by the trusted harness from the true history
                for m in ("B7", "B7w"):
                    rows.append({**base, "method": m, "expected": expected, "outcome": "correct"})
                b2 = bl.b2_checker(t, r.lo, r.hi)
                rows.append({**base, "method": "B2", "expected": expected,
                             "outcome": "incomplete" if b2 == bl.UNKNOWN else tp.classify_unsigned(expected, b2)})
                # A1 naive: inclusion proofs without coverage; the exporter shows nothing to hide, or the path
                # without the grant to accuse
                goal = tp.GOAL[edit]
                if edit in ("reuse_old_root", "splice_other_incident"):
                    a1 = "incomplete"
                elif goal == tp.HIDE:
                    a1 = tp.classify_unsigned(expected, policy.CLEAN)
                elif goal == tp.ACCUSE:
                    a1 = tp.classify_unsigned(expected, policy.VIOLATION)
                else:
                    a1 = "correct"
                rows.append({**base, "method": "A1n", "expected": expected, "outcome": a1})
    return pd.DataFrame(rows)


def tamper_table(df: pd.DataFrame) -> pd.DataFrame:
    d = df[df.method != "-"]
    t = d.groupby(["method", "edit", "outcome"]).size().unstack("outcome", fill_value=0)
    for c in ("correct", "incomplete", "false_clearance", "false_accusation"):
        if c not in t:
            t[c] = 0
    t["n"] = t[["correct", "incomplete", "false_clearance", "false_accusation"]].sum(axis=1)
    t["wrong"] = t.false_clearance + t.false_accusation
    return t.reset_index()


LINK_METHODS = ("B1", "B3n", "B4", "B5", "B8", "A4", "A2", "SliceSeal-F", "SliceSeal-M", "B7w")


def linkage_rows(n_groups, harness, namespace="cross", methods=LINK_METHODS) -> pd.DataFrame:
    rows = []
    for i in range(n_groups):
        (t1, w1), (t2, w2), shared = simulator.cross_incident(i, namespace)
        r1 = policy.request_for(t1, *w1)
        r2 = policy.request_for(t2, *w2)
        res1 = bl.run_all(t1, r1, harness, methods)
        res2 = bl.run_all(t2, r2, harness, methods)
        for m in methods:
            L = attacker.link(t1, res1[m].view, t2, res2[m].view, shared, seed=i)
            rows.append({"group": i, "method": m, "n_shared": L["n_shared"], "visible": L["visible"],
                         "visibility": L["visibility"], "auc": L["auc"], "top1": L["top1"], "recovery": L["recovery"],
                         "random_top1": L["random_top1"], "n_pos": len(L["pos"]), "n_neg": len(L["neg"])})
    return pd.DataFrame(rows)


def unconditioned_rows(n, harness, namespace="uncond", methods=("B1", "B2", "B2c", "B2p", "B5s", "B7", "B8", "A4", "SliceSeal-F",
                                                                "SliceSeal-M")):
    rows = []
    for i in range(n):
        t, w, meta = simulator.unconditioned(i, namespace)
        req = policy.request_for(t, *w)
        truth = policy.verdict(t, req).status
        res = bl.run_all(t, req, harness, methods)
        for m in methods:
            rows.append({"workflow": i, "method": m, "truth": truth, "decision": res[m].decision,
                         "correct": res[m].decision == truth,
                         "decided": res[m].decision in (policy.VIOLATION, policy.CLEAN),
                         "uncontrolled": meta["uncontrolled"], "n_events": len(t.events)})
    return pd.DataFrame(rows)


def scaling_rows(harness, sizes=(1000, 1500, 2000, 2500, 3000), reaches=(0.03, 0.09, 0.2), branchings=(0.1, 0.4, 0.7),
                 grants=(0.03, 0.09, 0.2), reps=2):
    """E5: one factor varied at a time around the default (reach 0.09, branching 0.4, grants 0.09, 2,000 events)."""
    rows = []
    grid = [("length", n, dict(n_events=n)) for n in sizes] + \
           [("reach", x, dict(n_events=2000, reach=x)) for x in reaches] + \
           [("branching", x, dict(n_events=2000, branching=x)) for x in branchings] + \
           [("grant_density", x, dict(n_events=2000, grant_density=x)) for x in grants]
    for factor, level, kw in grid:
        for rep in range(reps):
            t, w = simulator.scaling(rep, **kw)
            req = policy.request_for(t, *w)
            t0 = time.perf_counter()
            proj = pj.project(harness, t, snapshot=req.hi)
            t_proj = time.perf_counter() - t0
            q = pj.token_request(proj, req)
            truth = policy.verdict(t, req).status
            reach = len(policy.reach(t, req.src, req.hi))
            for m in ("sliceseal", "sliceseal_min", "b8", "a4", "b5s"):
                t0 = time.perf_counter()
                X = ex.export(proj, q, m)
                t_exp = time.perf_counter() - t0
                t0 = time.perf_counter()
                r = vf.verify(X, q, harness.pk)
                t_ver = time.perf_counter() - t0
                sz = ex.export_bytes(X)
                shown = len(X.get("events", {})) if m != "b5s" else len(proj.events)
                rows.append({"factor": factor, "level": level, "rep": rep, "method": m, "n_events": len(t.events),
                             "truth": truth, "outcome": r["outcome"], "correct": r["outcome"] == truth,
                             "reached": reach, "shown_events": shown, "bytes": sz["bytes"],
                             "proof_bytes": sz["proof_bytes"], "lookups": r.get("lookups", 0),
                             "projection_s": t_proj, "export_s": t_exp, "verify_s": t_ver,
                             "raw_bytes": sum(len(schema.canon(pe)) for pe in proj.events)})
    return pd.DataFrame(rows)
