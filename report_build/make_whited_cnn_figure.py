"""Generate the proposed WHITED raw-waveform 1D-CNN architecture / training protocol figure."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT_DIR = Path("NILM/report_build/figs_report")
OUT_DIR.mkdir(parents=True, exist_ok=True)

EDGE = "#2f4f6f"
TEXT = "#16324f"
ARROW = "#54657a"


def stage(ax, y, h, title, body, color):
    x, w = 0.08, 0.84
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.006,rounding_size=0.018",
            linewidth=1.2, edgecolor=EDGE, facecolor=color,
        )
    )
    ax.text(0.5, y + h * 0.66, title, ha="center", va="center",
            fontsize=10.2, weight="bold", color=TEXT)
    ax.text(0.5, y + h * 0.27, body, ha="center", va="center",
            fontsize=8.0, color=TEXT, linespacing=1.2)


def down_arrow(ax, y1, y2):
    ax.add_patch(
        FancyArrowPatch((0.5, y1), (0.5, y2), arrowstyle="-|>",
                        mutation_scale=12, linewidth=1.2, color=ARROW)
    )


fig, axes = plt.subplots(1, 2, figsize=(14.0, 10.4), dpi=300,
                         gridspec_kw={"wspace": 0.07})
fig.patch.set_facecolor("white")

# Left: architecture.
ax = axes[0]
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.text(0.5, 0.975, "(a) WHITED dual-input 1D-CNN — proposed W6 architecture (v2 tensors)",
        ha="center", va="top", fontsize=11.0, weight="bold", color=TEXT)
arch = [
    ("Input", "2 × 2500 window\nnormalized I and V channels", "#e8f0f8"),
    ("Conv Block 1", "Conv1D 32 · k = 7\nBatchNorm + ReLU · MaxPool 2", "#dce8f4"),
    ("Conv Block 2", "Conv1D 64 · k = 5\nBatchNorm + ReLU · MaxPool 2", "#dce8f4"),
    ("Conv Block 3", "Conv1D 128 · k = 3\nBatchNorm + ReLU · MaxPool 2", "#dce8f4"),
    ("Conv Block 4", "Conv1D 256 · k = 3\nBatchNorm + ReLU · MaxPool 2", "#dce8f4"),
    ("Global Average Pooling", "1 × 256 feature vector", "#e8f0f8"),
    ("Dropout", "p = 0.30", "#f3f7fb"),
    ("FC + Softmax", "56 appliance classes", "#dce8f4"),
]
y, h, step = 0.835, 0.066, 0.103
for i, (title, body, color) in enumerate(arch):
    stage(ax, y, h, title, body, color)
    if i < len(arch) - 1:
        down_arrow(ax, y - 0.006, y - step + h + 0.006)
    y -= step

# Right: training / evaluation protocol.
ax = axes[1]
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.text(0.5, 0.975, "(b) Training and evaluation protocol",
        ha="center", va="top", fontsize=11.0, weight="bold", color=TEXT)
protocol = [
    ("WHITED v2 tensors", "929 / 200 / 210 windows\ntrain / validation / test", "#e8f0f8"),
    ("Device-hold-out split", "70% / 15% / 15% devices\n56 appliance classes", "#dce8f4"),
    ("Dual-channel input", "2 × 2500 tensor\nnormalized I and V", "#e8f0f8"),
    ("Training", "cross-entropy loss · Adam\nearly stop on validation macro-F1", "#dce8f4"),
    ("Evaluation", "top-1 · top-3 · macro-F1\non unseen physical devices", "#e8f0f8"),
    ("W6 result", "no CNN result yet\n(midterm RF baseline: 44.1 / 71.8 / 27.0)", "#dce8f4"),
]
y, h, step = 0.835, 0.082, 0.132
for i, (title, body, color) in enumerate(protocol):
    stage(ax, y, h, title, body, color)
    if i < len(protocol) - 1:
        down_arrow(ax, y - 0.006, y - step + h + 0.006)
    y -= step

fig.text(
    0.5, 0.022,
    "Design figure only: the dual-input CNN has not been trained yet, so no training curve is shown. "
    "The current midterm WHITED result is the RandomForest V-I baseline on the 994 / 40-class snapshot: "
    "top-1 44.1%, top-3 71.8%, macro-F1 27.0%.",
    ha="center", va="bottom", fontsize=8.2, color="#3b4a5a", wrap=True,
)

fig.savefig(OUT_DIR / "fig_whited_cnn.png", bbox_inches="tight", facecolor="white", dpi=300)
fig.savefig(OUT_DIR / "fig_whited_cnn.pdf", bbox_inches="tight", facecolor="white")
print(f"wrote {OUT_DIR / 'fig_whited_cnn.png'}")
print(f"wrote {OUT_DIR / 'fig_whited_cnn.pdf'}")



