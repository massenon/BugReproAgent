"""
Figure 15: NLP Report Quality Metrics — BugReproAgent vs. All Baselines
300 DPI | Okabe-Ito palette | DejaVu Serif | Color-blind safe
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

metrics = ["BLEU", "ROUGE-L", "METEOR", "SBERT\nCosine Sim."]
model_data = {
    "ReCDroid":       [0.18, 0.24, 0.14, 0.41],
    "AdbGPT":         [0.29, 0.37, 0.22, 0.55],
    "ReBL":           [0.41, 0.48, 0.36, 0.64],
    "Qwen 2.5":       [0.45, 0.58, 0.39, 0.75],
    "Mistral-7B":     [0.42, 0.55, 0.36, 0.72],
    "Llama 3.2":      [0.48, 0.61, 0.41, 0.79],
    "BugReproAgent":  [0.78, 0.85, 0.62, 0.92],
}
bra_ci_lo = [0.78-0.71, 0.85-0.79, 0.62-0.54, 0.92-0.88]
bra_ci_hi = [0.84-0.78, 0.90-0.85, 0.69-0.62, 0.95-0.92]

colors = {
    "ReCDroid": "#BBBBBB", "AdbGPT": "#999999", "ReBL": "#56B4E9",
    "Qwen 2.5": "#E69F00", "Mistral-7B": "#F0E442", "Llama 3.2": "#009E73",
    "BugReproAgent": "#0072B2",
}
hatches = {
    "ReCDroid": "////", "AdbGPT": "....", "ReBL": "",
    "Qwen 2.5": "xxxx", "Mistral-7B": "----", "Llama 3.2": "||||",
    "BugReproAgent": "",
}

plt.rcParams.update({
    "font.family": "DejaVu Serif", "font.size": 11,
    "axes.linewidth": 1.5, "axes.edgecolor": "#333333",
    "axes.grid": True, "grid.alpha": 0.30, "grid.linestyle": "--",
    "grid.linewidth": 0.8, "grid.color": "#888888",
})

n_models  = len(model_data)
width     = 0.10
x         = np.arange(len(metrics))
offsets   = np.linspace(-(n_models-1)/2*width, (n_models-1)/2*width, n_models)

fig, ax = plt.subplots(figsize=(12, 6.5))
for i, (model, values) in enumerate(model_data.items()):
    bars = ax.bar(x + offsets[i], values, width,
                  color=colors[model], hatch=hatches[model],
                  edgecolor="white" if model == "BugReproAgent" else "#555555",
                  linewidth=1.4 if model == "BugReproAgent" else 0.8,
                  label=model, zorder=3, alpha=0.95)
    if model == "BugReproAgent":
        ax.errorbar(x + offsets[i], values,
                    yerr=[bra_ci_lo, bra_ci_hi],
                    fmt="none", color="#CC2222",
                    capsize=4, capthick=1.8, elinewidth=1.8, zorder=6)
        for bar, v in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width()/2, v + 0.025,
                    f"{v:.2f}", ha="center", va="bottom",
                    fontsize=9.5, fontweight="bold", color="#0072B2")

for xi in range(len(metrics)):
    ax.annotate("", xy=(xi+offsets[-1], 0.99), xytext=(xi+offsets[0], 0.99),
                arrowprops=dict(arrowstyle="-", color="#CC2222", lw=1.5))
    ax.text(xi, 1.02, "***", ha="center", va="bottom",
            fontsize=11, color="#CC2222", fontweight="bold")

ax.set_xticks(x); ax.set_xticklabels(metrics, fontsize=12)
ax.set_ylabel("Score", fontsize=12, labelpad=8)
ax.set_ylim(0, 1.08); ax.set_yticks(np.arange(0, 1.1, 0.1))
ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
ax.spines["left"].set_linewidth(1.5); ax.spines["bottom"].set_linewidth(1.5)
ax.set_title(
    "Figure 15: NLP Report Quality — BugReproAgent vs. All Baselines\n"
    "(N = 56 bugs; *** Bonferroni-corrected Wilcoxon p < 0.001; "
    "error bars = 95% bootstrap CI on BugReproAgent)",
    fontsize=12, fontweight="bold", pad=12, loc="left")
ax.legend(loc="upper left", fontsize=10, ncol=4,
          framealpha=0.92, edgecolor="#AAAAAA",
          handlelength=1.8, handleheight=1.2,
          columnspacing=0.9, borderpad=0.7)

import os
os.makedirs("results/figures", exist_ok=True)
plt.tight_layout(pad=1.6)
plt.savefig("results/figures/fig15_nlp_quality_300dpi.png",
            dpi=300, bbox_inches="tight", facecolor="white")
plt.close()
print("Figure 15 saved -> results/figures/fig15_nlp_quality_300dpi.png")
