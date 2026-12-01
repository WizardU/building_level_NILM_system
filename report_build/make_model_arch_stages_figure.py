"""Large encoder / disaggregator / decoder figure for the project Seq2Point models."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT_DIR = Path("NILM/report_build/figs_report")
OUT_DIR.mkdir(parents=True, exist_ok=True)

EDGE = "#2f4f6f"
TEXT = "#16324f"
ARROW = "#4d6075"
BLUE = "#dce8f4"
LIGHT = "#eef4fa"
GREEN = "#e6f2ea"
AMBER = "#fdf3e3"


def panel(ax, x, y, w, h, title, lines, fc, title_size=10.0, line_size=8.2):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.008,rounding_size=0.018",
            linewidth=1.25, edgecolor=EDGE, facecolor=fc,
        )
    )
    ax.text(x + w / 2, y + h * 0.80, title, ha="center", va="center",
            fontsize=title_size, weight="bold", color=TEXT)
    ax.text(x + w / 2, y + h * 0.42, "\n".join(lines), ha="center", va="center",
            fontsize=line_size, color=TEXT, linespacing=1.35)


def block(ax, x, y, w, h, lines, fc=LIGHT):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.008,rounding_size=0.016",
            linewidth=1.2, edgecolor=EDGE, facecolor=fc,
        )
    )
    ax.text(x + w / 2, y + h / 2, "\n".join(lines), ha="center", va="center",
            fontsize=8.2, color=TEXT, linespacing=1.3)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(
        FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                        mutation_scale=13, linewidth=1.3, color=ARROW)
    )


fig, axes = plt.subplots(2, 1, figsize=(11.0, 8.0), dpi=300,
                         gridspec_kw={"hspace": 0.24})
fig.patch.set_facecolor("white")

# (a) baseline: input -> encoder -> decoder -> output.
ax = axes[0]
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.text(0.015, 0.93, "(a) Baseline — 5-layer 1D-CNN, N-to-1, 30.7 M parameters",
        ha="left", va="center", fontsize=10.5, weight="bold", color=TEXT)

block(ax, 0.015, 0.27, 0.085, 0.48, ["Input", "", "1 × 599", "power", "window"])
panel(ax, 0.145, 0.17, 0.245, 0.68, "Encoder", [
    "5 × Conv1D", "k = 5", "channels 30 → 50", "ReLU + Dropout",
], BLUE)
panel(ax, 0.435, 0.17, 0.335, 0.68, "Decoder", [
    "Flatten  50 × 599 = 29,950", "FC 1024 + ReLU", "FC 1 (linear)",
], GREEN)
block(ax, 0.815, 0.27, 0.105, 0.48, ["Output", "", "1 × 1", "appliance", "power (W)"])
arrow(ax, 0.100, 0.51, 0.145, 0.51)
arrow(ax, 0.390, 0.51, 0.435, 0.51)
arrow(ax, 0.770, 0.51, 0.815, 0.51)

# (b) attention: input -> encoder -> disaggregator -> decoder -> output.
ax = axes[1]
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.text(0.015, 0.93, "(b) Temporal-attention — N-to-1, 9.8 M parameters",
        ha="left", va="center", fontsize=10.5, weight="bold", color=TEXT)

block(ax, 0.015, 0.27, 0.085, 0.48, ["Input", "", "1 × 599", "power", "window"])
panel(ax, 0.135, 0.17, 0.205, 0.68, "Encoder", [
    "Stem Conv1D 32", "k = 5", "4 × DilatedBlock", "d = 1 / 2 / 4 / 8", "residual + ReLU",
], BLUE)
panel(ax, 0.390, 0.17, 0.205, 0.68, "Disaggregator", [
    "Channel SE", "32 → 8 → 32", "sigmoid", "Temporal attention", "softmax over 599",
], AMBER)
panel(ax, 0.645, 0.17, 0.205, 0.68, "Decoder", [
    "Flatten  32 × 599 = 19,168", "FC 512 + ReLU", "FC 1 (linear)",
], GREEN)
block(ax, 0.885, 0.27, 0.100, 0.48, ["Output", "", "1 × 1", "appliance", "power (W)"])
arrow(ax, 0.100, 0.51, 0.135, 0.51)
arrow(ax, 0.340, 0.51, 0.390, 0.51)
arrow(ax, 0.595, 0.51, 0.645, 0.51)
arrow(ax, 0.850, 0.51, 0.885, 0.51)

fig.text(
    0.5, 0.018,
    "N-to-1 model: one network per appliance. Input is a 599-sample aggregate-power window; output is one appliance power scalar. "
    "The five appliance-specific models share the chosen topology. The attention panel follows the encoder–disaggregator–decoder "
    "view used in the NILM review (Brito et al., Fig. 7).",
    ha="center", va="bottom", fontsize=7.8, color="#3b4a5a",
)

fig.savefig(OUT_DIR / "fig_model_architecture_stages.png", bbox_inches="tight",
            facecolor="white", dpi=300)
fig.savefig(OUT_DIR / "fig_model_architecture_stages.pdf", bbox_inches="tight",
            facecolor="white")
print("wrote", OUT_DIR / "fig_model_architecture_stages.png")
