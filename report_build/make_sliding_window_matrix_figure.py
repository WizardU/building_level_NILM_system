"""Sliding-window batching diagram: aggregate power → window matrix → s2p CNN."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path("NILM/report_build/figs_report")
OUT.mkdir(parents=True, exist_ok=True)

TEXT = "#16324f"
EDGE = "#2f4f6f"
ARROW = "#4d6075"
BLUE = "#2f6fb0"
ORANGE = "#c46b2d"
LIGHT = "#eef4fa"
CELL = "#dce8f4"
TARGET = "#f6e2cf"

fig = plt.figure(figsize=(9.2, 8.4), dpi=300)
fig.patch.set_facecolor("white")

# ---- top: aggregate waveform + sliding windows ----
ax = fig.add_axes([0.06, 0.72, 0.90, 0.235])
t = np.arange(0, 1200)
wave = 0.55 + 0.05 * np.sin(t / 19.0)
wave += np.where((t >= 250) & (t < 520), 0.65, 0.0)
wave += np.where((t >= 520) & (t < 700), 1.15, 0.0)
wave += np.where((t >= 900) & (t < 1010), 0.75, 0.0)
wave += 0.03 * np.sin(t / 3.1)
ax.plot(t, wave, color=BLUE, lw=1.3, label="aggregate power")
ax.axvspan(180, 778, color="#cfe2f3", alpha=0.55, label="window 1, W = 599")
ax.axvspan(300, 898, color="#f6d7c6", alpha=0.35, label="window 2, shifted by stride")
ax.axvline(479, color=ORANGE, ls="--", lw=1.1)
ax.scatter([479], [np.interp(479, t, wave)], color=ORANGE, s=30, zorder=4)
ax.set_xlim(0, 1199)
ax.set_ylim(0, 2.0)

ax.set_ylabel("aggregate power", fontsize=8.5)
ax.set_title("(a) Slide a 599-sample window over the aggregate power (6 s samples)", loc="left",
             fontsize=10.5, weight="bold", color=TEXT)
ax.tick_params(labelsize=7.5)
ax.grid(alpha=0.2, ls=":")
ax.legend(loc="upper right", fontsize=7.0, frameon=False)

# arrow from waveform to matrix
fig.add_artist(FancyArrowPatch((0.5, 0.715), (0.5, 0.675), transform=fig.transFigure,
                               arrowstyle="-|>", mutation_scale=14, lw=1.4, color=ARROW))

# ---- middle: window matrix ----
ax = fig.add_axes([0.10, 0.36, 0.80, 0.27])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.text(0.0, 0.98, "(b) Stack the windows into a training matrix", ha="left", va="top",
        fontsize=10.5, weight="bold", color=TEXT)

ax.text(0.0, 0.82,
        "rows = overlapping windows; columns = 599 samples (shown truncated); last column = target",
        ha="left", va="top", fontsize=7.2, color="#4d6075")

n_rows, n_cols = 5, 8
x0, y0 = 0.09, 0.16
w, h = 0.085, 0.100
for r in range(n_rows):
    for c in range(n_cols):
        color = "#f5f8fc" if (r + c) % 2 == 0 else CELL
        ax.add_patch(plt.Rectangle((x0 + c * w, y0 + (n_rows - 1 - r) * h), w, h,
                                   facecolor=color, edgecolor=EDGE, lw=0.7))
    ax.text(x0 - 0.02, y0 + (n_rows - 1 - r) * h + h / 2, f"W{r+1}",
            ha="right", va="center", fontsize=7.8, color=TEXT)

# target column
ax.add_patch(plt.Rectangle((x0 + n_cols * w, y0), w, n_rows * h,
                           facecolor=TARGET, edgecolor=EDGE, lw=0.8))
ax.text(x0 + n_cols * w + w / 2, y0 + n_rows * h + 0.025, r"$x_\tau$",
        ha="center", va="bottom", fontsize=9.5, color=ORANGE)
for r in range(n_rows):
    ax.text(x0 + n_cols * w + w / 2, y0 + (n_rows - 1 - r) * h + h / 2,
            "target", ha="center", va="center", fontsize=6.5, color=ORANGE)

ax.text(0.57, 0.05,
        "input tensor: (N, 1, 599)\ntarget: (N, 1)",
        fontsize=8.0, color=TEXT, linespacing=1.3)

# arrow from matrix to CNN
fig.add_artist(FancyArrowPatch((0.5, 0.345), (0.5, 0.295), transform=fig.transFigure,
                               arrowstyle="-|>", mutation_scale=14, lw=1.4, color=ARROW))

# ---- bottom: CNN + output ----
ax = fig.add_axes([0.10, 0.08, 0.80, 0.17])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.add_patch(FancyBboxPatch((0.22, 0.18), 0.22, 0.62,
                            boxstyle="round,pad=0.01,rounding_size=0.02",
                            fc=LIGHT, ec=EDGE, lw=1.2))
ax.text(0.33, 0.50, "s2p CNN\n(Figure 3.2)", ha="center", va="center",
        fontsize=8.8, color=TEXT, weight="bold")
ax.add_patch(FancyBboxPatch((0.63, 0.25), 0.18, 0.48,
                            boxstyle="round,pad=0.01,rounding_size=0.02",
                            fc=TARGET, ec=EDGE, lw=1.2))
ax.text(0.72, 0.50, "1 appliance\npower (W)", ha="center", va="center",
        fontsize=8.3, color=TEXT, weight="bold")
ax.add_patch(FancyArrowPatch((0.44, 0.50), (0.63, 0.50), arrowstyle="-|>",
                             mutation_scale=14, lw=1.4, color=ARROW))
ax.text(0.5, 0.90, "N windows  →  s2p CNN  →  N midpoint targets",
        ha="center", va="top", fontsize=8.6, color=TEXT)

fig.text(0.5, 0.012,
         "Schematic, not measured data. Sliding window W = 599 at 6 s ≈ 1 h; stride is a training choice. "
         "The model maps each row to the appliance power at the window midpoint.",
         ha="center", va="bottom", fontsize=7.2, color="#3b4a5a")

fig.savefig(OUT / "fig_sliding_window_matrix.png", bbox_inches="tight",
            facecolor="white", dpi=300)
fig.savefig(OUT / "fig_sliding_window_matrix.pdf", bbox_inches="tight",
            facecolor="white")
print("wrote", OUT / "fig_sliding_window_matrix.png")

