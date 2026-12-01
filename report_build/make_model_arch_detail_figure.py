"""Portrait two-panel Seq2Point architecture, designed for a full report-page width."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT_DIR = Path("NILM/report_build/figs_report")
OUT_DIR.mkdir(parents=True, exist_ok=True)

TEXT = "#16324f"
EDGE = "#2f4f6f"
ARROW = "#4d6075"
BLUE = "#dce8f4"
LIGHT = "#eef4fa"
GREEN = "#e6f2ea"
AMBER = "#fdf3e3"


def block(ax, y, h, title, lines, fc):
    x, w = 0.08, 0.84
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.012,rounding_size=0.020",
            linewidth=1.3, edgecolor=EDGE, facecolor=fc,
        )
    )
    ax.text(0.5, y + h * 0.72, title, ha="center", va="center",
            fontsize=10.5, weight="bold", color=TEXT)
    ax.text(0.5, y + h * 0.38, "\n".join(lines), ha="center", va="center",
            fontsize=9.0, color=TEXT, linespacing=1.35)


def arrow(ax, y1, y2):
    ax.add_patch(
        FancyArrowPatch((0.5, y1), (0.5, y2), arrowstyle="-|>",
                        mutation_scale=15, linewidth=1.4, color=ARROW)
    )


fig, axes = plt.subplots(1, 2, figsize=(8.4, 10.2), dpi=300,
                         gridspec_kw={"wspace": 0.16})
fig.patch.set_facecolor("white")

base_spec = [
    ("Input layer", "1 × 599 aggregate-power window\n(≈ 1 h at 6 s)", LIGHT),
    ("Encoder", "5 × Conv1D, k = 5\nchannels 30 → 50\nReLU + Dropout", BLUE),
    ("Decoder", "Flatten 50 × 599 = 29,950\nFC 1024, ReLU\nFC 1, linear", GREEN),
    ("Output layer", "1 × 1 appliance power (W)", LIGHT),
]
attn_spec = [
    ("Input layer", "1 × 599 aggregate-power window\n(≈ 1 h at 6 s)", LIGHT),
    ("Encoder", "Stem Conv1D 32, k = 5\n4 × DilatedBlock (d = 1/2/4/8)\nresidual + ReLU", BLUE),
    ("Disaggregator", "Channel SE 32 → 8 → 32 (sigmoid)\nTemporal attention (softmax over 599)", AMBER),
    ("Decoder", "Flatten 32 × 599 = 19,168\nFC 512, ReLU\nFC 1, linear", GREEN),
    ("Output layer", "1 × 1 appliance power (W)", LIGHT),
]

for ax, title, spec in [
    (axes[0], "(a) Baseline\n30.7 M parameters, N-to-1", base_spec),
    (axes[1], "(b) Temporal-attention\n9.8 M parameters, N-to-1", attn_spec),
]:
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.text(0.5, 0.965, title, ha="center", va="center",
            fontsize=11.0, weight="bold", color=TEXT, linespacing=1.25)
    n = len(spec)
    top, bottom = 0.86, 0.08
    gap = 0.035
    h = (top - bottom - gap * (n - 1)) / n
    y = top
    for i, (heading, body, color) in enumerate(spec):
        block(ax, y - h, h, heading, [body], color)
        if i < n - 1:
            arrow(ax, y - h - 0.004, y - h - gap + 0.004)
        y -= h + gap

fig.text(
    0.5, 0.018,
    "One N-to-1 model per appliance; the five appliance-specific models share the chosen topology. "
    "Input is a 599-sample aggregate-power window; output is one appliance-power scalar. "
    "Attention panel follows the encoder–disaggregator–decoder view in the NILM review (Brito et al., Fig. 7).",
    ha="center", va="bottom", fontsize=7.8, color="#3b4a5a",
)

fig.savefig(OUT_DIR / "fig_model_architecture_detail.png", bbox_inches="tight",
            facecolor="white", dpi=300)
fig.savefig(OUT_DIR / "fig_model_architecture_detail.pdf", bbox_inches="tight",
            facecolor="white")
print("wrote", OUT_DIR / "fig_model_architecture_detail.png")
