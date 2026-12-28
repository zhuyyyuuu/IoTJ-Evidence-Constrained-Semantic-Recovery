#!/usr/bin/env python3
"""Plot the E1 valid-record yield with implementation-level bootstrap intervals."""
from __future__ import annotations

import matplotlib.pyplot as plt
from compute_e1_stats import bootstrap_ci, read_csv, rate

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]
rows = read_csv("E1_28.csv")
arms = [
    ("G1 Direct", "g1_valid", "g1_assessed"),
    ("G2 Schema", "g2_valid", "g2_assessed"),
    ("G3 Ours", "g3_valid", "g3_assessed"),
]
labels, values, lows, highs = [], [], [], []
for label, vk, ak in arms:
    labels.append(label)
    values.append(rate(rows, vk, ak))
    lo, hi = bootstrap_ci(rows, lambda sample, vk=vk, ak=ak: rate(sample, vk, ak))
    lows.append(values[-1] - lo)
    highs.append(hi - values[-1])

fig, ax = plt.subplots(figsize=(7.0, 3.6))
bars = ax.bar(labels, values, color=["#6b7280", "#3b82f6", "#059669"], width=0.55)
ax.errorbar(labels, values, yerr=[lows, highs], fmt="none", ecolor="#111827", capsize=6, linewidth=1.4)
ax.set_ylim(90, 100)
ax.set_ylabel("Valid-record yield (%)")
ax.set_title("E1 aggregate valid-record yield (95% cluster-bootstrap CI)")
for bar, value in zip(bars, values):
    ax.text(bar.get_x() + bar.get_width() / 2, value + 0.15, f"{value:.1f}%", ha="center", va="bottom", fontsize=10)
ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
out = ROOT / "docs" / "e1_validation_rates.png"
fig.savefig(out, dpi=300)
print(f"wrote {out}")
