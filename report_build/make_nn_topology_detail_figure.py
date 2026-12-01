"""Detailed, vertical Seq2Point topology with per-layer parameters and attention internals."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path("NILM/report_build/figs_report")
OUT.mkdir(parents=True, exist_ok=True)

TEXT = "#16324f"
EDGE = "#2f4f6f"
ARROW = "#4d6075"
BLUE = "#dce8f4"
LIGHT = "#eef4fa"
GREEN = "#e6f2ea"
AMBER = "#fdf3e3"


def stage(ax, x, y, w, h, title, lines, fc):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.006,rounding_size=0.012",
            linewidth=1.15, edgecolor=EDGE, facecolor=fc,
        )
    )
    ax.text(x + w / 2, y + h * 0.70, title, ha="center", va="center",
            fontsize=8.0, weight="bold", color=TEXT)
    ax.text(x + w / 2, y + h * 0.30, lines, ha="center", va="center",
            fontsize=6.9, color=TEXT, linespacing=1.15)


def arrow(ax, x, y1, y2):
    ax.add_patch(FancyArrowPatch((x, y1), (x, y2), arrowstyle="-|>",
                                 mutation_scale=9, linewidth=1.0, color=ARROW))


fig, ax = plt.subplots(figsize=(8.6, 11.2), dpi=300)
fig.patch.set_facecolor("white")
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")

ax.text(0.25, 0.992, "(a) Baseline Seq2Point\n30.7 M parameters, N-to-1", ha="center", va="top",
        fontsize=9.6, weight="bold", color=TEXT, linespacing=1.2)
ax.text(0.75, 0.992, "(b) Temporal-attention Seq2Point\n9.8 M parameters, N-to-1", ha="center", va="top",
        fontsize=9.6, weight="bold", color=TEXT, linespacing=1.2)

left = [
    ("Input", "1 × 599 aggregate-power window", LIGHT),
    ("Conv1d 1 → 30", "k = 5, padding = 2, ReLU\noutput 30 × 599", BLUE),
    ("Conv1d 30 → 30", "k = 5, padding = 2, ReLU\noutput 30 × 599", BLUE),
    ("Conv1d 30 → 40", "k = 5, padding = 2, ReLU\noutput 40 × 599", BLUE),
    ("Conv1d 40 → 50", "k = 5, padding = 2, ReLU\noutput 50 × 599", BLUE),
    ("Conv1d 50 → 50", "k = 5, padding = 2, ReLU\noutput 50 × 599", BLUE),
    ("Dropout 0.2", "regularisation only", LIGHT),
    ("Flatten", "50 × 599 = 29,950", GREEN),
    ("FC 1024", "ReLU", GREEN),
    ("FC 1", "linear", GREEN),
    ("Output", "1 × 1 appliance power (W)", LIGHT),
]
right = [
    ("Input", "1 × 599 aggregate-power window", LIGHT),
    ("Stem Conv1d 1 → 32", "k = 5, padding = 2, ReLU\noutput 32 × 599", BLUE),
    ("4 × DilatedBlock 32 → 32", "k = 5, d = 1 / 2 / 4 / 8\nresidual: ReLU(conv(x)) + x", BLUE),
    ("Channel SE", "GAP → FC 32→4, ReLU\n→ FC 4→32, Sigmoid\nchannel weights × feature map", AMBER),
    ("Temporal attention", "Conv1d 32→1, k = 1\nsoftmax over 599 → weights 1 × 599\nweights ⊗ feature → × 599", AMBER),
    ("Flatten", "32 × 599 = 19,168", GREEN),
    ("FC 512", "ReLU", GREEN),
    ("FC 1", "linear", GREEN),
    ("Output", "1 × 1 appliance power (W)", LIGHT),
]

# Leave space at the top for the panel titles.
top = 0.935
bottom = 0.105
for x, items in [(0.015, left), (0.515, right)]:
    n = len(items)
    gap = 0.012
    h = (top - bottom - gap * (n - 1)) / n
    y = top
    for i, (title, lines, color) in enumerate(items):
        stage(ax, x, y - h, 0.27, h, title, lines, color)
        if i < n - 1:
            arrow(ax, x + 0.27 / 2, y - h - 0.002, y - h - gap + 0.002)
        y -= h + gap

# Attention group labels.
for label, yy in [("Encoder", 0.78), ("Disaggregator", 0.52), ("Decoder", 0.25)]:
    ax.text(0.505, yy, label, ha="right", va="center", fontsize=7.5,
            color="#4d6075", style="italic")

ax.text(
    0.5, 0.018,
    "Shapes omit batch B. Baseline: five Conv1D layers (all k=5) with ReLU,\n"
    "then Dropout 0.2 → Flatten 29,950 → FC 1024 → FC 1.\n"
    "Attention: 32-channel stem → four residual dilated blocks (k=5, d=1/2/4/8)\n"
    "→ channel SE (32→4→32) → temporal attention (Conv1d 32→1, k=1, softmax\n"
    "over 599, scale by 599) → Flatten 19,168 → FC 512 → FC 1.",
    ha="center", va="bottom", fontsize=6.7, color="#3b4a5a", linespacing=1.25,
)

fig.savefig(OUT / "fig_nn_topology_detail.png", bbox_inches="tight",
            facecolor="white", dpi=300)
fig.savefig(OUT / "fig_nn_topology_detail.pdf", bbox_inches="tight",
            facecolor="white")
print("wrote", OUT / "fig_nn_topology_detail.png")
