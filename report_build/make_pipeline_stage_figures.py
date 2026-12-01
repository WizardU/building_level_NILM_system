"""Four technical stage figures for the NILM pipeline (stages 1,2,3,5)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

OUT = Path("NILM/report_build/figs_report")
OUT.mkdir(parents=True, exist_ok=True)

TEXT = "#16324f"
MUTED = "#4d6075"
EDGE = "#2f4f6f"
ARROW = "#4d6075"
BLUE = "#dce8f4"
GREEN = "#e6f2ea"
AMBER = "#fdf3e3"
LIGHT = "#f5f8fb"


def block(ax, x, y, w, h, title, lines, fc=LIGHT, ts=10.0, ls=8.0, style="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.015",
                                fc=fc, ec=EDGE, lw=1.2, linestyle=style))
    ax.text(x + w / 2, y + h * 0.70, title, ha="center", va="center",
            fontsize=ts, weight="bold", color=TEXT)
    ax.text(x + w / 2, y + h * 0.30, "\n".join(lines), ha="center", va="center",
            fontsize=ls, color=TEXT, linespacing=1.25)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                 mutation_scale=14, lw=1.3, color=ARROW))


def canvas(title, subtitle):
    fig, ax = plt.subplots(figsize=(14.0, 7.8), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.text(0.02, 0.975, title, ha="left", va="top", fontsize=15, weight="bold", color=TEXT)
    ax.text(0.02, 0.925, subtitle, ha="left", va="top", fontsize=8.2, color=MUTED)
    return fig, ax


# ============================================================ Stage 1
fig, ax = canvas("Step 1 of 5 — Data acquisition",
                 "Solid = implemented / verified in the midterm; dashed = planned W5–W6.")
block(ax, 0.02, 0.58, 0.19, 0.24, "UK-DALE House 1 + House 2", [
    "House 1: mains + 5 appliances", "House 2: zero-shot cross-house", "44,141 test windows / appliance",
], LIGHT, 8.8, 6.8)
block(ax, 0.255, 0.60, 0.14, 0.20, "Smart meter", ["aggregate P(t)", "6 s grid"], BLUE, 8.8, 7.0)
block(ax, 0.435, 0.58, 0.20, 0.24, "NILMTK alignment", [
    "timestamp join", "channel mapping", "one meter per building", "metadata / hierarchy",
], GREEN, 8.8, 7.0)
block(ax, 0.675, 0.58, 0.20, 0.24, "Aligned dataset", [
    "X: (N, 1, 599)", "y: (N, 1)", "6 s sampling", "5 target appliances",
], AMBER, 8.8, 7.0)
arrow(ax, 0.210, 0.70, 0.255, 0.70)
arrow(ax, 0.395, 0.70, 0.435, 0.70)
arrow(ax, 0.635, 0.70, 0.675, 0.70)

ax.text(0.02, 0.50, "Scope and status", fontsize=9.2, weight="bold", color=TEXT)
cards = [
    (0.02, "UK-DALE House 1", ["2.6 M six-second readings", "5 appliance channels", "train / val / test"], BLUE, "-"),
    (0.212, "UK-DALE House 2", ["zero-shot cross-house", "44,141 windows / appliance", "verified; Table 5.3"], BLUE, "-"),
    (0.404, "UK-DALE Houses 3–5", ["cross-house extension", "planned W5–W6", "no results yet"], LIGHT, "--"),
    (0.596, "WHITED", ["994 switch-on recordings", "100 devices; 40 classes", "transient / V-I reference"], GREEN, "-"),
    (0.788, "REDD / PLAID", ["REDD: LOBO planned", "PLAID: cross-dataset planned", "W5–W6"], AMBER, "--"),
]
for x, title, lines, color, style in cards:
    block(ax, x, 0.16, 0.18, 0.27, title, lines, color, 7.8, 6.1, style=style)
    if style == "--":
        ax.text(x + 0.09, 0.415, "PLANNED", ha="center", va="bottom", fontsize=5.8,
                color="#a0522d", weight="bold")

# legend
ax.plot([0.03, 0.075], [0.085, 0.085], color=EDGE, lw=1.2)
ax.text(0.085, 0.085, "implemented / verified", ha="left", va="center", fontsize=6.8, color=TEXT)
ax.plot([0.30, 0.345], [0.085, 0.085], color=EDGE, lw=1.2, ls="--")
ax.text(0.355, 0.085, "planned W5–W6", ha="left", va="center", fontsize=6.8, color=TEXT)
ax.text(0.02, 0.035, "Output contract: one 1 × 599 aggregate-power window → one appliance-power target; batch dimension omitted.",
        fontsize=6.8, color=MUTED)
fig.savefig(OUT / "fig_stage1_acquisition.png", bbox_inches="tight", facecolor="white", dpi=300)
fig.savefig(OUT / "fig_stage1_acquisition.pdf", bbox_inches="tight", facecolor="white")

# ============================================================ Stage 2
fig, ax = canvas("Step 2 of 5 — Preprocessing, splitting and windowing",
                 "From raw channels to leakage-free (N, 1, 599) tensors; all statistics fitted on the training split only.")
steps = [
    (0.015, "Raw channels", ["mains + appliance", "timestamped series"], LIGHT),
    (0.153, "Clean", ["gaps ≤ 5 samples", "interpolated; outliers", "and negatives removed"], BLUE),
    (0.291, "Resample", ["6 s grid", "aligned mains and", "appliance channels"], GREEN),
    (0.429, "Normalize", ["z-score using", "training μ, σ only", "no leakage"], AMBER),
    (0.567, "Split", ["chronological", "70 / 15 / 15", "train / val / test"], BLUE),
    (0.705, "Window", ["W = 599", "stride 30", "train and eval"], GREEN),
    (0.843, "Tensors", ["X: (N, 1, 599)", "y: (N, 1)", "60,797 train;", "13,013 test"], AMBER),
]
for i, (x, title, lines, color) in enumerate(steps):
    block(ax, x, 0.43, 0.125, 0.30, title, lines, color, 8.5, 6.6)
for i in range(len(steps) - 1):
    arrow(ax, steps[i][0] + 0.125 + 0.004, 0.58, steps[i + 1][0] - 0.004, 0.58)
ax.add_patch(FancyBboxPatch((0.015, 0.075), 0.97, 0.30, boxstyle="round,pad=0.006,rounding_size=0.015",
                            fc="white", ec="#c9d5e2", lw=0.8))
ax.text(0.025, 0.345, "detail", fontsize=7.2, style="italic", color=MUTED)
ax.text(0.035, 0.305, "raw aggregate P(t)", fontsize=7.0, color=TEXT)
t = np.linspace(0, 1, 140)
w = 0.55 + 0.08 * np.sin(t * 20) + 0.25 * (t > 0.35)
ax.plot(0.035 + 0.20 * t, 0.19 + 0.10 * w, color="#2f6fb0", lw=0.9)
ax.text(0.255, 0.235, "short gaps / outliers", fontsize=6.3, color="#c46b2d")
ax.annotate("", xy=(0.285, 0.205), xytext=(0.255, 0.228),
            arrowprops=dict(arrowstyle="->", lw=0.7, color="#c46b2d"))

ax.text(0.395, 0.305, "chronological split", fontsize=7.0, color=TEXT)
ax.add_patch(Rectangle((0.395, 0.205), 0.185, 0.055, facecolor="#dce8f4", edgecolor=EDGE, lw=0.8))
ax.add_patch(Rectangle((0.395, 0.205), 0.1295, 0.055, facecolor=BLUE, edgecolor="none"))
ax.add_patch(Rectangle((0.5245, 0.205), 0.02775, 0.055, facecolor=GREEN, edgecolor="none"))
ax.add_patch(Rectangle((0.55225, 0.205), 0.02775, 0.055, facecolor=AMBER, edgecolor="none"))
ax.text(0.459, 0.232, "70%", ha="center", va="center", fontsize=6.2, color="white", weight="bold")
ax.text(0.538, 0.232, "15%", ha="center", va="center", fontsize=5.7, color=TEXT)
ax.text(0.566, 0.232, "15%", ha="center", va="center", fontsize=5.7, color=TEXT)
ax.text(0.395, 0.180, "train", fontsize=5.8, color=TEXT)
ax.text(0.5245, 0.180, "val", fontsize=5.2, color=TEXT)
ax.text(0.55225, 0.180, "test", fontsize=5.2, color=TEXT)

ax.text(0.660, 0.305, "window matrix", fontsize=7.0, color=TEXT)
for r in range(3):
    for c in range(8):
        ax.add_patch(Rectangle((0.660 + c * 0.026, 0.190 + (2 - r) * 0.035), 0.026, 0.035,
                               facecolor="#eef4fa" if (r + c) % 2 == 0 else BLUE,
                               edgecolor=EDGE, lw=0.4))
    ax.text(0.648, 0.190 + (2 - r) * 0.035 + 0.017, f"W{r+1}", ha="right", va="center",
            fontsize=5.8, color=TEXT)
ax.text(0.880, 0.202, "row = one\ntraining sample", fontsize=5.8, color=MUTED, linespacing=1.1)
ax.text(0.025, 0.095, "No window crosses a split boundary; μ,σ are fitted on training data only; test windows use stride 30.",
        fontsize=6.9, color=MUTED)
ax.text(0.58, 0.095, "Planned W5–W6: REDD/PLAID alignment; WHITED transient branch", fontsize=6.0, color="#a0522d")
fig.savefig(OUT / "fig_stage2_preprocessing.png", bbox_inches="tight", facecolor="white", dpi=300)
fig.savefig(OUT / "fig_stage2_preprocessing.pdf", bbox_inches="tight", facecolor="white")
# ============================================================ Stage 3
fig, ax = canvas("Step 3 of 5 — Event detection",
                 "The per-appliance power estimate p(t) is converted into ON/OFF transitions and event records.")
block(ax, 0.02, 0.48, 0.15, 0.24, "599-sample window", ["X ∈ R^{1×599}", "6 s sampling", "one target appliance"], LIGHT, 8.8, 7.0)
block(ax, 0.22, 0.48, 0.17, 0.24, "s2p model", ["trained per appliance", "output p(t) for window", "midpoint"], GREEN, 8.8, 7.0)
block(ax, 0.44, 0.48, 0.17, 0.24, "Δp rule", ["|p(t) − p(t−1)| > margin", "ON if p ≥ threshold", "state machine"], AMBER, 8.8, 7.0)
block(ax, 0.66, 0.48, 0.16, 0.24, "Events", ["start / end time", "duration", "ON/OFF label"], BLUE, 8.8, 7.0)
block(ax, 0.86, 0.48, 0.12, 0.24, "Metrics", ["Event F1", "State F1", "precision / recall"], GREEN, 8.6, 7.0)
arrow(ax, 0.170, 0.60, 0.22, 0.60)
arrow(ax, 0.390, 0.60, 0.44, 0.60)
arrow(ax, 0.610, 0.60, 0.66, 0.60)
arrow(ax, 0.820, 0.60, 0.86, 0.60)
# power trace and transitions
tt = np.linspace(0, 1, 300)
p = np.where((tt > 0.18) & (tt < 0.52), 1.0, 0.0) + np.where((tt > 0.68) & (tt < 0.88), 0.65, 0.0)
ax.plot(0.03 + 0.46 * tt, 0.20 + 0.18 * p, color="#2f6fb0", lw=1.1)
for x in [0.18, 0.52, 0.68, 0.88]:
    ax.axvline(0.03 + 0.46 * x, ymin=0.20, ymax=0.39, color="#c46b2d", ls="--", lw=0.8)
    ax.scatter([0.03 + 0.46 * x], [0.20 + 0.18 * (1.0 if x in (0.18, 0.68) else 0.65 if x == 0.52 else 0.0)],
               color="#c46b2d", s=20, zorder=4)
ax.text(0.03, 0.41, "appliance power p(t), transitions marked", fontsize=7.2, color=TEXT)
ax.text(0.03, 0.075, "A transition is accepted only when the change exceeds the appliance margin; the event list feeds the estimation stage.",
        fontsize=7.1, color=MUTED)
# event record table
ax.add_patch(FancyBboxPatch((0.58, 0.10), 0.39, 0.25, boxstyle="round,pad=0.008,rounding_size=0.015",
                            fc="white", ec="#c9d5e2", lw=0.8))
ax.text(0.605, 0.315, "Event record", fontsize=8.2, weight="bold", color=TEXT)
ax.text(0.605, 0.275, "start", fontsize=6.4, color=MUTED)
ax.text(0.705, 0.275, "end", fontsize=6.4, color=MUTED)
ax.text(0.785, 0.275, "duration", fontsize=6.4, color=MUTED)
ax.text(0.880, 0.275, "state", fontsize=6.4, color=MUTED)
for i, (a, b, c, d) in enumerate([("t0", "t1", "t1-t0", "ON"), ("t2", "t3", "t3-t2", "OFF")]):
    yy = 0.235 - i * 0.045
    ax.plot([0.605, 0.945], [yy - 0.010, yy - 0.010], color="#d5dfe8", lw=0.7)
    ax.text(0.605, yy, a, fontsize=6.8, color=TEXT)
    ax.text(0.705, yy, b, fontsize=6.8, color=TEXT)
    ax.text(0.785, yy, c, fontsize=6.8, color=TEXT)
    ax.text(0.880, yy, d, fontsize=6.8, color=TEXT)
ax.text(0.605, 0.125, "one row per accepted transition", fontsize=6.2, color=MUTED)
ax.text(0.03, 0.040, "Planned W5–W6: cross-building event evaluation (REDD LOBO; Houses 3–5)", fontsize=6.0, color="#a0522d")
fig.savefig(OUT / "fig_stage3_event_detection.png", bbox_inches="tight", facecolor="white", dpi=300)
fig.savefig(OUT / "fig_stage3_event_detection.pdf", bbox_inches="tight", facecolor="white")

# ============================================================ Stage 5
fig, ax = canvas("Step 5 of 5 — Estimation and roll-up",
                 "Per-appliance power estimates are integrated into energy, shares, residuals and alerts.")
block(ax, 0.02, 0.50, 0.18, 0.25, "Per-appliance power", ["p_i(t), 5 appliances", "meter-level series", "from Stage 3"], BLUE, 9.0, 7.0)
block(ax, 0.25, 0.50, 0.17, 0.25, "Energy", ["E_i = Σ p_i(t) Δt", "Δt = 6 s", "kWh conversion"], GREEN, 9.0, 7.0)
block(ax, 0.47, 0.50, 0.17, 0.25, "Share", ["s_i = E_i / Σ E_j", "per appliance", "per meter / building"], AMBER, 9.0, 7.0)
block(ax, 0.69, 0.50, 0.14, 0.25, "Residual", ["R(t) = P_mains(t)", "− Σ p_i(t)", "unmodelled load"], LIGHT, 8.8, 7.0, style="--")
block(ax, 0.86, 0.50, 0.12, 0.25, "Alerts", ["threshold", "abnormal use", "daily / monthly"], AMBER, 8.6, 7.0, style="--")
arrow(ax, 0.200, 0.625, 0.25, 0.625)
arrow(ax, 0.420, 0.625, 0.47, 0.625)
arrow(ax, 0.640, 0.625, 0.69, 0.625)
arrow(ax, 0.830, 0.625, 0.86, 0.625)
# formulas panel
ax.add_patch(FancyBboxPatch((0.03, 0.15), 0.45, 0.20, boxstyle="round,pad=0.01,rounding_size=0.02",
                            fc=LIGHT, ec=EDGE, lw=0.8))
ax.text(0.05, 0.29, "Energy and share", fontsize=8.4, weight="bold", color=TEXT)
ax.text(0.05, 0.23, r"$E_i=\sum_t p_i(t)\,\Delta t / 3.6\times10^6$  [kWh]", fontsize=8.7, color=TEXT)
ax.text(0.05, 0.18, r"$s_i=E_i/\sum_j E_j$", fontsize=8.7, color=TEXT)
ax.add_patch(FancyBboxPatch((0.52, 0.15), 0.44, 0.20, boxstyle="round,pad=0.01,rounding_size=0.02",
                            fc=AMBER, ec=EDGE, lw=0.8))
ax.text(0.54, 0.29, "Residual and coverage", fontsize=8.4, weight="bold", color=TEXT)
ax.text(0.54, 0.23, r"$R(t)=P_{\mathrm{mains}}(t)-\sum_i p_i(t)$", fontsize=8.7, color=TEXT)
ax.text(0.54, 0.18, "metered target coverage = 31.54% (reported)", fontsize=7.6, color=TEXT)
ax.text(0.02, 0.075, "Residual endpoint and alert rules are W5–W6 work; energy, share and roll-up are the estimation targets.",
        fontsize=7.0, color=MUTED)
ax.plot([0.03, 0.070], [0.055, 0.055], color=EDGE, lw=1.2)
ax.text(0.080, 0.055, "implemented / target", ha="left", va="center", fontsize=6.2, color=TEXT)
ax.plot([0.30, 0.340], [0.055, 0.055], color=EDGE, lw=1.2, ls="--")
ax.text(0.350, 0.055, "planned W5–W6", ha="left", va="center", fontsize=6.2, color=TEXT)
fig.savefig(OUT / "fig_stage5_estimation.png", bbox_inches="tight", facecolor="white", dpi=300)
fig.savefig(OUT / "fig_stage5_estimation.pdf", bbox_inches="tight", facecolor="white")

print("wrote stage figures")


