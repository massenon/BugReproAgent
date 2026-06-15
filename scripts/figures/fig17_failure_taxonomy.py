"""
Figure 17: Systematic Failure Mode Taxonomy — Horizontal Bar Chart
300 DPI | Okabe-Ito palette | DejaVu Serif | 95% Wilson CI
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

categories = [
    "External System\nDependency",
    "UI Version\nMismatch",
    "Navigation\nDeadlock",
    "Custom UI\nFramework",
    "Ambiguous Failure\nCondition",
    r"$K_{max}$ Timeout",
]
counts = [11, 8, 6, 5, 3, 1]
N      = 34
percs  = [c/N*100 for c in counts]

def wilson_ci(k, n, z=1.96):
    p = k/n
    denom  = 1 + z**2/n
    center = (p + z**2/(2*n)) / denom
    half   = z * np.sqrt(p*(1-p)/n + z**2/(4*n**2)) / denom
    return max(0,(center-half)*100), min(100,(center+half)*100)

ci_lo, ci_hi = [], []
for k,p in zip(counts,percs):
    lo,hi = wilson_ci(k,N)
    ci_lo.append(p-lo); ci_hi.append(hi-p)

palette = ["#E69F00","#56B4E9","#009E73","#F0E442","#0072B2","#CC79A7"]
plt.rcParams.update({
    "font.family": "DejaVu Serif", "font.size": 11,
    "axes.linewidth": 1.5, "axes.edgecolor": "#333333",
    "axes.grid": True, "grid.alpha": 0.30, "grid.linestyle": "--",
    "grid.linewidth": 0.8, "grid.color": "#888888",
})

fig, ax = plt.subplots(figsize=(10, 6.2))
y_pos   = np.arange(len(categories))[::-1]
ax.barh(y_pos, percs, xerr=[ci_lo,ci_hi], height=0.58,
        color=palette, edgecolor="white", linewidth=1.5,
        error_kw=dict(ecolor="#333333",capsize=5,capthick=1.8,elinewidth=1.8,zorder=5))

for i,(p,c) in enumerate(zip(percs,counts)):
    ax.text(p+ci_hi[i]+0.8, y_pos[i],
            f"n = {c}  ({p:.1f}%)",
            va="center", ha="left", fontsize=10.5,
            color="#111111", fontweight="semibold")

ax.set_yticks(y_pos); ax.set_yticklabels(categories, fontsize=11.5)
ax.set_xlabel("Percentage of Failed Reproductions (%)", fontsize=12, labelpad=8)
ax.set_xlim(0, 58)
ax.set_title(
    "Figure 17: Systematic Failure Mode Taxonomy\n"
    r"($N_{fail}$ = 34; error bars = 95% Wilson CI on proportions)",
    fontsize=13, fontweight="bold", pad=14, loc="left")
ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)

import os
os.makedirs("results/figures", exist_ok=True)
plt.tight_layout(pad=1.8)
plt.savefig("results/figures/fig17_failure_taxonomy_300dpi.png",
            dpi=300, bbox_inches="tight", facecolor="white")
plt.close()
print("Figure 17 saved -> results/figures/fig17_failure_taxonomy_300dpi.png")
