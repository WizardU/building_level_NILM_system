"""Visual horizontal Seq2Point topology with 1D feature-map channel stacks."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

OUT = Path("NILM/report_build/figs_report")
OUT.mkdir(parents=True, exist_ok=True)

TEXT = "#16324f"
EDGE = "#2f4f6f"
ARROW = "#4d6075"
BLUE = "#4f8bc9"
GREEN = "#4f9d78"
LIGHT = "#eef4fa"
AMBER = "#fdf3e3"


def stack(ax, x, y, w, h, color, channels, title, sub):
    dx, dy = 0.006, 0.010
    for i in range(3, 0, -1):
        ax.add_patch(Rectangle((x + i * dx, y + i * dy), w, h, facecolor=color,
                               edgecolor=EDGE, lw=0.8, alpha=0.55 + 0.12 * i))
    ax.add_patch(Rectangle((x, y), w, h, facecolor="white", edgecolor=EDGE, lw=1.0))
    ax.text(x + w / 2, y + h * 0.58, f"{channels} ch", ha="center", va="center",
            fontsize=7.0, color=TEXT, weight="bold")
    ax.text(x + w / 2, y + h * 0.30, "×599", ha="center", va="center",
            fontsize=6.4, color=TEXT)
    ax.text(x + w / 2, y + h + 0.040, title, ha="center", va="bottom",
            fontsize=7.8, weight="bold", color=TEXT)
    ax.text(x + w / 2, y - 0.040, sub, ha="center", va="top", fontsize=6.2,
            color="#40546a", linespacing=1.1)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                 mutation_scale=10, lw=1.0, color=ARROW))


def box(ax, x, y, w, h, title, lines, fc=LIGHT, title_size=7.6, line_size=6.3):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.012",
                                fc=fc, ec=EDGE, lw=1.0))
    ax.text(x + w / 2, y + h * 0.70, title, ha="center", va="center",
            fontsize=title_size, weight="bold", color=TEXT)
    ax.text(x + w / 2, y + h * 0.30, "\n".join(lines), ha="center", va="center",
            fontsize=line_size, color=TEXT, linespacing=1.15)


def input_box(ax, x, y, w, h):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.012",
                                fc=LIGHT, ec=EDGE, lw=1.1))
    t = np.linspace(0, 1, 120)
    wave = 0.5 + 0.10 * np.sin(t * 18) + 0.25 * (t > 0.55) + 0.2 * (t > 0.78)
    ax.plot(x + 0.008 + (w - 0.016) * t, y + h * 0.55 + h * 0.20 * (wave - 0.7),
            color="#2f6fb0", lw=0.9)
    ax.plot([x + w / 2, x + w / 2], [y + h * 0.16, y + h * 0.84],
            color="#c46b2d", ls="--", lw=0.9)
    ax.text(x + w / 2, y + h + 0.030, "Input", ha="center", va="bottom",
            fontsize=8.2, weight="bold", color=TEXT)
    ax.text(x + w / 2, y + h * 0.82, "1 × 599", ha="center", va="center",
            fontsize=6.3, color=TEXT)


fig, ax = plt.subplots(figsize=(15.0, 8.4), dpi=300)
fig.patch.set_facecolor("white")
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")

fig.text(0.5, 0.985, "Seq2Point 1D-CNN topologies used in M2 — one N-to-1 model per appliance",
         ha="center", va="top", fontsize=14, weight="bold", color=TEXT)

# ---------------- (a) baseline ----------------
ax.text(0.02, 0.915, "(a) Baseline — 5 Conv1D + Dropout + 2-layer MLP (30.704 M parameters)",
        ha="left", va="center", fontsize=10.0, weight="bold", color=TEXT)
y = 0.59
h = 0.20
input_box(ax, 0.015, y, 0.065, h)
xs = [0.10, 0.20, 0.30, 0.40, 0.50]
chs = [30, 30, 40, 50, 50]
for i, (x, c) in enumerate(zip(xs, chs)):
    stack(ax, x, y, 0.068, h, BLUE, c, f"Conv1D-{i+1}", "k=5, s=1, p=2\nReLU")
    if i == 0:
        arrow(ax, 0.080, y + h / 2, 0.10 - 0.008, y + h / 2)
    if i < len(xs) - 1:
        arrow(ax, x + 0.068 + 0.008, y + h / 2, xs[i + 1] - 0.008, y + h / 2)

box(ax, 0.595, y, 0.085, h, "Dropout 0.2", ["Flatten", "29,950"], LIGHT)
arrow(ax, 0.50 + 0.068 + 0.008, y + h / 2, 0.595 - 0.008, y + h / 2)
box(ax, 0.700, y, 0.065, h, "FC 1024", ["ReLU"], GREEN)
box(ax, 0.785, y, 0.055, h, "FC 1", ["linear"], GREEN)
box(ax, 0.860, y, 0.075, h, "Output", ["1 × 1", "power (W)"], LIGHT)
arrow(ax, 0.680 + 0.006, y + h / 2, 0.700 - 0.006, y + h / 2)
arrow(ax, 0.765 + 0.006, y + h / 2, 0.785 - 0.006, y + h / 2)
arrow(ax, 0.840 + 0.006, y + h / 2, 0.860 - 0.006, y + h / 2)

# ---------------- (b) attention ----------------
ax.text(0.02, 0.445, "(b) Temporal-attention — Stem + 4 residual dilated blocks + SE + temporal attention (9.836 M parameters)",
        ha="left", va="center", fontsize=10.0, weight="bold", color=TEXT)
y2 = 0.13
h2 = 0.20
input_box(ax, 0.015, y2, 0.065, h2)
stack(ax, 0.10, y2, 0.068, h2, GREEN, 32, "Stem", "k=5, p=2\nReLU")
arrow(ax, 0.080, y2 + h2 / 2, 0.10 - 0.008, y2 + h2 / 2)
xs2 = [0.20, 0.30, 0.40, 0.50]
for i, d in enumerate([1, 2, 4, 8]):
    x = xs2[i]
    stack(ax, x, y2, 0.068, h2, GREEN, 32, f"Dilated-{i+1}", f"k=5, d={d}\np={2*d}\nReLU(conv(x))+x")
    if i == 0:
        arrow(ax, 0.10 + 0.068 + 0.008, y2 + h2 / 2, x - 0.008, y2 + h2 / 2)
    else:
        arrow(ax, xs2[i - 1] + 0.068 + 0.008, y2 + h2 / 2, x - 0.008, y2 + h2 / 2)

box(ax, 0.585, y2 - 0.03, 0.145, h2 + 0.06, "Dual attention", [
    "Channel SE:",
    "GAP 32 → FC 32→4 → ReLU",
    "→ FC 4→32 → Sigmoid → ×",
    "Temporal attention:",
    "Conv1D 32→1, k=1 → Softmax",
    "a: 1×599 → x ⊙ a × 599",
], AMBER, title_size=7.3, line_size=5.9)
arrow(ax, 0.50 + 0.068 + 0.008, y2 + h2 / 2, 0.585 - 0.008, y2 + h2 / 2)

box(ax, 0.735, y2, 0.068, h2, "Dropout 0.2", ["Flatten", "19,168"], LIGHT)
box(ax, 0.815, y2, 0.058, h2, "FC 512", ["ReLU"], GREEN)
box(ax, 0.885, y2, 0.048, h2, "FC 1", ["linear"], GREEN)
box(ax, 0.945, y2, 0.050, h2, "Output", ["1×1"], LIGHT, title_size=6.6, line_size=5.8)
arrow(ax, 0.725 + 0.006, y2 + h2 / 2, 0.735 - 0.006, y2 + h2 / 2)
arrow(ax, 0.803 + 0.006, y2 + h2 / 2, 0.815 - 0.006, y2 + h2 / 2)
arrow(ax, 0.873 + 0.006, y2 + h2 / 2, 0.885 - 0.006, y2 + h2 / 2)
arrow(ax, 0.933 + 0.006, y2 + h2 / 2, 0.945 - 0.006, y2 + h2 / 2)

fig.text(0.5, 0.012,
         "Shapes omit batch B. Input is the z-scored 1 × 599 aggregate-power window (6 s sampling). "
         "Baseline: five Conv1D layers (k=5, s=1, p=2) → Dropout 0.2 → Flatten 29,950 → FC 1024 → FC 1. "
         "Attention: Stem 1→32 → 4 dilated blocks (32→32, k=5, d=1/2/4/8, residual: ReLU(conv(x)) + x) → "
         "Channel SE 32→4→32 → temporal attention (Conv1D 32→1, k=1, softmax over 599, ×599) → "
         "Dropout 0.2 → Flatten 19,168 → FC 512 → FC 1.",
         ha="center", va="bottom", fontsize=6.2, color="#3b4a5a")

fig.savefig(OUT / "fig_nn_visual_topology.png", bbox_inches="tight", facecolor="white", dpi=300)
fig.savefig(OUT / "fig_nn_visual_topology.pdf", bbox_inches="tight", facecolor="white")
print("wrote", OUT / "fig_nn_visual_topology.png")

