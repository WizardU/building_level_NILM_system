"""Generate a clear, two-panel model-topology figure for the FYP-042 progress report."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path("NILM/report_build/figs_report/model_architecture.png")
OUT.parent.mkdir(parents=True, exist_ok=True)

EDGE = "#2f4f6f"
TEXT = "#16324f"
ARROW = "#54657a"


def stage(ax, y, height, title, body, color):
    """Draw one stage box in a vertical pipeline; y is the bottom edge."""
    x, width = 0.10, 0.80
    ax.add_patch(
        FancyBboxPatch(
            (x, y), width, height,
            boxstyle="round,pad=0.008,rounding_size=0.020",
            linewidth=1.25, edgecolor=EDGE, facecolor=color,
        )
    )
    ax.text(
        0.5, y + height * 0.66, title,
        ha="center", va="center", fontsize=10.5, weight="bold", color=TEXT,
    )
    ax.text(
        0.5, y + height * 0.28, body,
        ha="center", va="center", fontsize=8.2, color=TEXT, linespacing=1.25,
    )


def down_arrow(ax, y_from, y_to):
    ax.add_patch(
        FancyArrowPatch(
            (0.5, y_from), (0.5, y_to), arrowstyle="-|>",
            mutation_scale=13, linewidth=1.25, color=ARROW,
        )
    )


fig, axes = plt.subplots(1, 2, figsize=(13.0, 9.4), dpi=300,
                         gridspec_kw={"wspace": 0.08})
fig.patch.set_facecolor("white")

# (a) Baseline: 6 stages, top-down.
ax = axes[0]
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.text(
    0.5, 0.975, "(a) Baseline Seq2Point 1D-CNN  —  30.7 M parameters",
    ha="center", va="top", fontsize=11.5, weight="bold", color=TEXT,
)
baseline = [
    ("Input", "1 × 599 window\n(6 s samples)", "#e8f0f8"),
    ("Conv1D × 5", "k = 5 · 30 → 50 channels\nReLU + Dropout", "#dce8f4"),
    ("Flatten", "50 × 599 = 29,950", "#e8f0f8"),
    ("FC 1024", "ReLU", "#dce8f4"),
    ("FC 1", "linear", "#e8f0f8"),
    ("Output", "appliance power (W)", "#dce8f4"),
]
y, h, step = 0.805, 0.090, 0.142
for i, (title, body, color) in enumerate(baseline):
    stage(ax, y, h, title, body, color)
    if i < len(baseline) - 1:
        down_arrow(ax, y - 0.006, y - step + h + 0.006)
    y -= step

# (b) Temporal attention: 9 stages, top-down.
ax = axes[1]
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.text(
    0.5, 0.975, "(b) Temporal-attention Seq2Point  —  9.8 M parameters",
    ha="center", va="top", fontsize=11.5, weight="bold", color=TEXT,
)
attention = [
    ("Input", "1 × 599 window\n(6 s samples)", "#e8f0f8"),
    ("Stem Conv1D", "k = 5 · 32 channels\nReLU", "#dce8f4"),
    ("DilatedBlock × 4", "k = 5 · dilation 1 / 2 / 4 / 8\nresidual + ReLU", "#dce8f4"),
    ("Channel SE", "32 → 8 → 32\nsigmoid", "#e8f0f8"),
    ("Temporal attention", "k = 1 · softmax over 599 steps", "#e8f0f8"),
    ("Flatten", "32 × 599 = 19,168", "#dce8f4"),
    ("FC 512", "ReLU", "#dce8f4"),
    ("FC 1", "linear", "#e8f0f8"),
    ("Output", "appliance power (W)", "#dce8f4"),
]
y, h, step = 0.835, 0.064, 0.099
for i, (title, body, color) in enumerate(attention):
    stage(ax, y, h, title, body, color)
    if i < len(attention) - 1:
        down_arrow(ax, y - 0.006, y - step + h + 0.006)
    y -= step

plt.savefig(OUT, bbox_inches="tight", facecolor="white", dpi=300)
print(f"wrote {OUT}")
