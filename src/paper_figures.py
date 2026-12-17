"""Explanatory figures of the paper: the framework (Fig. 1), the two-sided failure on one twin pair (Fig. 2) and the proof
rules (Fig. 3). Drawn from simple icons in the house style of the series (numbered colour panels, a key row), saved at
600 dpi (PNG) and as vector PDF. They read no results. Each function records the pairs of text labels that overlap;
make_all fails if there are any."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.patches import Arc, Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle, Wedge  # noqa: E402

INK, MUTED = "#191919", "#5c5c5c"
WHITE, LGREY, GREY = "#ffffff", "#e6e6e6", "#8a8a8a"
BLUE, DBLUE, LBLUE = "#257de0", "#0b4fa0", "#dce9fa"
CYAN, DCYAN, LCYAN = "#0e8fa3", "#0b5f6c", "#dff2f5"
GREEN, DGREEN, LGREEN = "#00a37a", "#04704f", "#dff5ee"
PURPLE, DPURPLE, LPURPLE = "#7c3aed", "#4c1d95", "#ece7fb"
AMBER, DAMBER, LAMBER = "#d98e04", "#7a5200", "#fdf1d4"
SLATE, DSLATE, LSLATE = "#546e7a", "#263238", "#eceff1"
RED, DRED, LRED = "#e03b2f", "#a3241b", "#fde6e3"
OK_G = "#1d8a36"
HILITE = "#ffd28f"
DPI = 600
WIDTH = 7.2

OVERLAPS: dict = {}


# ---------------------------------------------------------------- drawing primitives
def _rbox(ax, xy, w, h, fc, ec="none", lw=0.8, r=0.6, z=1, ls="-"):
    ax.add_patch(FancyBboxPatch(xy, w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))


def _arr(ax, a, b, color=INK, lw=1.0, ls="-", ms=7, z=4, rad=0.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw, linestyle=ls, zorder=z,
                                 shrinkA=0, shrinkB=0, connectionstyle=f"arc3,rad={rad}"))


def _txt(ax, x, y, s, fs=5.0, color=INK, ha="center", va="center", weight="normal", z=7, style="normal", family=None):
    kw = {"family": family} if family else {}
    return ax.text(x, y, s, fontsize=fs, color=color, ha=ha, va=va, weight=weight, zorder=z, linespacing=1.22, style=style, **kw)


def _panel(ax, x0, x1, y0, y1, num, title, fc, ec, fs=6.2, ls="-", border=None):
    _rbox(ax, (x0, y0), x1 - x0, y1 - y0, fc, ec=border or "none", lw=1.0, r=1.0, z=0, ls=ls)
    ax.add_patch(Circle((x0 + 2.2, y1 - 2.3), 1.45, fc=ec, ec="none", zorder=2))
    _txt(ax, x0 + 2.2, y1 - 2.3, num, fs=6.4, color=WHITE, weight="bold")
    _txt(ax, x0 + 4.2, y1 - 2.3, title, fs=fs, weight="bold", ha="left")


def _agent(ax, x, y, s=1.0, color=BLUE, z=5):
    """A small robot head: an agent."""
    _rbox(ax, (x - 1.5 * s, y - 1.1 * s), 3.0 * s, 2.3 * s, color, r=0.55 * s, z=z)
    for dx in (-0.62, 0.62):
        ax.add_patch(Circle((x + dx * s, y + 0.1 * s), 0.36 * s, fc=WHITE, ec="none", zorder=z + 1))
    ax.plot([x - 0.5 * s, x + 0.5 * s], [y - 0.62 * s, y - 0.62 * s], color=WHITE, lw=0.8, zorder=z + 1, solid_capstyle="round")
    ax.plot([x, x], [y + 1.2 * s, y + 1.75 * s], color=color, lw=0.9, zorder=z)
    ax.add_patch(Circle((x, y + 1.9 * s), 0.3 * s, fc=color, ec="none", zorder=z))


def _person(ax, x, y, s=1.0, color=BLUE, z=5):
    ax.add_patch(Circle((x, y + 1.6 * s), 0.95 * s, fc=color, ec="none", zorder=z))
    ax.add_patch(Wedge((x, y - 0.2 * s), 1.9 * s, 0, 180, fc=color, ec="none", zorder=z))


def _lock(ax, x, y, s=1.0, color=RED, z=8):
    ax.add_patch(Arc((x, y + 0.45 * s), 1.1 * s, 1.3 * s, theta1=0, theta2=180, color=color, lw=1.1 * s, zorder=z))
    ax.plot([x - 0.55 * s, x - 0.55 * s], [y + 0.1 * s, y + 0.45 * s], color=color, lw=1.1 * s, zorder=z)
    ax.plot([x + 0.55 * s, x + 0.55 * s], [y + 0.1 * s, y + 0.45 * s], color=color, lw=1.1 * s, zorder=z)
    _rbox(ax, (x - 0.85 * s, y - 0.75 * s), 1.7 * s, 1.0 * s, color, r=0.15 * s, z=z)


def _key(ax, x, y, s=1.0, color=CYAN, z=6):
    ax.add_patch(Circle((x - 1.1 * s, y), 0.65 * s, fc=WHITE, ec=color, lw=1.4 * s, zorder=z))
    ax.plot([x - 0.45 * s, x + 1.3 * s], [y, y], color=color, lw=1.4 * s, zorder=z, solid_capstyle="round")
    for dx in (0.75, 1.2):
        ax.plot([x + dx * s, x + dx * s], [y, y - 0.5 * s], color=color, lw=1.2 * s, zorder=z, solid_capstyle="round")


def _page(ax, x, y, w=2.6, h=3.2, ec=BLUE, fc=WHITE, lw=0.9, z=5, lines=3, hl=None):
    f = 0.6
    ax.add_patch(Polygon([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2 - f), (x + w / 2 - f, y + h / 2),
                          (x - w / 2, y + h / 2)], closed=True, fc=fc, ec=ec, lw=lw, zorder=z))
    top, bot = y + h / 2 - 0.9, y - h / 2 + 0.6
    for i in range(lines):
        yy = top - i * (top - bot) / max(lines - 1, 1)
        x0, x1 = x - w / 2 + 0.4, x + w / 2 - 0.4 - (0.5 if i == lines - 1 else 0)
        if hl == i:
            ax.add_patch(Rectangle((x0 - 0.1, yy - 0.32), x1 - x0 + 0.2, 0.64, fc=HILITE, ec="none", zorder=z + 1))
        ax.plot([x0, x1], [yy, yy], color=ec, lw=0.6, zorder=z + 2)


def _building(ax, x, y, s=1.0, color=SLATE, z=5):
    _rbox(ax, (x - 1.4 * s, y - 1.6 * s), 2.8 * s, 3.2 * s, WHITE, ec=color, lw=0.9, r=0.15, z=z)
    for i in range(3):
        for j in range(2):
            ax.add_patch(Rectangle((x - 0.95 * s + j * 1.15 * s, y + 0.7 * s - i * 0.95 * s), 0.75 * s, 0.55 * s, fc=color,
                                   ec="none", zorder=z + 1))
    ax.add_patch(Rectangle((x - 0.35 * s, y - 1.6 * s), 0.7 * s, 0.8 * s, fc=color, ec="none", zorder=z + 1))


def _check(ax, x, y, s=0.9, color=OK_G, z=8, lw=1.4):
    ax.plot([x - 0.5 * s, x - 0.1 * s, x + 0.6 * s], [y, y - 0.5 * s, y + 0.5 * s], color=color, lw=lw, zorder=z,
            solid_capstyle="round")


def _cross(ax, x, y, s=0.6, color=RED, z=8, lw=1.4):
    ax.plot([x - s, x + s], [y - s, y + s], color=color, lw=lw, zorder=z, solid_capstyle="round")
    ax.plot([x - s, x + s], [y + s, y - s], color=color, lw=lw, zorder=z, solid_capstyle="round")


def _seal(ax, x, y, r=1.6, color=AMBER, z=5):
    for sgn in (-1, 1):
        ax.add_patch(Polygon([(x + sgn * 0.9 * r / 1.6, y - r + 0.6), (x + sgn * 0.2 * r / 1.6, y - r - 1.4 * r / 1.6),
                              (x - sgn * 0.5 * r / 1.6, y - r + 0.6)], closed=True, fc=color, ec="none", zorder=z))
    ax.add_patch(Circle((x, y), r, fc=color, ec="none", zorder=z + 1))
    ax.add_patch(Circle((x, y), 0.72 * r, fc=WHITE, ec="none", zorder=z + 2))
    _check(ax, x, y, s=0.9 * r / 1.6, color=color, z=z + 3)


def _shield(ax, x, y, s=1.0, color=PURPLE, z=5):
    ax.add_patch(Polygon([(x - 1.6 * s, y + 1.5 * s), (x, y + 2.1 * s), (x + 1.6 * s, y + 1.5 * s), (x + 1.5 * s, y - 0.3 * s),
                          (x, y - 2.0 * s), (x - 1.5 * s, y - 0.3 * s)], closed=True, fc=color, ec="none", zorder=z))
    _check(ax, x, y + 0.1 * s, s=1.0 * s, color=WHITE, z=z + 1, lw=1.6)


def _tree(ax, x, y, s=1.0, color=CYAN, z=5):
    """A small Merkle tree: root, two inner nodes, four leaves."""
    root = (x, y + 2.2 * s)
    mids = [(x - 1.8 * s, y + 0.4 * s), (x + 1.8 * s, y + 0.4 * s)]
    leaves = [(x - 2.7 * s, y - 1.5 * s), (x - 0.9 * s, y - 1.5 * s), (x + 0.9 * s, y - 1.5 * s), (x + 2.7 * s, y - 1.5 * s)]
    for m in mids:
        ax.plot([root[0], m[0]], [root[1], m[1]], color=color, lw=0.8, zorder=z)
    for i, l in enumerate(leaves):
        m = mids[i // 2]
        ax.plot([m[0], l[0]], [m[1], l[1]], color=color, lw=0.8, zorder=z)
    ax.add_patch(Circle(root, 0.62 * s, fc=color, ec="none", zorder=z + 1))
    for m in mids:
        ax.add_patch(Circle(m, 0.5 * s, fc=WHITE, ec=color, lw=0.9, zorder=z + 1))
    for l in leaves:
        _rbox(ax, (l[0] - 0.5 * s, l[1] - 0.45 * s), 1.0 * s, 0.9 * s, WHITE, ec=color, lw=0.9, r=0.12, z=z + 1)


def _listcard(ax, x, y, w, title, n, color=CYAN, z=5, fs=4.6):
    """A committed list: a card with a title, entry lines and its count."""
    h = 2.5
    _rbox(ax, (x, y - h / 2), w, h, WHITE, ec=color, lw=0.8, r=0.35, z=z)
    ax.add_patch(Rectangle((x, y - h / 2), 0.5, h, fc=color, ec="none", zorder=z + 1))
    _txt(ax, x + 1.0, y + 0.45, title, fs=fs, ha="left", color=INK, z=z + 2)
    for k in range(min(n, 3)):
        ax.plot([x + 1.0 + k * 1.6, x + 2.2 + k * 1.6], [y - 0.55, y - 0.55], color=color, lw=1.0, zorder=z + 2)
    if n == 0:
        _txt(ax, x + 1.0, y - 0.55, "none", fs=fs - 0.3, ha="left", color=MUTED, z=z + 2)
    ax.add_patch(Circle((x + w - 0.9, y + 0.0), 0.72, fc=color, ec="none", zorder=z + 2))
    _txt(ax, x + w - 0.9, y + 0.0, str(n), fs=fs, color=WHITE, weight="bold", z=z + 3)


def _token(ax, x, y, text, fc=WHITE, ec=CYAN, color=DCYAN, fs=4.5, z=6, w=None):
    w = w or 0.62 * len(text) + 1.0
    _rbox(ax, (x - w / 2, y - 0.75), w, 1.5, fc, ec=ec, lw=0.7, r=0.7, z=z)
    _txt(ax, x, y, text, fs=fs, color=color, z=z + 1, family="DejaVu Sans Mono")


def _badge(ax, x, y, r, text, fc, color=WHITE, fs=5.4, ec="none"):
    ax.add_patch(Circle((x, y), r, fc=fc, ec=ec, lw=0.9, zorder=6))
    _txt(ax, x, y, text, fs=fs, color=color, weight="bold", z=7)


def _pill(ax, x, y, label, w=7.0, h=2.0, fc=WHITE, ec=INK, fs=5.0, z=5, color=INK, weight="normal"):
    _rbox(ax, (x - w / 2, y - h / 2), w, h, fc, ec=ec, lw=0.8, r=min(h / 2, 1.0), z=z)
    _txt(ax, x, y, label, fs=fs, color=color, z=z + 1, weight=weight)


def _keyrow(ax, items, y=2.4, fs=5.0, h=3.2):
    _rbox(ax, (0.5, y - h / 2), 99, h, "#f7f7f7", ec=LGREY, lw=0.6, r=0.5, z=0)
    for xk, col, lab in items:
        _rbox(ax, (xk, y - 0.65), 1.6, 1.3, col, r=0.2, z=6)
        _txt(ax, xk + 2.2, y, lab, fs=fs, ha="left")


def text_overlaps(fig, ax) -> list:
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    items = [(t, t.get_window_extent(renderer=r)) for t in ax.texts if t.get_text().strip()]
    bad = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i][1].overlaps(items[j][1]):
                bad.append((items[i][0].get_text()[:30], items[j][0].get_text()[:30]))
    return bad


def _canvas(h_in):
    plt.rcParams.update({"font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans", "axes.grid": False,
                         "pdf.fonttype": 42, "ps.fonttype": 42})
    ymax = 100.0 * h_in / WIDTH
    fig, ax = plt.subplots(figsize=(WIDTH, h_in))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    return fig, ax, ymax


def _finish(fig, ax, out_dir, name):
    OVERLAPS[name] = text_overlaps(fig, ax)
    fig.patch.set_facecolor(WHITE)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [out_dir / f"{name}.png", out_dir / f"{name}.pdf"]
    fig.savefig(paths[0], dpi=DPI, facecolor=WHITE)
    fig.savefig(paths[1], facecolor=WHITE)
    plt.close(fig)
    return [str(p) for p in paths]


# ---------------------------------------------------------------- Fig. 1: the framework
def fig_framework(out_dir):
    fig, ax, ymax = _canvas(4.45)
    T0, T1 = 23.6, ymax - 0.6
    P = {1: (0.5, 18.6), 2: (19.1, 43.6), 3: (44.1, 66.4), 4: (66.9, 84.4), 5: (84.9, 99.5)}
    _panel(ax, *P[1], T0, T1, "1", "Agents at work", LBLUE, BLUE)
    _panel(ax, *P[2], T0, T1, "2", "Seal once (harness)", LCYAN, CYAN)
    _panel(ax, *P[3], T0, T1, "3", "Select the slice", LAMBER, AMBER, border=RED, ls=(0, (3, 2)))
    _panel(ax, *P[4], T0, T1, "4", "Verify", LPURPLE, PURPLE)
    _panel(ax, *P[5], T0, T1, "5", "Verdict", LGREEN, GREEN)
    top = T1 - 6.4

    # ---- 1: agents pass a restricted document on and send it out
    _page(ax, 3.4, top - 0.6, w=2.8, h=3.4, ec=DRED, lines=3)
    _lock(ax, 4.6, top - 1.7, s=0.7, color=RED)
    _txt(ax, 3.4, top - 3.6, "restricted\ndocument", fs=4.6, color=DRED, va="top")
    _agent(ax, 9.6, top - 0.6, s=0.95, color=BLUE)
    _arr(ax, (5.3, top - 0.6), (7.6, top - 0.6), color=BLUE, lw=0.9, ms=6)
    _agent(ax, 15.2, top - 0.6, s=0.95, color=BLUE)
    _arr(ax, (11.4, top - 0.6), (13.4, top - 0.6), color=BLUE, lw=0.9, ms=6)
    _txt(ax, 12.4, top - 3.6, "read, write,\nhand over", fs=4.6, color=DBLUE, va="top")
    _page(ax, 15.2, top - 9.6, w=2.8, h=3.4, ec=BLUE, lines=3, hl=1)
    _txt(ax, 12.6, top - 9.6, "v9", fs=5.0, color=DBLUE, weight="bold", ha="right")
    _arr(ax, (15.2, top - 3.2), (15.2, top - 7.6), color=BLUE, lw=0.9, ms=6)
    _building(ax, 15.2, top - 18.2, s=1.0, color=SLATE)
    _arr(ax, (15.2, top - 11.6), (15.2, top - 16.2), color=RED, lw=1.0, ms=6)
    _txt(ax, 12.9, top - 13.9, "send", fs=4.6, color=DRED, ha="right")
    _txt(ax, 15.2, top - 21.6, "outside\nrecipient", fs=4.6, color=DSLATE, va="top")
    _person(ax, 4.4, top - 12.6, s=0.85, color=DAMBER)
    _txt(ax, 6.6, top - 11.6, "approver", fs=4.6, color=DAMBER, ha="left")
    _arr(ax, (4.4, top - 14.6), (4.4, top - 18.2), color=DAMBER, lw=0.8, ms=5)
    _rbox(ax, (1.4, top - 21.8), 10.2, 3.4, WHITE, ec=DAMBER, lw=0.8, r=0.4, z=5)
    _check(ax, 2.7, top - 20.1, s=0.75, color=DAMBER, lw=1.2)
    _txt(ax, 3.8, top - 20.1, "approves one\nversion for ext-A", fs=4.4, color=DAMBER, ha="left")
    _txt(ax, 9.6, top - 26.6, "the harness writes every step\nas a typed record", fs=4.6, color=DBLUE)

    # ---- 2: seal once
    x2 = 20.6
    _key(ax, x2 + 1.9, top + 0.2, s=0.85, color=DCYAN)
    _txt(ax, x2 + 4.4, top + 0.2, "a new key for each incident", fs=4.7, color=DCYAN, ha="left", weight="bold")
    _token(ax, x2 + 4.3, top - 2.8, "R-128", fc=LRED, ec=RED, color=DRED, w=5.2)
    _arr(ax, (x2 + 7.2, top - 2.8), (x2 + 9.2, top - 2.8), color=CYAN, lw=0.8, ms=5)
    _token(ax, x2 + 13.0, top - 2.8, "3f58a1…", w=6.8)
    _txt(ax, x2 + 17.6, top - 2.8, "keyed\ntokens", fs=4.6, color=DCYAN, ha="left")
    _tree(ax, x2 + 4.0, top - 9.4, s=0.95, color=CYAN)
    _txt(ax, x2 + 8.4, top - 8.6, "every event\nfingerprinted\nin one tree", fs=4.6, color=DCYAN, ha="left")
    _seal(ax, x2 + 19.0, top - 8.2, r=1.5, color=AMBER)
    _txt(ax, x2 + 19.0, top - 11.6, "signed\nmanifest", fs=4.6, color=DAMBER, va="top")
    _txt(ax, x2 + 0.5, top - 15.0, "complete lists, count included:", fs=4.7, color=DCYAN, ha="left", weight="bold")
    for i, (t, n) in enumerate((("every use of v9", 2), ("approvals for v9 to ext-A", 1), ("the event that made v9", 1),
                                ("every delivery to ext-A", 3))):
        _listcard(ax, x2 + 0.5, top - 17.9 - 2.95 * i, 21.6, t, n, color=CYAN)

    # ---- 3: select the slice (exporter, untrusted)
    x3 = 45.6
    _pill(ax, (P[3][0] + P[3][1]) / 2, top - 0.2, "audit question: restricted sources,\noutside recipients, time window",
          w=19.4, h=3.2, fs=4.5, ec=DPURPLE, color=DPURPLE)
    rows = ((RED, "violation proof", "one path to the delivery and\nthe complete, empty approval list"),
            (OK_G, "clean, forward", "open every use of every version\nreached from the restricted source"),
            (OK_G, "clean, backward", "open every delivery to the outside\nrecipients and their ancestry"))
    for i, (col, name, what) in enumerate(rows):
        yy = top - 5.6 - 5.4 * i
        _rbox(ax, (x3, yy - 2.4), 19.4, 4.8, WHITE, ec=col, lw=0.9, r=0.5, z=4)
        ax.add_patch(Rectangle((x3, yy - 2.4), 0.6, 4.8, fc=col, ec="none", zorder=5))
        _txt(ax, x3 + 1.4, yy + 1.35, name, fs=5.0, color=col, ha="left", weight="bold")
        _txt(ax, x3 + 1.4, yy - 0.75, what, fs=4.4, color=INK, ha="left")
    _txt(ax, (P[3][0] + P[3][1]) / 2, top - 21.0, "of the two clean certificates,\nsend the one that shows fewer events",
         fs=4.6, color=DAMBER, weight="bold")
    _person(ax, x3 + 1.6, top - 27.6, s=0.8, color=RED)
    _txt(ax, x3 + 4.2, top - 27.0, "untrusted: the exporter may drop,\nsplice or reuse records", fs=4.5, color=DRED,
         ha="left")

    # ---- 4: verify
    x4 = 68.2
    _shield(ax, (P[4][0] + P[4][1]) / 2, top - 0.4, s=1.25, color=PURPLE)
    checks = ("manifest matches the\ndigest sent to the auditor", "signature verifies", "every event is in the tree",
              "every opened list is\ncomplete (its count)", "a proof rule holds")
    for i, c in enumerate(checks):
        yy = top - 5.8 - 4.2 * i
        _check(ax, x4 + 0.8, yy, s=0.8, color=OK_G, lw=1.2)
        _txt(ax, x4 + 2.2, yy, c, fs=4.6, color=INK, ha="left")
    _txt(ax, (P[4][0] + P[4][1]) / 2, top - 27.2, "no policy engine,\nno trust in the exporter", fs=4.6, color=DPURPLE,
         weight="bold")

    # ---- 5: verdict
    cx5 = (P[5][0] + P[5][1]) / 2
    outs = ((RED, "violation", "with the path\nthe content took"), (OK_G, "clean", "with coverage of\nevery relevant copy"),
            (GREY, "incomplete", "evidence does not\nhold together"))
    for i, (col, lab, what) in enumerate(outs):
        yy = top - 2.0 - 8.4 * i
        _pill(ax, cx5, yy, lab, w=11.0, h=2.4, fc=col, ec=col, fs=5.4, color=WHITE, weight="bold")
        _txt(ax, cx5, yy - 3.3, what, fs=4.5, color=INK)

    # arrows between panels
    for x0, x1, yy in ((17.9, 20.0, top - 0.6), (42.9, 45.0, top - 8.2), (65.7, 67.6, top - 10.0), (83.7, 85.6, top - 10.0)):
        _arr(ax, (x0, yy), (x1, yy), color=INK, lw=1.0, ms=7, z=9)

    # ---- 6: what the auditor receives
    B0, B1 = 5.4, 22.6
    _panel(ax, 0.5, 99.5, B0, B1, "6", "What the auditor receives for one question", LSLATE, SLATE, fs=6.0)
    yc = 12.6
    n_cols, n_rows = 15, 4
    shown = {(1, 2), (4, 1), (6, 2), (9, 3), (12, 1), (13, 2)}
    for i in range(n_cols):
        for j in range(n_rows):
            on = (i, j) in shown
            _rbox(ax, (3.0 + i * 1.6, yc - 3.3 + j * 1.75), 1.25, 1.35, CYAN if on else "#cfd8dc", r=0.2, z=5)
    _lock(ax, 28.4, yc - 0.6, s=0.9, color=SLATE)
    _txt(ax, 15.0, yc - 5.4, "a few signed events of the incident; the rest stay hidden", fs=4.7, color=DSLATE)
    _arr(ax, (31.0, yc), (33.6, yc), color=SLATE, lw=1.0, ms=7)
    _token(ax, 46.2, yc + 1.6, "4fa75 read 40d87 (restricted)", w=21.6, fs=4.4)
    _token(ax, 46.2, yc - 1.0, "40d87 → b8719 → 9c81c → b6326", w=21.6, fs=4.4)
    _txt(ax, 46.2, yc - 4.6, "tokens only, never real names", fs=4.7, color=DSLATE)
    _arr(ax, (58.6, yc), (61.2, yc), color=SLATE, lw=1.0, ms=7)
    _txt(ax, 62.4, yc + 2.6, "incident 1", fs=4.6, color=DSLATE, ha="left", weight="bold")
    _token(ax, 74.0, yc + 2.6, "R-128 → 3f58a1…", w=10.4, fs=4.4)
    _txt(ax, 62.4, yc - 0.6, "incident 2", fs=4.6, color=DSLATE, ha="left", weight="bold")
    _token(ax, 74.0, yc - 0.6, "R-128 → a91c07…", w=10.4, fs=4.4)
    _cross(ax, 80.8, yc + 1.0, s=0.7, color=RED, lw=1.3)
    _txt(ax, 71.6, yc - 4.6, "a new key per incident: names\ndo not match across investigations", fs=4.6, color=DSLATE)
    _seal(ax, 87.6, yc + 0.4, r=1.6, color=AMBER)
    _txt(ax, 94.4, yc + 0.2, "the verdict\nand its proof,\nnothing more", fs=4.6, color=DAMBER)

    _keyrow(ax, [(2.0, BLUE, "agents"), (11.2, RED, "restricted content, attacker"), (30.8, CYAN, "harness seal (trusted)"),
                 (48.8, AMBER, "exporter (untrusted)"), (65.6, PURPLE, "verifier"), (75.4, GREEN, "verdict"),
                 (84.6, SLATE, "auditor's view")], y=2.4)
    return _finish(fig, ax, out_dir, "fig1_framework")


# ---------------------------------------------------------------- Fig. 2: the two-sided failure on one twin pair
def _event(ax, x, y, w, text, pos, hl=False, fs=4.6, z=5, mono=False):
    _rbox(ax, (x, y - 1.25), w, 2.5, HILITE if hl else WHITE, ec=GREY, lw=0.7, r=0.45, z=z)
    _txt(ax, x + w / 2 + 0.5, y, text, fs=fs, z=z + 1, family="DejaVu Sans Mono" if mono else None)
    ax.add_patch(Circle((x + 0.2, y + 1.25), 0.95, fc=SLATE, ec=WHITE, lw=0.6, zorder=z + 2))
    _txt(ax, x + 0.2, y + 1.25, pos, fs=3.9, color=WHITE, weight="bold", z=z + 3)


def fig_two_sided(out_dir):
    fig, ax, ymax = _canvas(2.95)
    top = ymax - 0.6
    _txt(ax, 1.0, top - 0.8, "One twin pair: the twins differ only in which version the approval names", fs=5.5, ha="left",
         weight="bold", color=MUTED)
    _txt(ax, 85.0, top - 0.8, "What each reader concludes", fs=5.5, weight="bold", color=MUTED)
    cols = (("placeholder\nchecker", 76.0), ("signed records,\napproval withheld", 85.6), ("SliceSeal", 95.0))
    for lab, x in cols:
        _txt(ax, x, top - 3.9, lab, fs=4.8, weight="bold", color=BLUE if lab == "SliceSeal" else INK)
    W = (12.4, 11.0, 12.6, 11.6)
    X0 = 14.6
    POS = ("12", "20", "31", "40")

    def row(y, fc, title, tcolor, icon, events, hl_idx=None, mono=False):
        _rbox(ax, (0.5, y - 3.6), 69.0, 7.2, fc, r=0.8, z=0)
        icon(y)
        _txt(ax, 6.3, y, title, fs=5.0, color=tcolor, weight="bold", ha="left")
        x = X0
        for k, (w, t) in enumerate(zip(W, events)):
            _event(ax, x, y, w, t, POS[k], hl=(k == hl_idx), mono=mono, fs=4.2 if mono else 4.6)
            if k < 3:
                _arr(ax, (x + w + 0.15, y), (x + w + 1.15, y), color=GREY, lw=0.7, ms=5)
            x += w + 1.3

    yV, yC, yP = top - 9.6, top - 18.0, top - 29.4
    row(yV, LRED, "Twin V\n(violation)", DRED, lambda y: _agent(ax, 3.2, y - 0.2, s=0.9, color=RED),
        ("read R-128, saved v1", "write v9 from v1", "approve v7 to ext-A", "send v9 to ext-A"), hl_idx=2)
    row(yC, LGREEN, "Twin C\n(clean)", DGREEN, lambda y: _agent(ax, 3.2, y - 0.2, s=0.9, color=OK_G),
        ("read R-128, saved v1", "write v9 from v1", "approve v9 to ext-A", "send v9 to ext-A"), hl_idx=2)
    _arr(ax, (24.0, yC - 3.7), (24.0, yP + 3.7), color=MUTED, lw=0.8, ms=6, ls=(0, (2, 1.5)))
    _txt(ax, 25.2, (yC + yP) / 2, "placeholder redaction: both twins become this same text", fs=4.7, color=MUTED,
         style="italic", ha="left")
    row(yP, LSLATE, "Placeholder\nview", DSLATE, lambda y: _page(ax, 3.2, y, w=2.6, h=3.4, ec=SLATE, lines=3),
        ("[AGENT] read [DOC]", "[AGENT] wrote [DOC]", "[AGENT] approved [DOC]", "[AGENT] sent [DOC]"), mono=True)

    for (lab, x) in cols:
        for y in (yV, yC):
            _rbox(ax, (x - 4.4, y - 3.3), 8.8, 6.6, WHITE, ec=LGREY, lw=0.6, r=0.6, z=1)
    _txt(ax, 76.0, yV + 1.4, "\"clean\"", fs=4.6)
    _cross(ax, 76.0, yV - 1.4, s=0.75)
    _txt(ax, 76.0, yC + 1.4, "\"clean\"", fs=4.6)
    _check(ax, 76.0, yC - 1.4, s=0.95)
    _txt(ax, 85.6, yV + 1.4, "\"violation\"", fs=4.6)
    _check(ax, 85.6, yV - 1.4, s=0.95)
    _txt(ax, 85.6, yC + 1.4, "\"violation\"", fs=4.6)
    _cross(ax, 85.6, yC - 1.4, s=0.75)
    _pill(ax, 95.0, yV + 1.5, "violation", w=7.8, h=1.9, fc=RED, ec=RED, fs=4.6, color=WHITE, weight="bold")
    _txt(ax, 95.0, yV - 1.5, "path + empty\napproval list", fs=4.1, color=DRED)
    _pill(ax, 95.0, yC + 1.5, "clean", w=7.8, h=1.9, fc=OK_G, ec=OK_G, fs=4.6, color=WHITE, weight="bold")
    _txt(ax, 95.0, yC - 1.5, "complete lists +\napproval at 31", fs=4.1, color=DGREEN)
    _rbox(ax, (71.2, yP - 3.6), 28.3, 7.2, "#f7f7f7", ec=LGREY, lw=0.6, r=0.8, z=0)
    _txt(ax, 85.35, yP, "One text cannot carry two verdicts, and a\nsignature on what is shown cannot prove\nwhat was left out.",
         fs=4.7, color=INK)
    ax.set_ylim(yP - 4.4, ymax)
    fig.set_size_inches(WIDTH, WIDTH * (ymax - yP + 4.4) / 100.0)
    return _finish(fig, ax, out_dir, "fig2_two_sided_failure")


# ---------------------------------------------------------------- Fig. 3: the proof rules
def _node(ax, x, y, t, ec=SLATE, fc=WHITE, r=1.6, fs=5.0, z=6, color=INK):
    ax.add_patch(Circle((x, y), r, fc=fc, ec=ec, lw=1.0, zorder=z))
    _txt(ax, x, y, t, fs=fs, z=z + 1, color=color)


def _sink(ax, x, y, t, ec=SLATE, z=6):
    _building(ax, x - 3.0, y, s=0.62, color=ec, z=z)
    _txt(ax, x - 1.6, y, t, fs=4.8, z=z + 1, ha="left")


def _link(ax, a, b, color, r=1.6, lw=1.3, ms=7):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = (dx ** 2 + dy ** 2) ** 0.5
    _arr(ax, (a[0] + r * dx / n, a[1] + r * dy / n), (b[0] - r * dx / n, b[1] - r * dy / n), color=color, lw=lw, ms=ms)


def _listbox(ax, x, y, w, title, body, col, dcol, icon=None):
    _rbox(ax, (x, y - 2.3), w, 4.6, WHITE, ec=col, lw=0.9, r=0.45, z=4, ls=(0, (3, 2)))
    _txt(ax, x + w / 2, y + 1.0, title, fs=4.4, color=dcol, weight="bold")
    _txt(ax, x + w / 2 + (0.8 if icon else 0), y - 1.0, body, fs=4.6, color=INK)
    if icon == "check":
        _check(ax, x + w / 2 - 3.6, y - 1.0, s=0.7, color=OK_G, lw=1.2)
    elif icon == "none":
        _cross(ax, x + w / 2 - 3.2, y - 1.0, s=0.55, color=RED, lw=1.2)


def fig_proof_rules(out_dir):
    fig, ax, ymax = _canvas(2.36)
    T0, T1 = 0.6, ymax - 0.6
    P = {1: (0.5, 33.0), 2: (33.5, 66.5), 3: (67.0, 99.5)}
    _panel(ax, *P[1], T0, T1, "a", "Violation proof", LRED, RED)
    _panel(ax, *P[2], T0, T1, "b", "Clean certificate, forward", LGREEN, OK_G)
    _panel(ax, *P[3], T0, T1, "c", "Clean certificate, backward", LCYAN, CYAN)
    top = T1 - 9.4

    # (a) violation: one signed path, the delivery and the complete, empty approval list
    _node(ax, 4.6, top, "R", ec=RED, fc=LRED, color=DRED)
    _node(ax, 11.4, top, "v1")
    _node(ax, 18.2, top, "v9")
    _sink(ax, 27.8, top, "ext-A")
    _link(ax, (4.6, top), (11.4, top), RED)
    _link(ax, (11.4, top), (18.2, top), RED)
    _arr(ax, (19.8, top), (23.6, top), color=RED, lw=1.3, ms=7)
    _txt(ax, 21.7, top + 1.7, "send", fs=4.4, color=DRED)
    _arr(ax, (26.2, top - 2.2), (26.2, top - 5.4), color=RED, lw=0.9, ms=6, ls=(0, (2, 1.5)))
    _listbox(ax, 17.6, top - 8.0, 14.4, "approvals for (v9, ext-A)", "count 0", RED, DRED, icon="none")
    _txt(ax, 2.0, top - 6.2, "signed events\non the path", fs=4.6, color=INK, ha="left")
    _txt(ax, 16.75, T0 + 4.0, "one path and one complete, empty approval\nlist prove the violation and show where", fs=4.7,
         color=DRED)

    # (b) forward: every use of every reached version is opened
    xb = 33.5
    R, V1, V2, V9 = (xb + 4.6, top - 2.4), (xb + 11.4, top + 0.6), (xb + 11.4, top - 5.4), (xb + 18.2, top + 0.6)
    _node(ax, *R, "R", ec=RED, fc=LRED, color=DRED)
    _node(ax, *V1, "v1")
    _node(ax, *V2, "v2")
    _node(ax, *V9, "v9")
    _sink(ax, xb + 28.8, top + 0.6, "ext-A")
    for a, b in ((R, V1), (R, V2), (V1, V9)):
        _link(ax, a, b, OK_G)
    _arr(ax, (V9[0] + 1.6, V9[1]), (xb + 24.6, top + 0.6), color=OK_G, lw=1.3, ms=7)
    _rbox(ax, (xb + 1.6, top - 8.0), 19.4, 11.0, "none", ec=OK_G, lw=0.9, r=0.6, z=2, ls=(0, (3, 2)))
    _txt(ax, xb + 11.3, top - 9.3, "every use of R, v1, v2, v9: lists opened", fs=4.4, color=DGREEN, weight="bold")
    _rbox(ax, (xb + 22.4, top - 6.8), 9.6, 4.0, WHITE, ec=OK_G, lw=0.9, r=0.45, z=4)
    _check(ax, xb + 24.0, top - 4.8, s=0.7, color=OK_G, lw=1.2)
    _txt(ax, xb + 25.0, top - 4.8, "approved\nat 31", fs=4.5, color=DGREEN, ha="left")
    _arr(ax, (xb + 27.2, top - 1.2), (xb + 27.2, top - 2.7), color=OK_G, lw=0.9, ms=6, ls=(0, (2, 1.5)))
    _txt(ax, xb + 16.5, T0 + 4.0, "walk forward from the restricted source: every\ndelivery found carries an earlier approval", fs=4.7,
         color=DGREEN)

    # (c) backward: every delivery to the forbidden recipients, then its approval or its whole ancestry
    xc = 67.0
    _sink(ax, xc + 6.6, top + 0.6, "ext-A")
    _sink(ax, xc + 6.6, top - 5.4, "ext-B")
    _rbox(ax, (xc + 1.6, top - 8.0), 9.2, 11.0, "none", ec=CYAN, lw=0.9, r=0.6, z=2, ls=(0, (3, 2)))
    _txt(ax, xc + 6.2, top - 9.3, "every delivery", fs=4.4, color=DCYAN, weight="bold")
    _node(ax, xc + 15.0, top + 0.6, "v9")
    _node(ax, xc + 15.0, top - 5.4, "v4")
    _node(ax, xc + 22.6, top - 5.4, "P", ec=GREY, fc="#f2f2f2")
    _arr(ax, (xc + 13.4, top + 0.6), (xc + 10.0, top + 0.6), color=CYAN, lw=1.3, ms=7)
    _arr(ax, (xc + 13.4, top - 5.4), (xc + 10.0, top - 5.4), color=CYAN, lw=1.3, ms=7)
    _link(ax, (xc + 22.6, top - 5.4), (xc + 15.0, top - 5.4), CYAN)
    _rbox(ax, (xc + 19.0, top - 1.4), 11.4, 4.0, WHITE, ec=OK_G, lw=0.9, r=0.45, z=4)
    _check(ax, xc + 20.6, top + 0.6, s=0.7, color=OK_G, lw=1.2)
    _txt(ax, xc + 21.6, top + 0.6, "approval for\n(v9, ext-A)", fs=4.5, color=DGREEN, ha="left")
    ax.plot([xc + 16.6, xc + 19.0], [top + 0.6, top + 0.6], color=OK_G, lw=0.9, ls=(0, (2, 1.5)), zorder=3)
    _txt(ax, xc + 26.0, top - 5.4, "public source,\nno restricted\nancestor", fs=4.3, color=MUTED, ha="left")
    _txt(ax, xc + 16.5, T0 + 4.0, "start from the deliveries: each is approved, or\nits whole ancestry stays outside the restricted set",
         fs=4.7, color=DCYAN)
    return _finish(fig, ax, out_dir, "fig3_proof_rules")


def make_all(out_dir) -> list:
    paths = fig_framework(out_dir) + fig_two_sided(out_dir) + fig_proof_rules(out_dir)
    bad = {k: v for k, v in OVERLAPS.items() if v}
    if bad:
        raise AssertionError(f"overlapping labels: {bad}")
    return paths
