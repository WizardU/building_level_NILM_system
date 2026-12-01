"""Large, advisor-friendly block diagram of the project's Seq2Point 1D-CNN."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT_DIR = Path("NILM/report_build/figs_report")
OUT_DIR.mkdir(parents=True, exist_ok=True)

EDGE = "#2f4f6f"
TEXT = "#16324f"
ARROW = "#4d6075"
BLUE = "#dce8f4"
LIGHT = "#eef4fa"


def rounded(ax, x, y, w, h, fc, ec=EDGE, lw=1.2, ls="-"):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.006,rounding_size=0.015",
            linewidth=lw, edgecolor=ec, facecolor=fc, linestyle=ls,
        )
    )


def pill(ax, x, y, w, h, title, body):
    rounded(ax, x, y, w, h, BLUE)
    ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center",
            fontsize=8.4, weight="bold", color=TEXT)
    ax.text(x + w / 2, y + h * 0.28, body, ha="center", va="center",
            fontsize=7.0, color=TEXT, linespacing=1.15)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(
        FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                        mutation_scale=12, linewidth=1.25, color=ARROW)
    )


fig, axes = plt.subplots(2, 1, figsize=(10.2, 8.0), dpi=300,
                         gridspec_kw={"hspace": 0.22})
fig.patch.set_facecolor("white")

# Macro labels once at the top.
fig.text(0.075, 0.965, "Input layer", ha="center", va="center",
         fontsize=12, weight="bold", color=TEXT)
fig.text(0.515, 0.965, "Hidden layers", ha="center", va="center",
         fontsize=12, weight="bold", color=TEXT)
fig.text(0.925, 0.965, "Output layer", ha="center", va="center",
         fontsize=12, weight="bold", color=TEXT)

# (a) baseline.
ax = axes[0]
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.text(0.02, 0.92, "(a) Baseline — 5-layer 1D-CNN, 30.7 M parameters",
        ha="left", va="center", fontsize=10.5, weight="bold", color=TEXT)

rounded(ax, 0.015, 0.32, 0.105, 0.30, LIGHT)
ax.text(0.0675, 0.54, "Input", ha="center", va="center", fontsize=9.5,
        weight="bold", color=TEXT)
ax.text(0.0675, 0.40, "1 × 599\nwindow", ha="center", va="center",
        fontsize=8.5, color=TEXT)

rounded(ax, 0.225, 0.10, 0.555, 0.72, "#f8fbfe", lw=1.5, ls="--")
ax.text(0.5025, 0.77, "Hidden layers", ha="center", va="center",
        fontsize=9.5, weight="bold", color=TEXT)
pill(ax, 0.245, 0.39, 0.135, 0.22, "5 × Conv1D", "k = 5\n30 → 50")
pill(ax, 0.405, 0.39, 0.115, 0.22, "Flatten", "50 × 599\n= 29,950")
pill(ax, 0.545, 0.39, 0.105, 0.22, "FC 1024", "ReLU")
pill(ax, 0.675, 0.39, 0.085, 0.22, "FC 1", "linear")
for x1, x2 in [(0.38, 0.405), (0.52, 0.545), (0.65, 0.675)]:
    arrow(ax, x1 + 0.008, 0.50, x2 - 0.008, 0.50)

rounded(ax, 0.865, 0.32, 0.12, 0.30, LIGHT)
ax.text(0.925, 0.54, "Output", ha="center", va="center", fontsize=9.5,
        weight="bold", color=TEXT)
ax.text(0.925, 0.40, "appliance\npower (W)", ha="center", va="center",
        fontsize=8.5, color=TEXT)
arrow(ax, 0.12, 0.47, 0.225, 0.47)
arrow(ax, 0.78, 0.47, 0.865, 0.47)

# (b) temporal attention.
ax = axes[1]
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.text(0.02, 0.92, "(b) Temporal-attention — 9.8 M parameters",
        ha="left", va="center", fontsize=10.5, weight="bold", color=TEXT)

rounded(ax, 0.015, 0.32, 0.105, 0.30, LIGHT)
ax.text(0.0675, 0.54, "Input", ha="center", va="center", fontsize=9.5,
        weight="bold", color=TEXT)
ax.text(0.0675, 0.40, "1 × 599\nwindow", ha="center", va="center",
        fontsize=8.5, color=TEXT)

rounded(ax, 0.225, 0.10, 0.600, 0.72, "#f8fbfe", lw=1.5, ls="--")
ax.text(0.525, 0.77, "Hidden layers", ha="center", va="center",
        fontsize=9.5, weight="bold", color=TEXT)
pill(ax, 0.245, 0.39, 0.075, 0.22, "Stem", "32 ch, k5")
pill(ax, 0.333, 0.39, 0.100, 0.22, "Dilated ×4", "d=1/2/4/8")
pill(ax, 0.446, 0.39, 0.075, 0.22, "SE", "32→8→32")
pill(ax, 0.534, 0.39, 0.085, 0.22, "Attention", "softmax")
pill(ax, 0.632, 0.39, 0.070, 0.22, "Flatten", "19,168")
pill(ax, 0.715, 0.39, 0.060, 0.22, "FC512", "ReLU")
pill(ax, 0.788, 0.39, 0.040, 0.22, "FC1", "linear")
for x1, x2 in [(0.320, 0.333), (0.433, 0.446), (0.521, 0.534), (0.619, 0.632),
               (0.702, 0.715), (0.775, 0.788)]:
    arrow(ax, x1 + 0.003, 0.50, x2 - 0.003, 0.50)

rounded(ax, 0.865, 0.32, 0.12, 0.30, LIGHT)
ax.text(0.925, 0.54, "Output", ha="center", va="center", fontsize=9.5,
        weight="bold", color=TEXT)
ax.text(0.925, 0.40, "appliance\npower (W)", ha="center", va="center",
        fontsize=8.5, color=TEXT)
arrow(ax, 0.12, 0.47, 0.225, 0.47)
arrow(ax, 0.825, 0.47, 0.865, 0.47)

fig.text(
    0.5, 0.018,
    "All five appliance-specific models share the topology of the chosen variant; each model outputs one appliance power scalar. "
    "Input windows are 599 samples of aggregate power, z-scored on the training split.",
    ha="center", va="bottom", fontsize=8.0, color="#3b4a5a",
)

fig.savefig(OUT_DIR / "fig_model_architecture_large.png", bbox_inches="tight",
            facecolor="white", dpi=300)
fig.savefig(OUT_DIR / "fig_model_architecture_large.pdf", bbox_inches="tight",
            facecolor="white")
print("wrote", OUT_DIR / "fig_model_architecture_large.png")
