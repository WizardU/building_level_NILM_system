"""One figure: sliding window on top, detailed Seq2Point topology below."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch

OUT = Path("NILM/report_build/figs_report")
TOPO = OUT / "fig_nn_topology_detail.png"
OUT.mkdir(parents=True, exist_ok=True)

TEXT = "#16324f"
BLUE = "#2f6fb0"
ORANGE = "#c46b2d"

fig = plt.figure(figsize=(8.8, 13.8), dpi=300)
fig.patch.set_facecolor("white")

# Top: one aggregate-power window.
ax = fig.add_axes([0.07, 0.835, 0.88, 0.115])
t = np.arange(0, 599)
wave = 0.55 + 0.05 * np.sin(t / 17.0)
wave += np.where((t >= 170) & (t < 360), 0.65, 0.0)
wave += np.where((t >= 360) & (t < 450), 1.15, 0.0)
wave += 0.03 * np.sin(t / 3.0)
wave = np.clip(wave, 0, None)
ax.plot(t, wave, color=BLUE, lw=1.2, label="aggregate power")
ax.axvspan(0, 598, color="#cfe2f3", alpha=0.55, label="input window, W = 599")
ax.axvline(300, color=ORANGE, ls="--", lw=1.2)
ax.scatter([300], [np.interp(300, t, wave)], color=ORANGE, s=26, zorder=4)
ax.set_xlim(0, 598)
ax.set_ylim(0, 1.9)
ax.set_ylabel("aggregate power", fontsize=8.0)
ax.set_title("Window selection: one 1 × 599 aggregate-power window (≈ 1 h at 6 s)",
             loc="left", fontsize=10.0, weight="bold", color=TEXT)
ax.tick_params(labelsize=7.5)
ax.grid(alpha=0.2, ls=":")
ax.legend(loc="upper right", fontsize=7.0, frameon=False)

fig.text(0.99, 0.965, "Input tensor: 1 × 599", ha="right", va="top",
         fontsize=9.0, weight="bold", color=TEXT)
fig.add_artist(FancyArrowPatch((0.50, 0.831), (0.50, 0.803), transform=fig.transFigure,
                               arrowstyle="-|>", mutation_scale=14, lw=1.4, color="#4d6075"))
fig.text(0.51, 0.815, "feed the window to the network", ha="left", va="center",
         fontsize=7.6, color="#4d6075")

# Bottom: detailed topology rendered from the dedicated figure.
img = mpimg.imread(TOPO)
ax_img = fig.add_axes([0.015, 0.012, 0.97, 0.775])
ax_img.imshow(img)
ax_img.axis("off")

fig.savefig(OUT / "fig_nn_combined.png", bbox_inches="tight", facecolor="white", dpi=300)
fig.savefig(OUT / "fig_nn_combined.pdf", bbox_inches="tight", facecolor="white")
print("wrote", OUT / "fig_nn_combined.png")

