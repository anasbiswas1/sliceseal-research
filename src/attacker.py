"""Cross-incident linkage (plan v2, Section 7, M4).

Two incidents share named entities with a known matching. Each is exported under one method; the attacker sees only
the identifiers each export shows and the events around them. It scores every same-type candidate pair: an exact
identifier match scores highest; otherwise the score is minus the distance between structural profiles (how often
the entity appears in each role of each event type, where it first appears in the log, how many other entities it
appears with). Reported: visibility (shared entities shown in both exports, with the denominator), AUC and top-1
among jointly visible entities, end-to-end recovery over all shared entities, and a random-ranking control.
"""
from __future__ import annotations

import random
from collections import Counter

import schema
import stats

ROLE_FIELDS = (("actor", "agent"), ("sender", "agent"), ("receiver", "agent"), ("issuer", "agent"),
               ("output", "artifact"), ("transferred", "artifact"), ("version", "artifact"), ("recipient", "recipient"))


def profile(trace: schema.Trace, view, n_events: int) -> dict:
    """identifier -> (type, profile Counter, first position share, co-mentions) over the events the view shows."""
    by = trace.by_id()
    out = {}
    tok = view.tokens
    for eid in sorted(view.events, key=lambda i: by[i].pos if i in by else 0):
        e = by.get(eid)
        if e is None:
            continue
        mentions = [(f, kind, getattr(e, f)) for f, kind in ROLE_FIELDS if getattr(e, f)]
        mentions += [("input", "artifact", u) for u in e.inputs]
        ids = []
        for f, kind, val in mentions:
            t = tok.get((kind, val))
            if t is None:
                continue
            ids.append(t)
            rec = out.setdefault(t, {"type": kind, "real": (kind, val), "prof": Counter(), "first": e.pos / n_events,
                                     "co": set()})
            rec["prof"][(e.type, f)] += 1
        for t in ids:
            out[t]["co"] |= set(ids) - {t}
    return out


def _distance(a, b):
    keys = set(a["prof"]) | set(b["prof"])
    d = sum(abs(a["prof"][k] - b["prof"][k]) for k in keys)
    return d + abs(a["first"] - b["first"]) + abs(len(a["co"]) - len(b["co"])) / 5


def link(trace1, view1, trace2, view2, shared, seed=0) -> dict:
    """shared: list of (type, name) entities present in both incidents. Types: agent, document, recipient."""
    kind_of = {"agent": "agent", "document": "artifact", "recipient": "recipient"}
    p1 = profile(trace1, view1, len(trace1.events))
    p2 = profile(trace2, view2, len(trace2.events))
    real1 = {rec["real"]: t for t, rec in p1.items()}
    real2 = {rec["real"]: t for t, rec in p2.items()}
    rng = random.Random(seed)
    pos_scores, neg_scores, top1, rand_top1, visible = [], [], [], [], 0
    for typ, name in shared:
        k = (kind_of[typ], name)
        t1, t2 = real1.get(k), real2.get(k)
        if t1 is None or t2 is None:
            continue
        visible += 1
        cands = [t for t, rec in p2.items() if rec["type"] == kind_of[typ]]

        def sc(tc):
            return 1e6 if tc == t1 else -_distance(p1[t1], p2[tc])
        scores = {tc: sc(tc) for tc in cands}
        best = max(scores.values())
        tied = [tc for tc, s in scores.items() if s == best]
        top1.append((1 / len(tied)) if t2 in tied else 0.0)
        rand_top1.append(1 / len(cands))
        pos_scores.append(scores[t2])
        neg_scores += [s for tc, s in scores.items() if tc != t2]
    n_shared = len(shared)
    return {"n_shared": n_shared, "visible": visible, "visibility": visible / n_shared if n_shared else float("nan"),
            "auc": stats.auc(pos_scores, neg_scores) if pos_scores and neg_scores else float("nan"),
            "top1": sum(top1) / len(top1) if top1 else float("nan"),
            "recovery": sum(top1) / n_shared if n_shared else float("nan"),
            "random_top1": sum(rand_top1) / len(rand_top1) if rand_top1 else float("nan"),
            "pos": pos_scores, "neg": neg_scores}
