"""Qualified version of the MAE-vs-commitment figure (3070 single seed)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path("NILM/report_build/figs_report/fig_mae_target_qualified.png")
OUT.parent.mkdir(parents=True, exist_ok=True)

appliances = ["Fridge", "Kettle", "Micro-\nwave", "Dish-\nwasher", "Washing\nmachine"]
baseline = np.array([22.61, 8.03, 7.95, 12.34, 11.32])
attention = np.array([22.70, 6.98, 5.91, 6.96, 9.69])

fig = plt.figure(figsize=(13.5, 6.2), dpi=200)
gs = fig.add_gridspec(1, 2, width_ratios=[3.0, 1.05], wspace=0.28)

ax = fig.add_subplot(gs[0, 0])
x = np.arange(len(appliances))
w = 0.36
ax.bar(x - w / 2, baseline, w, label="Baseline 1D-CNN", color="#aeb8c4")
ax.bar(x + w / 2, attention, w, label="Attention (proposed)", color="#1f6fd1")
for i, (b, a) in enumerate(zip(baseline, attention)):
    ax.text(i - w / 2, b + 0.3, f"{b:.2f}", ha="center", fontsize=8, color="#333333")
    ax.text(i + w / 2, a + 0.3, f"{a:.2f}", ha="center", fontsize=8, color="#1f4f8f")
ax.set_xticks(x, appliances, fontsize=9)
ax.set_ylabel("MAE (W)")
ax.set_title("(a) Per-appliance test MAE, seed 42, 8 epochs", fontsize=11)
ax.legend(loc="upper right", frameon=False, fontsize=9)
ax.set_ylim(0, 26)

ax2 = fig.add_subplot(gs[0, 1])
ax2.bar(["Baseline\n1D-CNN", "Attention\n(proposed)"], [12.45, 10.45],
        color=["#aeb8c4", "#1f6fd1"], width=0.55)
ax2.axhline(11.21, color="#b03a2e", linestyle="--", linewidth=1.2,
            label="1 Nov target ≤11.21 W")
ax2.text(0, 12.75, "12.45 W", ha="center", fontsize=9)
ax2.text(1, 10.75, "10.45 W", ha="center", fontsize=9)
ax2.set_ylim(0, 20)
ax2.set_ylabel("Five-appliance mean MAE (W)")
ax2.set_title("(b) Mean vs the target", fontsize=11)
ax2.legend(loc="upper right", frameon=False, fontsize=8)

fig.suptitle(
    "Attention Seq2Point: 3070 single-seed −16.1% MAE (verification in §5.3)",
    fontsize=13, weight="bold", y=0.99,
)
fig.text(
    0.5, 0.925,
    "13,013 test windows/appliance (6 s) · seed 42 · 8 epochs · commit b75abb4 · "
    "3/5-seed verification gives +3.3–6.6%, so ≥10% is not established",
    ha="center", fontsize=8.5, color="#444444",
)

plt.tight_layout(rect=(0, 0, 1, 0.90))
plt.savefig(OUT, bbox_inches="tight", facecolor="white")
print(f"wrote {OUT}")
