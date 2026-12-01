"""Five-stage NILM pipeline overview for the progress report."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

OUT = Path("NILM/report_build/figs_report")
OUT.mkdir(parents=True, exist_ok=True)

TEXT = "#1f3554"
MUTED = "#5b6c80"
LINE = "#263b55"
TEAL = "#1f7a78"
ORANGE = "#c46b2d"
BLUE = "#2f6fb0"
LIGHT = "#eef4f7"

fig, ax = plt.subplots(figsize=(8.6, 11.6), dpi=300)
fig.patch.set_facecolor("white")
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")

ax.text(0.02, 0.985, "From appliance signals to itemised energy",
        ha="left", va="top", fontsize=15.5, weight="bold", color=TEXT)
ax.text(0.02, 0.955, "Five stages of the implemented NILM methodology — one figure per stage follows",
        ha="left", va="top", fontsize=8.2, color=MUTED)

spine_x = 0.315
ax.plot([spine_x, spine_x], [0.90, 0.075], color=LINE, lw=1.2)
for y in [0.885, 0.705, 0.505, 0.305, 0.105]:
    ax.add_patch(Circle((spine_x, y), 0.011, facecolor="white", edgecolor=LINE, lw=1.2))
    ax.text(spine_x - 0.018, y + 0.014, f"{[0.885,0.705,0.505,0.305,0.105].index(y)+1}", ha="right", va="bottom",
            fontsize=7.0, color=TEAL)
# arrowheads between stages
for y in [0.795, 0.595, 0.395, 0.195]:
    ax.add_patch(Polygon([[spine_x - 0.006, y + 0.010], [spine_x + 0.006, y + 0.010],
                          [spine_x, y - 0.002]], closed=True, facecolor=LINE, edgecolor=LINE))


def stage_text(y, title, body):
    ax.text(0.015, y, title, ha="left", va="top", fontsize=9.6, weight="bold", color=TEXT)
    ax.text(0.015, y - 0.030, body, ha="left", va="top", fontsize=7.1, color=MUTED, linespacing=1.45)


stage_text(0.895, "Data acquisition", "UK-DALE House 1: mains + 5 appliances;\nWHITED transient; REDD/PLAID adapters later.\nNILMTK metadata; 6 s sampling.")
stage_text(0.715, "Preprocessing", "Gaps ≤ 5 samples interpolated; outliers removed;\n6 s grid; z-scored with training μ, σ;\nW = 599 windows; chronological 70/15/15 split.")
stage_text(0.515, "Event detection", "Seq2Point CNN maps a 599-sample window\nto one appliance-power value p(t);\nstate changes flagged where Δp exceeds a margin.")
stage_text(0.315, "Classification", "One N-to-1 model per appliance;\ndilated conv + temporal attention;\nper-appliance on/off profiles and event labels.")
stage_text(0.115, "Estimation", "W5–W6 endpoints: cumulative energy, share,\ndaily/monthly roll-up, unmodelled residual,\nthreshold and abnormal-use alerts.")

# Stage 1 mini visual: building + meter + appliances.
ax.add_patch(Rectangle((0.39, 0.815), 0.075, 0.060, facecolor="#f5f7f9", edgecolor=LINE, lw=0.9))
ax.add_patch(Polygon([[0.38, 0.875], [0.428, 0.900], [0.476, 0.875]], closed=True,
                     facecolor="#d9e6ef", edgecolor=LINE, lw=0.9))
for i, name in enumerate(["Fridge", "Kettle", "Micro.", "Dish.", "Wash."]):
    x = 0.455 + i * 0.064
    ax.add_patch(FancyBboxPatch((x, 0.845), 0.050, 0.032, boxstyle="round,pad=0.003",
                                facecolor=LIGHT, edgecolor=TEAL, lw=0.8))
    ax.text(x + 0.025, 0.861, name, ha="center", va="center", fontsize=5.3, color=TEXT)
    ax.plot([x + 0.025, x + 0.025], [0.845, 0.820], color=TEAL, lw=0.6, ls=":")
ax.add_patch(FancyBboxPatch((0.80, 0.806), 0.13, 0.055, boxstyle="round,pad=0.004",
                            facecolor="white", edgecolor=BLUE, lw=1.0))
ax.text(0.865, 0.833, "smart meter", ha="center", va="center", fontsize=6.2, color=TEXT)
ax.text(0.865, 0.815, "P(t), 6 s", ha="center", va="center", fontsize=5.5, color=MUTED)
ax.plot([0.50, 0.80], [0.82, 0.82], color=MUTED, lw=0.7, ls=":")
ax.text(0.65, 0.800, "ground-truth channels for training", ha="center", va="top",
        fontsize=5.4, color=MUTED)

# Stage 2 mini visual: raw + window.
tt = np.linspace(0, 1, 120)
raw = 0.5 + 0.12 * np.sin(tt * 17) + 0.22 * (tt > 0.30)
raw[40:47] = np.nan
ax.plot(0.39 + 0.19 * tt, 0.660 + 0.055 * raw, color=BLUE, lw=0.8)
ax.text(0.39, 0.720, "raw aggregate P(t)", fontsize=5.7, color=TEXT)
ax.annotate("gap / outlier", xy=(0.46, 0.665), xytext=(0.39, 0.625),
            fontsize=5.2, color=ORANGE,
            arrowprops=dict(arrowstyle="->", lw=0.6, color=ORANGE))
ax.add_patch(Rectangle((0.615, 0.625), 0.115, 0.085, facecolor="#dce8f4", edgecolor=BLUE, lw=0.8))
ax.text(0.672, 0.700, "W = 599", ha="center", va="center", fontsize=6.0, color=TEXT)
ax.text(0.672, 0.650, "6 s → 6 s grid", ha="center", va="center", fontsize=5.4, color=MUTED)
ax.annotate("", xy=(0.615, 0.660), xytext=(0.585, 0.660),
            arrowprops=dict(arrowstyle="->", lw=0.8, color=LINE))
ax.text(0.78, 0.700, "60,797 train\n13,013 test", fontsize=5.5, color=TEXT, linespacing=1.2)
ax.text(0.78, 0.645, "per appliance", fontsize=5.3, color=MUTED)

# Stage 3 mini visual: transitions.
ax.plot([0.39, 0.47, 0.47, 0.57, 0.57, 0.66], [0.465, 0.465, 0.505, 0.505, 0.455, 0.455],
        color=TEAL, lw=1.0)
for x in [0.47, 0.57]:
    ax.add_patch(Circle((x, 0.485), 0.008, facecolor=ORANGE, edgecolor="white", lw=0.7))
ax.text(0.39, 0.525, "aggregate P(t) + detected transitions", fontsize=5.6, color=TEXT)
ax.annotate("", xy=(0.72, 0.470), xytext=(0.68, 0.470),
            arrowprops=dict(arrowstyle="->", lw=0.8, color=LINE))
for i, name in enumerate(["Fridge", "Wash", "Micro."]):
    yy = 0.500 - i * 0.035
    ax.plot([0.74, 0.96], [yy, yy], color=MUTED, lw=0.5, ls=":")
    ax.plot([0.74, 0.80, 0.80, 0.90, 0.90, 0.96], [yy, yy, yy + 0.016, yy + 0.016, yy, yy],
            color=TEAL, lw=0.7)
    ax.text(0.965, yy, name, ha="left", va="center", fontsize=5.0, color=TEXT)

# Stage 4 mini visual: per-appliance profiles.
ax.text(0.39, 0.315, "per-appliance profiles assigned by the models", fontsize=5.6, color=TEXT)
for i, name in enumerate(["Fridge", "Wash", "Micro."]):
    yy = 0.270 - i * 0.030
    ax.plot([0.39, 0.76], [yy, yy], color=MUTED, lw=0.5, ls=":")
    on = (np.array([0.42, 0.55, 0.63]) + i * 0.04)
    for x in on:
        ax.add_patch(Rectangle((x, yy), 0.045, 0.018, facecolor=[TEAL, ORANGE, BLUE][i],
                               edgecolor="white", lw=0.3, alpha=0.75))
    ax.text(0.775, yy, name, ha="left", va="center", fontsize=5.0, color=TEXT)
ax.text(0.39, 0.185, "one N-to-1 CNN per appliance", fontsize=5.6, color=MUTED)

# Stage 5 mini visual: energy bars + share.
ax.text(0.39, 0.115, "energy share / residual", fontsize=5.8, color=TEXT)
for i, label in enumerate(["Fridge", "Wash", "Micro.", "other"]):
    yy = 0.080 - i * 0.018
    ax.add_patch(Rectangle((0.39, yy), 0.16, 0.012, facecolor=[TEAL, ORANGE, BLUE, "#a7b5c2"][i],
                           edgecolor="white", lw=0.3))
    ax.text(0.56, yy + 0.006, label, ha="left", va="center", fontsize=4.9, color=TEXT)
ax.text(0.77, 0.083, "coverage 31.54%", fontsize=5.4, color=ORANGE)
ax.text(0.77, 0.058, "roll-up + alerts", fontsize=5.4, color=MUTED)

fig.savefig(OUT / "fig_pipeline_overview.png", bbox_inches="tight", facecolor="white", dpi=300)
fig.savefig(OUT / "fig_pipeline_overview.pdf", bbox_inches="tight", facecolor="white")
print("wrote", OUT / "fig_pipeline_overview.png")



