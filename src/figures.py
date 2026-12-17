"""Figures of the paper (600 dpi, PNG and vector PDF): the three diagrams (drawn in paper_figures.py) and the result charts,
all from the committed reports, with the paper's names in legends and axes.

House style of the series: SliceSeal is always blue, with a light-blue band behind its row and a bold blue label;
complete excerpts orange, the sealed window aqua, the two one-sided ablations light blue, everything else grey.
Outcome colours: green for a correct verdict, light grey for a refusal, red (hatched) for a violation judged clean and
violet (hatched) for a clean history judged a violation. No pink. Rates are shown per 100.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch  # noqa: E402

DPI = 600
WIDTH = 7.2
BLUE, DBLUE, BAND = "#257de0", "#0b4fa0", "#e3eefb"
ORANGE, AQUA, LBLUE = "#f47230", "#00b894", "#8fbbee"
GREY, DGREY, LIGHT, GRID = "#a6a6a6", "#5f5f5f", "#d9dee2", "#e8e8e8"
INK, MUTED = "#191919", "#5c5c5c"
OK_G, BAD_R, BAD_V = "#1d8a36", "#d0342c", "#7c3aed"
NAMES = {"SliceSeal-M": "SliceSeal", "SliceSeal-F": "Forward proof only", "A4": "Backward proof only",
         "B1": "Full log", "B2": "Placeholders", "B2c": "Placeholders, unknown = violation",
         "B2p": "Placeholders, unknown = clean", "B3": "Fresh codes", "B3n": "Numbered placeholders",
         "B4": "Global tokens", "B5": "Incident tokens", "B5s": "Sealed window", "B6": "LLM ledger",
         "B7": "Verdict-only oracle", "B7w": "Signed verdict and path", "B8": "Complete excerpts",
         "A1s": "Inclusion only", "A1n": "Inclusion only, unknown = absent", "A2": "SliceSeal, global tokens",
         "sliceseal_min": "SliceSeal", "sliceseal": "Forward proof only", "a4": "Backward proof only",
         "b8": "Complete excerpts", "b5s": "Sealed window", "SliceSeal": "SliceSeal"}
SLICESEAL = {"SliceSeal-M", "SliceSeal", "sliceseal_min"}


def style():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 6.8, "axes.titlesize": 7.2, "axes.labelsize": 6.8,
                         "xtick.labelsize": 6.4, "ytick.labelsize": 6.6, "legend.fontsize": 6.4, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": MUTED, "axes.linewidth": 0.6, "xtick.color": MUTED,
                         "ytick.color": INK, "axes.labelcolor": INK, "text.color": INK, "axes.grid": False,
                         "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2.5, "ytick.major.size": 0,
                         "legend.frameon": False, "savefig.dpi": DPI, "pdf.fonttype": 42, "ps.fonttype": 42,
                         "hatch.linewidth": 0.6, "mathtext.fontset": "dejavusans"})


def colour(method):
    return {"SliceSeal-M": BLUE, "SliceSeal": BLUE, "sliceseal_min": BLUE, "B8": ORANGE, "b8": ORANGE,
            "B5s": AQUA, "b5s": AQUA, "SliceSeal-F": LBLUE, "A4": LBLUE, "B1": DGREY, "B4": DGREY,
            "A2": DGREY}.get(method, GREY)


def save(fig, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0.03, facecolor="white")
    fig.savefig(path.with_suffix(".pdf"), bbox_inches="tight", pad_inches=0.03, facecolor="white")
    plt.close(fig)
    return path


def _title(ax, letter, text):
    ax.set_title(f"({letter}) {text}", loc="left", fontsize=7.2, fontweight="bold", pad=7)


def _bold(ax, axis="y"):
    labels = ax.get_yticklabels() if axis == "y" else ax.get_xticklabels()
    for lab in labels:
        if lab.get_text() == "SliceSeal":
            lab.set_fontweight("bold")
            lab.set_color(BLUE)


def _band(ax, y, horizontal=True, half=0.48):
    if horizontal:
        ax.axhspan(y - half, y + half, color=BAND, zorder=0, lw=0)
    else:
        ax.axvspan(y - half, y + half, color=BAND, zorder=0, lw=0)


def _xgrid(ax):
    ax.xaxis.grid(True, color=GRID, lw=0.5)
    ax.set_axisbelow(True)


def _label(ax, x, y, s, method=None, ha="left", dx=0.0, fs=6.3):
    bold = method in SLICESEAL
    ax.text(x + dx, y, s, va="center", ha=ha, fontsize=fs, fontweight="bold" if bold else "normal",
            color=DBLUE if bold else INK, zorder=6, bbox={"boxstyle": "square,pad=0.08", "fc": "white", "ec": "none"}
            if not bold else None)


# ---------- the three diagrams ----------
def _diagram(fn, path):
    import paper_figures as P
    out = Path(path).parent
    paths = fn(out)
    bad = {k: v for k, v in P.OVERLAPS.items() if v}
    if bad:
        raise AssertionError(f"overlapping labels: {bad}")
    return Path(paths[0])


def fig_framework(path):
    import paper_figures as P
    return _diagram(P.fig_framework, path)


def fig_two_sided(path):
    import paper_figures as P
    return _diagram(P.fig_two_sided, path)


def fig_proof_rules(path):
    import paper_figures as P
    return _diagram(P.fig_proof_rules, path)


# ---------- Figure 4: what the evidence gives away, and its size ----------
def fig_decision_disclosure(pair_table, disclosure, cost, path):
    style()
    pt = pair_table.set_index("method")
    ds = disclosure.set_index("method")
    by = cost.groupby("method")[["bytes", "proof_bytes"]].mean()
    cand = ["SliceSeal-M", "B7w", "A4", "SliceSeal-F", "B8", "B5s", "B5", "B4", "B1"]
    keep = [m for m in cand if m in pt.index and m in ds.index and float(pt.loc[m, "pairs_both_right"]) == 1.0]
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.75), sharey=True, gridspec_kw={"width_ratios": [1.15, 1.0]})
    ys = np.arange(len(keep))[::-1]
    for ax in (a, b):
        _band(ax, ys[0])
        _xgrid(ax)
    for y, m in zip(ys, keep):
        v = 100 * float(ds.loc[m, "delta"])
        a.barh(y, v, height=0.62, color=colour(m), zorder=3)
        _label(a, v, y, f"{v:.1f}", m, dx=1.5)
    a.set_xlim(0, 112)
    a.set_xlabel("Unrelated facts the evidence settles (in 100 probes)")
    _title(a, "a", "What the evidence gives away")
    a.set_yticks(ys, [NAMES[m] for m in keep])
    _bold(a)
    for y, m in zip(ys, keep):
        tot, pr = by.loc[m, "bytes"] / 1000, by.loc[m, "proof_bytes"] / 1000
        b.barh(y, tot - pr, height=0.62, color=colour(m), zorder=3)
        if pr > 0:
            b.barh(y, pr, left=tot - pr, height=0.62, color="white", edgecolor=colour(m), hatch="//////", lw=0.6, zorder=3)
        _label(b, tot, y, f"{tot:.1f}", m, dx=0.35)
    b.set_xlim(0, 27)
    b.set_xlabel("Evidence per question (kB)")
    _title(b, "b", "Evidence size")
    handles = [Patch(fc=GREY, label="records"), Patch(fc="white", ec=GREY, hatch="//////", label="proof")]
    b.legend(handles=handles, loc="lower right", fontsize=6.2, handlelength=1.4, bbox_to_anchor=(1.0, 0.02))
    fig.tight_layout(w_pad=1.2)
    return save(fig, path)


# ---------- Figure 5: tampering ----------
EDITS = [("drop_edge", "drop an\ninterior use"), ("drop_sink_delivery", "drop the\ndelivery"), ("drop_only_grant", "drop the\nonly grant"),
         ("drop_merge_parent", "drop a\nmerge parent"), ("show_later_grant", "show a\nlater grant"),
         ("show_wrong_recipient_grant", "grant for the\nwrong recipient"), ("reuse_old_root", "reuse an\nold root"),
         ("splice_other_incident", "splice another\nincident"), ("duplicate_entry", "duplicate\nan entry"),
         ("delete_noise", "delete\nroutine events")]
OUTCOMES = [("correct", "Correct verdict", OK_G, None), ("incomplete", "Refused (incomplete)", LIGHT, None),
            ("false_clearance", "Violation judged clean", BAD_R, "//////"),
            ("false_accusation", "Clean judged a violation", BAD_V, "\\\\\\\\\\\\")]


def fig_tamper(table, path):
    style()
    order = ["SliceSeal-M", "SliceSeal-F", "A4", "B8", "B5s", "B7w", "B5", "B4", "B1", "A1n", "B2"]
    t = table.groupby("method")[["correct", "incomplete", "false_clearance", "false_accusation", "n"]].sum()
    order = [m for m in order if m in t.index]
    cell = table.set_index(["method", "edit"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 3.2), sharey=True, gridspec_kw={"width_ratios": [1.0, 1.2]})
    ys = np.arange(len(order))[::-1]
    _band(a, ys[0])
    _xgrid(a)
    left = np.zeros(len(order))
    for col, lab, c, h in OUTCOMES:
        v = np.array([100 * t.loc[m, col] / t.loc[m, "n"] for m in order])
        on = v > 0
        a.barh(ys[on], v[on], left=left[on], color=c if h is None else "white", edgecolor=c if h else "white", hatch=h,
               height=0.64, lw=0.6, zorder=3, label=lab)
        left += v
    for y, m in zip(ys, order):
        w = int(t.loc[m, "false_clearance"] + t.loc[m, "false_accusation"])
        a.text(103, y, f"{w:,}", va="center", ha="left", fontsize=6.2, color=BAD_R if w else OK_G,
               fontweight="bold", zorder=6)
    a.set_xlim(0, 100)
    a.set_xticks([0, 25, 50, 75, 100])
    n = int(t.loc[order[0], "n"])
    a.set_xlabel(f"Tampered evidence sets (in 100; {n:,} per method)")
    a.set_yticks(ys, [NAMES[m] for m in order])
    _bold(a)
    _title(a, "a", "All ten edits")
    # (b) one cell per method and edit: its outcome
    b.set_xlim(-0.6, len(EDITS) - 0.4)
    _band(b, ys[0])
    b.spines[["left", "bottom"]].set_visible(False)
    b.tick_params(axis="both", length=0)
    for j, (edit, _) in enumerate(EDITS):
        for y, m in zip(ys, order):
            if (m, edit) not in cell.index:
                continue
            r = cell.loc[(m, edit)]
            k = max(("correct", "incomplete", "false_clearance", "false_accusation"), key=lambda c: r[c])
            c = {"correct": OK_G, "incomplete": LIGHT, "false_clearance": BAD_R, "false_accusation": BAD_V}[k]
            b.add_patch(FancyBboxPatch((j - 0.4, y - 0.36), 0.8, 0.72, boxstyle="round,pad=0,rounding_size=0.12", fc=c,
                                       ec="white", lw=0.8, zorder=3))
            mark = {"correct": "\u2713", "incomplete": "?", "false_clearance": "\u2717", "false_accusation": "\u2717"}[k]
            b.text(j, y - 0.02, mark, ha="center", va="center", fontsize=6.4, color=MUTED if k == "incomplete" else "white",
                   fontweight="bold", zorder=4)
    b.set_xticks([])
    b.set_ylim(ys[-1] - 0.6, ys[0] + 1.5)
    a.set_ylim(ys[-1] - 0.6, ys[0] + 1.5)
    for j in range(len(EDITS)):
        b.scatter([j], [ys[0] + 1.0], s=58, color=MUTED, zorder=5, clip_on=False)
        b.text(j, ys[0] + 1.0, str(j + 1), ha="center", va="center", fontsize=5.6, color="white", fontweight="bold", zorder=6)
    a.text(103, ys[0] + 1.0, "wrong", ha="left", va="center", fontsize=6.0, color=MUTED, fontweight="bold")
    for j, (_, lab) in enumerate(EDITS):
        col, row = divmod(j, 5)
        x, y = -0.5 + col * 5.0, ys[-1] - 1.25 - 0.62 * row
        b.text(x, y, f"{j + 1}", ha="center", va="center", fontsize=5.6, color=MUTED, fontweight="bold", clip_on=False)
        b.text(x + 0.35, y, lab.replace("\n", " "), ha="left", va="center", fontsize=5.8, color=INK, clip_on=False)
    handles = [Patch(fc=c if h is None else "white", ec=c if h else c, hatch=h, label=lab) for _, lab, c, h in OUTCOMES]
    fig.legend(handles=handles, ncol=4, loc="lower center", bbox_to_anchor=(0.5, -0.01), fontsize=6.4, handlelength=1.5)
    fig.tight_layout(rect=(0, 0.06, 1, 1), w_pad=0.6)
    b.set_title("(b) Outcome of each edit", loc="left", fontsize=7.2, fontweight="bold", pad=7)
    return save(fig, path)


# ---------- Figure 6: linkage across incidents ----------
def fig_linkage(e3table, path):
    style()
    order = ["B1", "B4", "A2", "B5", "B8", "SliceSeal-F", "A4", "SliceSeal-M", "B3n", "B7w"]
    lookup = {"SliceSeal": "SliceSeal-M", "SliceSeal-F (forward only)": "SliceSeal-F"}
    d = e3table.copy()
    d["method"] = d["display"].map(lambda x: lookup.get(x, x))
    d = d.set_index("method")
    order = [m for m in order if m in d.index]
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 3.0), sharey=True, gridspec_kw={"width_ratios": [1.35, 1.0]})
    ys = np.arange(len(order))[::-1]
    for ax in (a, b):
        _xgrid(ax)
    _band(a, ys[order.index("SliceSeal-M")])
    _band(b, ys[order.index("SliceSeal-M")])
    for y, m in zip(ys, order):
        vis, rec = 100 * float(d.loc[m, "visibility"]), 100 * float(d.loc[m, "recovery"])
        c = colour(m)
        a.plot([rec, vis], [y, y], color=c, lw=2.2, alpha=0.35, solid_capstyle="round", zorder=2)
        a.scatter([vis], [y], s=30, facecolor="white", edgecolor=c, linewidth=1.2, zorder=4)
        a.scatter([rec], [y], s=34, color=c, edgecolor="white", linewidth=0.6, zorder=5)
        _label(a, max(vis, rec), y, f"{rec:.1f}", m, dx=3.0)
        top1 = 100 * float(d.loc[m, "top1"])
        b.barh(y, top1, height=0.6, color=c, zorder=3)
        rnd = 100 * float(d.loc[m, "random_top1"])
        b.plot([rnd, rnd], [y - 0.34, y + 0.34], color=INK, lw=1.0, zorder=4)
        _label(b, top1, y, f"{top1:.0f}", m, dx=2.0)
    a.set_xlim(-2, 82)
    a.set_xlabel("Shared entities (in 100 of 3,291)")
    a.set_yticks(ys, [NAMES[m] for m in order])
    _bold(a)
    _title(a, "a", "Seen in both incidents, and linked")
    hs = [Line2D([], [], marker="o", ls="", mfc="white", mec=MUTED, ms=4.6, label="seen in the evidence of both incidents"),
          Line2D([], [], marker="o", ls="", color=MUTED, ms=4.6, label="linked by the attacker"),
          Line2D([], [], color=INK, lw=1.0, label="(b) random guess")]
    b.set_xlim(0, 118)
    b.set_xlabel("Top match right among those seen (in 100)")
    _title(b, "b", "Matching by structure")
    fig.legend(handles=hs, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.01), fontsize=6.3, handletextpad=0.3,
               handlelength=1.2)
    fig.tight_layout(rect=(0, 0.06, 1, 1), w_pad=1.0)
    return save(fig, path)


# ---------- Figure 7: scaling ----------
def fig_scaling(summary, path):
    style()
    methods = ["b8", "b5s", "sliceseal_min"]
    fig, axes = plt.subplots(1, 4, figsize=(WIDTH, 2.35), gridspec_kw={"width_ratios": [1.25, 1.0, 1.0, 1.0]})
    L = summary[summary.factor == "length"]
    panels = [(axes[0], L, "bytes", 1 / 1000, "Events in the trace", "Evidence per question (kB)", "a", "Evidence size"),
              (axes[1], L, "verify_s", 1000, "Events in the trace", "Verification time (ms)", "b", "Verification"),
              (axes[2], summary[summary.factor == "branching"], "bytes", 1 / 1000, "Two-parent writes (share)",
               "Evidence at 2,000 events (kB)", "c", "Merges"),
              (axes[3], summary[summary.factor == "grant_density"], "bytes", 1 / 1000, "Approval density",
               "Evidence at 2,000 events (kB)", "d", "Approvals")]
    for ax, F, col, k, xl, yl, letter, title in panels:
        ax.yaxis.grid(True, color=GRID, lw=0.5)
        ax.set_axisbelow(True)
        for m in methods:
            g = F[F.method == m].sort_values("level")
            ax.plot(g.level, g[col] * k, color=colour(m), lw=2.2 if m == "sliceseal_min" else 1.5, marker="o",
                    ms=4.0 if m == "sliceseal_min" else 3.4, mec="white", mew=0.6, zorder=4 if m == "sliceseal_min" else 3)
        ax.set_xlabel(xl)
        ax.set_ylabel(yl)
        ax.set_ylim(bottom=0)
        ax.set_title(f"({letter}) {title}", loc="left", fontsize=7.0, fontweight="bold", pad=6)
    for m in methods:
        g = L[L.method == m].sort_values("level")
        v = float(g.bytes.iloc[-1]) / 1000
        axes[0].text(float(g.level.iloc[-1]) + 80, v, f"{v:,.0f}", va="center", ha="left", fontsize=6.0,
                     fontweight="bold" if m == "sliceseal_min" else "normal", color=DBLUE if m == "sliceseal_min" else INK)
    axes[0].set_xlim(right=3500)
    axes[2].set_xticks([0.1, 0.4, 0.7])
    axes[3].set_xticks([0.03, 0.09, 0.2])
    axes[1].set_xticks([1000, 2000, 3000])
    axes[0].set_xticks([1000, 2000, 3000])
    handles = [Line2D([], [], color=colour(m), lw=2.2 if m == "sliceseal_min" else 1.5, marker="o", ms=3.6, mec="white",
                      label=NAMES[m]) for m in ("sliceseal_min", "b8", "b5s")]
    leg = fig.legend(handles=handles, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 0.97), fontsize=6.6)
    leg.get_texts()[0].set_fontweight("bold")
    leg.get_texts()[0].set_color(BLUE)
    fig.tight_layout(w_pad=0.9)
    return save(fig, path)


# ---------- Figure 8: the language-model auditor ----------
def fig_llm(table, path):
    style()
    t = table.set_index("style")
    order = sorted(t.index, key=lambda s: t.loc[s, "accuracy"])
    order = [s for s in order if s != "SliceSeal"] + ["SliceSeal"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.6), sharey=True, gridspec_kw={"width_ratios": [1.0, 1.15]})
    ys = np.arange(len(order))[::-1]
    for ax in (a, b):
        _band(ax, ys[order.index("SliceSeal")])
        _xgrid(ax)
    for y, s in zip(ys, order):
        v = 100 * float(t.loc[s, "accuracy"])
        a.barh(y, v, height=0.62, color=colour(s) if s in ("SliceSeal", "B5s") else GREY, zorder=3)
        _label(a, v, y, f"{v:.1f}", s, dx=1.5)
    a.axvline(50, color=INK, lw=0.7, ls=(0, (3, 2)), zorder=2)
    a.text(50.8, ys[0] + 0.62, "coin toss", fontsize=5.8, color=MUTED, ha="left", va="center")
    a.set_ylim(ys[-1] - 0.6, ys[0] + 0.95)
    a.set_xlim(0, 100)
    a.set_xlabel("Verdicts correct (in 100 traces)")
    a.set_yticks(ys, [NAMES[s] for s in order])
    _bold(a)
    _title(a, "a", "Accuracy of the model auditor")
    for y, s in zip(ys, order):
        fc, fa = 100 * float(t.loc[s, "false_clearance"]), 100 * float(t.loc[s, "false_accusation"])
        b.plot([fc, fa], [y, y], color=GREY, lw=1.6, alpha=0.45, solid_capstyle="round", zorder=2)
        b.scatter([fc], [y], s=30, color=BAD_R, marker="o", edgecolor="white", linewidth=0.6, zorder=4)
        b.scatter([fa], [y], s=28, color=BAD_V, marker="s", edgecolor="white", linewidth=0.6, zorder=4)
        if s == "SliceSeal":
            for v, dx in ((fc, 0), (fa, 0)):
                b.text(v, y + 0.42, f"{v:.1f}", ha="center", va="bottom", fontsize=6.0, fontweight="bold", color=DBLUE, zorder=6)
    b.set_xlim(-3, 103)
    b.set_xlabel("Errors (in 100 traces of that kind)")
    _title(b, "b", "The two kinds of error")
    hs = [Line2D([], [], marker="o", ls="", color=BAD_R, ms=4.6, label="violation judged clean"),
          Line2D([], [], marker="s", ls="", color=BAD_V, ms=4.2, label="clean judged a violation")]
    b.legend(handles=hs, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, fontsize=6.0, handletextpad=0.2)
    fig.tight_layout(w_pad=1.0)
    return save(fig, path)


# ---------- Figure 9: workflows sampled with no twin filter ----------
def fig_unconditioned(table, path):
    style()
    order = ["B2", "B2c", "B2p", "B5s", "B8", "SliceSeal-M"]
    order = [m for m in order if m in set(table["method"])]
    T = table.set_index(["method", "truth"])
    fig, ax = plt.subplots(figsize=(WIDTH, 2.25))
    ys = np.arange(len(order))[::-1]
    _band(ax, ys[-1])
    _xgrid(ax)
    parts = [("clean", "correct", "clean history judged clean", "#7fcf98", None),
             ("violation", "correct", "violation judged a violation", OK_G, None),
             ("clean", "wrong", "clean history judged a violation", BAD_V, "\\\\\\\\\\\\"),
             ("violation", "wrong", "violation judged clean", BAD_R, "//////"),
             (None, "undecided", "undecided", LIGHT, None)]
    for y, m in zip(ys, order):
        left = 0.0
        for truth, kind, lab, c, h in parts:
            if truth is None:
                v = sum(float(T.loc[(m, tr), "n"]) * (1 - float(T.loc[(m, tr), "decided"])) for tr in ("clean", "violation"))
            else:
                n, dec, cor = (float(T.loc[(m, truth), k]) for k in ("n", "decided", "correct"))
                v = n * cor if kind == "correct" else n * (dec - cor)
            if v > 0:
                ax.barh(y, v, left=left, height=0.64, color=c if h is None else "white", edgecolor=c if h else "white",
                        hatch=h, lw=0.6, zorder=3)
            left += v
        tot = sum(float(T.loc[(m, tr), "n"]) * float(T.loc[(m, tr), "correct"]) for tr in ("clean", "violation"))
        ax.text(1015, y, f"{tot:,.0f}", va="center", ha="left", fontsize=6.4,
                fontweight="bold", color=DBLUE if m == "SliceSeal-M" else INK)
    ax.text(1015, ys[0] + 0.85, "right", va="center", ha="left", fontsize=6.0, color=MUTED, fontweight="bold")
    ax.set_xlim(0, 1000)
    ax.set_yticks(ys, [NAMES[m] for m in order])
    _bold(ax)
    ax.set_xlabel("Workflows (1,000 sampled with no twin filter: 690 clean, 310 with a violation)")
    handles = [Patch(fc=c if h is None else "white", ec=c if h else c, hatch=h, label=lab) for _, _, lab, c, h in parts]
    ax.legend(handles=handles, ncol=3, loc="lower center", bbox_to_anchor=(0.45, 1.0), fontsize=6.2, handlelength=1.5)
    fig.tight_layout()
    return save(fig, path)
