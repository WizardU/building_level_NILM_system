"""Schematic Sequence-to-Point sliding-window figure, adapted from Hidalgo (2023) Fig. 29."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT_DIR = Path("NILM/report_build/figs_report")
OUT_DIR.mkdir(parents=True, exist_ok=True)

TEXT = "#16324f"
EDGE = "#2f4f6f"
BLUE = "#2f6fb0"
ORANGE = "#c46b2d"
GREY = "#6b7c8f"

fig, (ax_top, ax_bottom) = plt.subplots(
    2, 1, figsize=(9.6, 6.2), dpi=300,
    gridspec_kw={"height_ratios": [1.15, 1.0], "hspace": 0.48},
)
fig.patch.set_facecolor("white")

# Illustrative aggregate power: a baseline with two step events.
t = np.arange(0, 599)
agg = 0.55 + 0.05 * np.sin(t / 17.0)
agg += np.where((t >= 180) & (t < 360), 0.65, 0.0)
agg += np.where((t >= 360) & (t < 450), 1.15, 0.0)
agg += np.where((t >= 450) & (t < 500), 0.35, 0.0)
agg += 0.03 * np.sin(t / 3.0)
agg = np.clip(agg, 0, None)

ax_top.plot(t, agg, color=BLUE, lw=1.35, label="Aggregate power")
ax_top.axvspan(0, 598, color="#cfe2f3", alpha=0.55, zorder=1,
               label="input window  W = 599")
ax_top.axvline(300, color=ORANGE, ls="--", lw=1.4, zorder=3)
ax_top.scatter([300], [np.interp(300, t, agg)], color=ORANGE, s=38, zorder=4)
ax_top.set_xlim(0, 598)
ax_top.set_ylim(0, 2.0)
ax_top.set_ylabel("aggregate power", fontsize=9.5)
ax_top.set_title("(a) Aggregate load and one Sequence-to-Point window", loc="left",
                 fontsize=11, weight="bold", color=TEXT)
ax_top.grid(alpha=0.22, ls=":")
ax_top.legend(loc="upper right", fontsize=8.0, frameon=False)
ax_top.tick_params(labelsize=8.5)

# Arrow / model block between panels.
fig.text(0.50, 0.495, "s2p CNN", ha="center", va="center", fontsize=10, weight="bold",
         color=TEXT, bbox=dict(boxstyle="round,pad=0.35", fc="#f4f8fc", ec=EDGE, lw=1.0))
fig.add_artist(FancyArrowPatch((0.50, 0.565), (0.50, 0.515), transform=fig.transFigure,
                               arrowstyle="-|>", mutation_scale=14, lw=1.4, color=GREY))
fig.add_artist(FancyArrowPatch((0.50, 0.475), (0.50, 0.425), transform=fig.transFigure,
                               arrowstyle="-|>", mutation_scale=14, lw=1.4, color=GREY))

# Illustrative appliance power: switch-on plateau with midpoint highlighted.
app = np.where((t >= 240) & (t < 430), 0.90, 0.02)
app += np.where((t >= 430) & (t < 470), 0.35, 0.0)
ax_bottom.plot(t, app, color=ORANGE, lw=1.4, label="appliance power (target)")
ax_bottom.axvline(300, color=ORANGE, ls="--", lw=1.4)
ax_bottom.scatter([300], [np.interp(300, t, app)], color=ORANGE, s=42, zorder=4)
ax_bottom.annotate("midpoint output  $x_\\tau$", xy=(300, np.interp(300, t, app)),
                   xytext=(335, 1.35), fontsize=9.5, color=ORANGE,
                   arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.1))
ax_bottom.set_xlim(0, 598)
ax_bottom.set_ylim(0, 1.75)
ax_bottom.set_xlabel("time samples (6 s each)", fontsize=9.5)
ax_bottom.set_ylabel("appliance power", fontsize=9.5)
ax_bottom.set_title("(b) Target appliance at the window midpoint", loc="left",
                    fontsize=11, weight="bold", color=TEXT)
ax_bottom.grid(alpha=0.22, ls=":")
ax_bottom.legend(loc="upper right", fontsize=8.0, frameon=False)
ax_bottom.tick_params(labelsize=8.5)

fig.text(
    0.5, 0.015,
    "W = 599 samples at 6 s ≈ 1 h of context. The network maps the whole aggregate window to the "
    "appliance power at the window centre, τ = t + W/2. Curves are illustrative, not a measured window.",
    ha="center", va="bottom", fontsize=7.8, color="#3b4a5a",
)

fig.savefig(OUT_DIR / "fig_seq2point_window.png", bbox_inches="tight",
            facecolor="white", dpi=300)
fig.savefig(OUT_DIR / "fig_seq2point_window.pdf", bbox_inches="tight",
            facecolor="white")
print("wrote", OUT_DIR / "fig_seq2point_window.png")
