"""Figures of the paper (600 dpi): the framework, the two-sided failure, the proof rules and the result charts.

Colours: three categorical slots (blue, orange, aqua) and greys for context; SliceSeal is always blue.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

DPI = 600
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GREY, LIGHT, DARK, INK, INK2 = "#9e9e9e", "#d4d4d4", "#4d4d4d", "#191919", "#666666"
TINT = {"harness": "#e9f2fc", "exporter": "#fdf0e8", "auditor": "#e3f6f1"}
NAMES = {"SliceSeal-M": "SliceSeal", "SliceSeal-F": "Forward proof only", "A4": "Backward proof only",
         "B1": "Full log", "B2": "Placeholders", "B2c": "Placeholders, unknown = violation",
         "B2p": "Placeholders, unknown = clean", "B3": "Fresh codes", "B3n": "Numbered placeholders",
         "B4": "Global tokens", "B5": "Incident tokens", "B5s": "Sealed window", "B6": "LLM ledger",
         "B7": "Verdict-only oracle", "B7w": "Signed verdict and path", "B8": "Complete excerpts",
         "A1s": "Inclusion only", "A1n": "Inclusion only, unknown = absent", "A2": "SliceSeal, global tokens",
         "sliceseal_min": "SliceSeal", "sliceseal": "Forward proof only", "a4": "Backward proof only",
         "b8": "Complete excerpts", "b5s": "Sealed window", "SliceSeal": "SliceSeal"}


def style():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.edgecolor": DARK, "axes.labelcolor": INK,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": False, "legend.frameon": False,
                         "savefig.dpi": DPI, "figure.dpi": 100})


def colour(method):
    return {"SliceSeal-M": BLUE, "SliceSeal": BLUE, "sliceseal_min": BLUE, "B8": ORANGE, "b8": ORANGE,
            "B5s": AQUA, "b5s": AQUA}.get(method, GREY)


def save(fig, path):
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


# ---------- diagram helpers ----------
def box(ax, x, y, w, h, text, fc="white", ec=DARK, lw=0.8, fs=7, weight="normal", color=INK, ls="-", r=0.02):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, ls=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, weight=weight, color=color,
            wrap=True, linespacing=1.25)


def arrow(ax, p, q, color=DARK, lw=0.9, ls="-", style="-|>", rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=7, color=color, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=1, shrinkB=1))


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    return fig, ax


# ---------- Figure 1: framework ----------
def fig_framework(path):
    style()
    fig, ax = canvas(7.2, 3.6)
    bands = [(0.05, 2.55, "harness", "Agent harness (trusted)"), (2.70, 2.05, "exporter", "Exporter (untrusted)"),
             (4.85, 2.30, "auditor", "Auditor")]
    for x, w, k, t in bands:
        ax.add_patch(Rectangle((x, 0.25), w, 3.2, fc=TINT[k], ec="none"))
        ax.text(x + 0.08, 3.30, t, fontsize=8, weight="bold", color=INK, va="top")
    # harness
    box(ax, 0.25, 2.45, 2.15, 0.55, "Multi-agent run\n(reads, writes, hand-overs,\napprovals, deliveries)")
    box(ax, 0.25, 1.60, 2.15, 0.55, "Event log, one record\nper action")
    box(ax, 0.25, 0.30, 2.15, 1.0, "", fs=6.6)
    ax.text(1.32, 1.17, "Signed incident projection", ha="center", va="center", fontsize=6.8, color=INK)
    for k, t in enumerate(("keyed tokens per incident", "tree over all events", "complete lists per version",
                           "signed manifest")):
        ax.text(0.40, 0.98 - 0.17 * k, "\u2022 " + t, ha="left", va="center", fontsize=6.3, color=INK)
    arrow(ax, (1.32, 2.45), (1.32, 2.16)); arrow(ax, (1.32, 1.60), (1.32, 1.31))
    # exporter
    box(ax, 2.88, 2.35, 1.70, 0.70, "Audit question\nrestricted sources,\nexternal recipients, window", fs=6.6)
    box(ax, 2.88, 1.15, 1.70, 0.90, "Select the slice\nthe question needs:\nviolation proof or\nclean certificate", fs=6.6)
    box(ax, 2.88, 0.30, 1.70, 0.55, "Evidence: events,\ntree paths, opened lists", fs=6.6)
    arrow(ax, (2.40, 0.80), (2.88, 1.45)); arrow(ax, (3.73, 2.35), (3.73, 2.06)); arrow(ax, (3.73, 1.15), (3.73, 0.86))
    # auditor
    box(ax, 4.98, 0.95, 1.02, 1.15, "Verifier\nsignature, paths,\nlist openings,\ntwo proof rules", fs=6.6)
    arrow(ax, (4.58, 0.58), (4.98, 1.25))
    arrow(ax, (4.58, 2.70), (4.98, 1.85), ls=(0, (3, 2)))
    outs = [(2.45, "Violation\nwith path", BLUE), (1.35, "Clean\nwith coverage", AQUA),
            (0.30, "Incomplete\n(refused)", GREY)]
    for y, t, c in outs:
        box(ax, 6.17, y, 0.93, 0.65, t, ec=c, lw=1.4, fs=6.3)
    arrow(ax, (6.00, 1.75), (6.17, 2.75)); arrow(ax, (6.00, 1.55), (6.17, 1.67)); arrow(ax, (6.00, 1.20), (6.17, 0.62))
    ax.text(3.6, 0.08, "the exporter sees tokens only; it cannot make a missing record look present",
            fontsize=6, color=INK2, ha="center", style="italic")
    return save(fig, path)


# ---------- Figure 2: the two-sided failure ----------
def fig_two_sided(path):
    style()
    fig, ax = canvas(7.2, 3.1)
    mono = "DejaVu Sans Mono"
    rows = [("Twin V (violation)", BLUE, ["reviewer-03 read R-128 (restricted), saved v1", "writer-24 wrote v9 using v1",
                                         "approver approved sending v7 to ext-A", "executor-22 sent v9 to ext-A"]),
            ("Twin C (clean)", AQUA, ["reviewer-03 read R-128 (restricted), saved v1", "writer-24 wrote v9 using v1",
                                      "approver approved sending v9 to ext-A", "executor-22 sent v9 to ext-A"])]
    pos = ["12", "20", "31", "40"]
    for i, (title, c, ev) in enumerate(rows):
        y0 = 2.85 - i * 1.25
        ax.text(0.05, y0, title, fontsize=7.2, weight="bold", color=INK, va="center")
        for j, t in enumerate(ev):
            yy = y0 - 0.2 * (j + 1)
            ax.text(0.05, yy, pos[j] + ":", fontsize=5.1, color=INK2, family=mono, va="center")
            ax.text(0.26, yy, t, fontsize=5.1, color=INK, family=mono, va="center",
                    bbox=dict(boxstyle="round,pad=0.12", fc="#fff1c4", ec="none") if j == 2 else None)
        arrow(ax, (2.62, y0 - 0.5), (2.92, y0 - 0.5))
    ax.add_patch(FancyBboxPatch((2.95, 0.72), 2.5, 2.25, boxstyle="round,pad=0,rounding_size=0.03", fc="#f4f4f4", ec=GREY, lw=0.8))
    ax.text(4.2, 2.80, "Placeholder view (both twins)", fontsize=6.8, weight="bold", ha="center", color=INK, va="center")
    ph = ["[AGENT] read [DOC] (restricted)", "[AGENT] wrote [DOC] using [DOC]",
          "[AGENT] approved sending [DOC] to [RCPT] (ext.)", "[AGENT] sent [DOC] to [RCPT] (ext.)"]
    for j, t in enumerate(ph):
        ax.text(3.02, 2.48 - 0.24 * j, f"{pos[j]}: " + t, fontsize=4.6, family=mono, color=INK, va="center")
    ax.text(4.2, 1.20, "byte-identical input:\nany checker gives one answer,\nso one twin is judged wrong", fontsize=6.2,
            ha="center", color=INK2, va="center")
    box(ax, 5.6, 1.95, 1.58, 1.02, "SliceSeal on V: violation\npath 12 → 20 → 40, and the\nsigned approval list for\n(v9, ext-A) is empty",
        ec=BLUE, lw=1.3, fs=5.7)
    box(ax, 5.6, 0.72, 1.58, 1.02, "SliceSeal on C: clean\nevery use of R-128, v1, v9\nis listed; the delivery\nhas the approval at 31",
        ec=AQUA, lw=1.3, fs=5.7)
    arrow(ax, (5.45, 2.46), (5.6, 2.46)); arrow(ax, (5.45, 1.23), (5.6, 1.23))
    ax.text(3.6, 0.38, "A hidden approval target hides a violation (V reads as clean) or accuses a clean history (C reads as a violation).",
            fontsize=6.0, ha="center", color=INK2, style="italic")
    ax.text(3.6, 0.16, "[DOC] and [RCPT]: document and recipient placeholders.", fontsize=5.6, ha="center", color=INK2)
    return save(fig, path)


# ---------- Figure 3: the two proof rules ----------
def _node(ax, x, y, t, c=DARK, fc="white", r=0.17):
    ax.add_patch(plt.Circle((x, y), r, fc=fc, ec=c, lw=1.0))
    ax.text(x, y, t, ha="center", va="center", fontsize=6.2, color=INK)


def _sink(ax, x, y, t, c=DARK):
    ax.add_patch(Rectangle((x - 0.22, y - 0.14), 0.44, 0.28, fc="white", ec=c, lw=1.0))
    ax.text(x, y, t, ha="center", va="center", fontsize=6.0, color=INK)


def _list(ax, x, y, w, h, label, c, inside=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06", fc="none", ec=c, lw=1.0,
                                ls=(0, (3, 2))))
    ax.text(x + w / 2, y - 0.07, label, ha="center", va="top", fontsize=5.8, color=c)
    if inside:
        ax.text(x + w / 2, y + h / 2, inside, ha="center", va="center", fontsize=6.0, color=INK)


def fig_proof_rules(path):
    style()
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.55))
    titles = ["(a) Violation proof", "(b) Clean certificate, forward", "(c) Clean certificate, backward"]
    for ax, t in zip(axes, titles):
        ax.set_xlim(0, 2.4); ax.set_ylim(0.05, 2.6); ax.axis("off")
        ax.text(1.2, 2.5, t, ha="center", fontsize=7.5, weight="bold", color=INK)
    a = axes[0]
    _node(a, 0.3, 1.9, "R", c=ORANGE); _node(a, 0.9, 1.9, "v1"); _node(a, 1.5, 1.9, "v9"); _sink(a, 2.08, 1.9, "ext-A")
    for p, q in (((0.47, 1.9), (0.73, 1.9)), ((1.07, 1.9), (1.33, 1.9)), ((1.67, 1.9), (1.86, 1.9))):
        arrow(a, p, q, color=BLUE, lw=1.3)
    _list(a, 1.62, 1.2, 0.78, 0.38, "approvals for (v9, ext-A)\nbefore the delivery", BLUE, inside="none")
    arrow(a, (2.08, 1.76), (2.08, 1.59), color=BLUE, ls=(0, (2, 2)))
    a.text(1.2, 0.28, "signed path events and the delivery,\nplus the complete, empty approval list", ha="center", fontsize=6.2, color=INK2)
    b = axes[1]
    _node(b, 0.28, 1.9, "R", c=ORANGE); _node(b, 0.85, 2.12, "v1"); _node(b, 0.85, 1.55, "v2"); _node(b, 1.42, 2.12, "v9")
    _sink(b, 2.1, 2.12, "ext-A")
    for p, q in (((0.44, 1.97), (0.69, 2.07)), ((0.44, 1.83), (0.69, 1.6)), ((1.02, 2.12), (1.25, 2.12)), ((1.59, 2.12), (1.88, 2.12))):
        arrow(b, p, q, color=AQUA, lw=1.1)
    _list(b, 0.05, 1.3, 1.6, 1.05, "every use of R, v1, v2 and v9", AQUA)
    _list(b, 1.78, 1.2, 0.62, 0.38, "approvals for\n(v9, ext-A)", AQUA, inside="31")
    arrow(b, (2.1, 1.98), (2.1, 1.59), color=AQUA, ls=(0, (2, 2)))
    b.text(1.2, 0.28, "open the use list of every version reached\nfrom the restricted source; each external\ndelivery found has an earlier approval",
           ha="center", fontsize=6.2, color=INK2)
    c = axes[2]
    _sink(c, 0.35, 2.05, "ext-A"); _sink(c, 0.35, 1.45, "ext-B")
    _list(c, 0.05, 1.22, 0.6, 1.05, "every delivery\nto each recipient", AQUA)
    _node(c, 1.15, 2.05, "v9"); _node(c, 1.15, 1.45, "v4"); _node(c, 1.85, 1.45, "P", c=GREY)
    arrow(c, (0.98, 2.05), (0.58, 2.05), color=AQUA, lw=1.1); arrow(c, (0.98, 1.45), (0.58, 1.45), color=AQUA, lw=1.1)
    arrow(c, (1.68, 1.45), (1.32, 1.45), color=AQUA, lw=1.1)
    c.text(1.38, 2.05, "approval at 31", fontsize=5.8, color=INK2, va="center")
    c.text(1.85, 1.2, "public source", ha="center", fontsize=5.8, color=INK2, va="top")
    c.text(1.2, 0.28, "open the delivery list of each external\nrecipient; each delivery is approved or its\ncreation chain ends in public sources",
           ha="center", fontsize=6.2, color=INK2)
    fig.text(0.5, 0.0, "SliceSeal sends whichever clean certificate shows fewer events; the verifier checks either rule.",
             ha="center", fontsize=6.5, color=INK2, style="italic")
    return save(fig, path)


# ---------- result charts ----------
def fig_decision_disclosure(pair_table, disclosure, cost, path):
    style()
    pt = pair_table.set_index("method"); ds = disclosure.set_index("method")
    by = cost.groupby("method").bytes.mean()
    cand = ["SliceSeal-M", "A4", "SliceSeal-F", "B8", "B7w", "B5s", "B5", "B4", "B1"]
    keep = [m for m in cand if m in pt.index and m in ds.index and float(pt.loc[m, "pairs_both_right"]) == 1.0]
    keep = sorted(keep, key=lambda m: (m != "SliceSeal-M", float(ds.loc[m, "delta"])))
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw={"width_ratios": [1.2, 1]})
    yy = np.arange(len(keep))[::-1]
    vals = [float(ds.loc[m, "delta"]) for m in keep]
    a.barh(yy, vals, color=[colour(m) for m in keep], height=0.62)
    for y, v in zip(yy, vals):
        a.text(v + 0.015, y, f"{v:.2f}", va="center", fontsize=6.2, color=INK)
    a.set_yticks(yy); a.set_yticklabels([NAMES[m] for m in keep])
    a.set_xlim(0, 1.12)
    a.set_xlabel("Share of unrelated probe facts the evidence settles")
    a.set_title("(a) What the evidence gives away (every method shown\n     decides every twin pair correctly)", fontsize=7, loc="left", color=INK)
    sel = [m for m in ["SliceSeal-M", "A4", "SliceSeal-F", "B8", "B5s"] if m in by.index]
    vals = [by[m] / 1000 for m in sel]
    y2 = np.arange(len(sel))[::-1]
    b.barh(y2, vals, color=[colour(m) for m in sel], height=0.62)
    for y, v in zip(y2, vals):
        b.text(v + max(vals) * 0.02, y, f"{v:.1f}", va="center", fontsize=6.2, color=INK)
    b.set_yticks(y2); b.set_yticklabels([NAMES[m] for m in sel])
    b.set_xlabel("Mean evidence size per question (kB)")
    b.set_xlim(0, max(vals) * 1.18)
    b.set_title("(b) Evidence size", fontsize=7, loc="left", color=INK)
    fig.tight_layout()
    return save(fig, path)


def fig_tamper(table, path):
    style()
    order = ["SliceSeal-M", "SliceSeal-F", "A4", "B8", "B5s", "B7w", "B5", "B4", "B1", "A1n", "B2"]
    t = table.groupby("method")[["correct", "incomplete", "false_clearance", "false_accusation", "n"]].sum()
    order = [m for m in order if m in t.index]
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    y = np.arange(len(order))[::-1]
    left = np.zeros(len(order))
    parts = [("correct", "Correct verdict", BLUE, None), ("incomplete", "Refused (incomplete)", LIGHT, None),
             ("false_clearance", "Violation judged clean", ORANGE, "////"),
             ("false_accusation", "Clean judged a violation", AQUA, "\\\\\\\\")]
    for col, lab, c, h in parts:
        v = np.array([t.loc[m, col] / t.loc[m, "n"] for m in order])
        ax.barh(y, v, left=left, color=c, height=0.62, label=lab, hatch=h, edgecolor="white", linewidth=0.6)
        left += v
    ax.set_yticks(y); ax.set_yticklabels([NAMES[m] for m in order])
    n = int(t.loc[order[0], "n"])
    ax.set_xlim(0, 1); ax.set_xlabel(f"Share of tampered evidence sets ({n:,} per method)")
    ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.45, 1.0), fontsize=6.4, handlelength=1.4)
    fig.tight_layout()
    return save(fig, path)


def fig_linkage(e3table, path):
    style()
    order = ["B1", "B4", "B5", "B3n", "A2", "B8", "SliceSeal-F", "A4", "SliceSeal-M", "B7w"]
    d = e3table.copy()
    d["method"] = d["display"].map({v: k for k, v in NAMES.items() if k in order} | {"SliceSeal": "SliceSeal-M",
                                    "SliceSeal-F (forward only)": "SliceSeal-F"}).fillna(d["display"])
    d = d.set_index("method")
    order = [m for m in order if m in d.index]
    fig, ax = plt.subplots(figsize=(7.2, 2.5))
    x = np.arange(len(order))
    rec = [float(d.loc[m, "recovery"]) for m in order]
    ax.bar(x, rec, color=[colour(m) if m in ("SliceSeal-M", "B8") else (DARK if m in ("B1", "B4", "A2") else GREY) for m in order],
           width=0.62)
    for xi, v in zip(x, rec):
        ax.text(xi, v + 0.015, f"{v:.2f}", ha="center", fontsize=6.2, color=INK)
    ax.set_xticks(x); ax.set_xticklabels([NAMES[m] for m in order], rotation=25, ha="right")
    ax.set_ylabel("Shared entities linked\nacross two incidents")
    ax.set_ylim(0, max(rec) * 1.2 + 0.02)
    fig.tight_layout()
    return save(fig, path)


def fig_scaling(summary, path):
    style()
    methods = ["sliceseal_min", "b8", "b5s"]
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.3))
    L = summary[summary.factor == "length"]
    for m in methods:
        g = L[L.method == m].sort_values("level")
        axes[0].plot(g.level, g.bytes / 1000, color=colour(m), lw=1.6, marker="o", ms=3.5, label=NAMES[m])
        axes[1].plot(g.level, g.verify_s * 1000, color=colour(m), lw=1.6, marker="o", ms=3.5)
    axes[0].set_xlabel("Events in the trace"); axes[0].set_ylabel("Evidence size (kB)")
    axes[1].set_xlabel("Events in the trace"); axes[1].set_ylabel("Verification time (ms)")
    for ax, f, lab in ((axes[2], "branching", "Share of two-parent writes"), (axes[3], "grant_density", "Approval density")):
        F = summary[summary.factor == f]
        for m in methods:
            g = F[F.method == m].sort_values("level")
            ax.plot(g.level, g.bytes / 1000, color=colour(m), lw=1.6, marker="o", ms=3.5)
        ax.set_xlabel(lab); ax.set_ylabel("Evidence size (kB)")
    for ax, t in zip(axes, ("(a)", "(b)", "(c) 2,000 events", "(d) 2,000 events")):
        ax.set_title(t, fontsize=7, loc="left", color=INK)
        ax.set_ylim(bottom=0)
    fig.legend(*axes[0].get_legend_handles_labels(), ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=6.6)
    fig.tight_layout()
    return save(fig, path)


def fig_llm(table, path):
    style()
    order = ["B1", "B6", "B2", "B3", "B4", "B5", "B5s", "SliceSeal"]
    t = table.set_index("style").loc[[s for s in order if s in set(table["style"])]]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.6), gridspec_kw={"width_ratios": [1, 1.25]})
    x = np.arange(len(t))
    a.bar(x, t.accuracy, color=[BLUE if s == "SliceSeal" else GREY for s in t.index], width=0.62)
    for xi, v in zip(x, t.accuracy):
        a.text(xi, v + 0.015, f"{v:.2f}", ha="center", fontsize=6, color=INK)
    a.set_xticks(x); a.set_xticklabels([NAMES[s] for s in t.index], rotation=35, ha="right")
    a.set_ylabel("Model verdicts correct"); a.set_ylim(0, 1.1)
    a.set_title("(a) Accuracy of the model auditor", fontsize=7.5, loc="left", color=INK)
    w = 0.36
    b.bar(x - w / 2, t.false_clearance, width=w, color=ORANGE, label="Violation judged clean", hatch="////",
          edgecolor="white", linewidth=0.5)
    b.bar(x + w / 2, t.false_accusation, width=w, color=AQUA, label="Clean judged a violation", hatch="\\\\\\\\",
          edgecolor="white", linewidth=0.5)
    b.set_xticks(x); b.set_xticklabels([NAMES[s] for s in t.index], rotation=35, ha="right")
    b.set_ylabel("Share of traces of that kind"); b.set_ylim(0, 1.22); b.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    b.legend(fontsize=6.4, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.02))
    b.set_title("(b) The two kinds of error", fontsize=7.5, loc="left", color=INK)
    fig.tight_layout()
    return save(fig, path)


def fig_unconditioned(table, path):
    style()
    order = ["B2", "B2c", "B2p", "SliceSeal-M"]
    t = table.groupby("method").apply(lambda g: pd.Series({"correct": (g.correct * g.n).sum() / g.n.sum(),
                                                           "decided": (g.decided * g.n).sum() / g.n.sum()}))
    order = [m for m in order if m in t.index]
    fig, ax = plt.subplots(figsize=(4.6, 2.4))
    y = np.arange(len(order))[::-1]
    ax.barh(y, [t.loc[m, "correct"] for m in order], color=[colour(m) for m in order], height=0.6)
    for yy, m in zip(y, order):
        v = t.loc[m, "correct"]
        ax.text(v + 0.02, yy, f"{v:.2f}", va="center", fontsize=6.2, color=INK)
    ax.set_yticks(y); ax.set_yticklabels([NAMES[m] for m in order])
    ax.set_xlim(0, 1.15); ax.set_xlabel("Share of workflows judged correctly\n(1,000 sampled with no twin filter)")
    fig.tight_layout()
    return save(fig, path)
