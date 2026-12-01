"""Top-down rendering of an intersection snapshot (vehicles coloured by speed, signal heads per approach)."""
from __future__ import annotations
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from . import config as C
from .sim import GREEN, YELLOW

HALF = 2.5  # half-size of the intersection box (cells)


def _xy(a, lane, pos):
    d = HALF + (C.L_CELLS - pos)          # distance from centre
    off = lane + 0.5                      # left-hand traffic (India)
    return {0: (off, d), 1: (d, -off), 2: (-off, -d), 3: (-d, off)}[a]


def render_frame(snap, title=""):
    fig, ax = plt.subplots(figsize=(6.2, 6.2))
    R = HALF + C.L_CELLS
    ax.add_patch(Rectangle((-R, -2.6), 2 * R, 5.2, color="#d9d9d9", zorder=0))
    ax.add_patch(Rectangle((-2.6, -R), 5.2, 2 * R, color="#d9d9d9", zorder=0))
    ax.add_patch(Rectangle((-HALF, -HALF), 2 * HALF, 2 * HALF, color="#bdbdbd", zorder=1))
    for a, v, p, vel in snap["vehicles"]:
        pass
    for a, lane, pos, vel in snap["vehicles"]:
        x, y = _xy(a, lane, pos)
        col = "#d62728" if vel == 0 else ("#ff9f1c" if vel == 1 else "#2ca02c")
        w, h = (0.8, 0.5) if a in (1, 3) else (0.5, 0.8)
        ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, color=col, zorder=3))
    lamp = {0: (2.9, HALF + 1.2), 1: (HALF + 1.2, -2.9), 2: (-2.9, -HALF - 1.2), 3: (-HALF - 1.2, 2.9)}
    for a, (x, y) in lamp.items():
        g = snap["signal"] == GREEN and a in C.PHASE_APPROACHES[snap["phase"]]
        c = "#2ca02c" if g else ("#ffbf00" if snap["signal"] == YELLOW and a in C.PHASE_APPROACHES[snap["phase"]] else "#d62728")
        ax.add_patch(Circle((x, y), 0.6, color=c, zorder=4))
        ax.text(x * 1.5 if abs(x) > 3 else x + (1.4 if x > 0 else -1.4), y * 1.0 + (1.6 if y > 0 else -1.6) * (abs(y) < 3),
                f"{C.APPROACHES[a]} (+{snap['pending'][a]})", ha="center", fontsize=8)
    ax.set_xlim(-R, R); ax.set_ylim(-R, R); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"{title}  t = {snap['t']} s", fontsize=11)
    return fig
