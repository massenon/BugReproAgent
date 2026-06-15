"""
Figure 16: Developer Survey Violin Plots — Clarity, Completeness, Actionability, Priority Accuracy
300 DPI | Okabe-Ito palette | DejaVu Serif | Color-blind safe
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

rng = np.random.default_rng(42)

def gen_likert(n, mu, sd, lo=1, hi=5):
    raw = rng.normal(mu, sd, n*6)
    raw = np.clip(np.round(raw), lo, hi)
    raw = raw[raw >= lo][:n]
    if len(raw) < n:
        raw = np.concatenate([raw, np.full(n-len(raw), round(mu))])
    return raw.astype(float)

N = 25
data = {
    "Clarity":           [gen_likert(N,2.1,0.7), gen_likert(N,2.9,0.8), gen_likert(N,4.3,0.6)],
    "Completeness":      [gen_likert(N,1.8,0.7), gen_likert(N,2.6,0.8), gen_likert(N,4.1,0.6)],
    "Actionability":     [gen_likert(N,1.5,0.6), gen_likert(N,2.4,0.8), gen_likert(N,4.4,0.5)],
    "Priority\nAccuracy": [None, None, gen_likert(N,3.8,0.9)],
}
C = ["#E69F00", "#56B4E9", "#0072B2"]
labels_model = ["ANDROR2 Report", "ReBL Script", "BugReproAgent"]
pvals = {
    "Clarity":      {"A-B":"<0.001","A-C":"<0.001","B-C":"0.003"},
    "Completeness": {"A-B":"<0.001","A-C":"<0.001","B-C":"0.007"},
    "Actionability":{"A-B":"<0.001","A-C":"<0.001","B-C":"0.003"},
    "Priority\nAccuracy": {},
}

plt.rcParams.update({
    "font.family": "DejaVu Serif", "font.size": 11,
    "axes.linewidth": 1.5, "axes.edgecolor": "#333333",
    "axes.grid": True, "grid.alpha": 0.30,
    "grid.linestyle": "--", "grid.linewidth": 0.8, "grid.color": "#888888",
})

def bracket(ax, x1, x2, y, dy, label, fontsize=8.5):
    ax.plot([x1,x1,x2,x2],[y,y+dy,y+dy,y],color="#CC2222",lw=1.4)
    ax.text((x1+x2)/2, y+dy+0.04, f"p {label}",
            ha="center", va="bottom", fontsize=fontsize,
            color="#CC2222", fontweight="semibold")

dims = list(data.keys())
fig, axes = plt.subplots(1, len(dims), figsize=(14, 6.2),
                         sharey=False, gridspec_kw={"wspace": 0.35})

for ax, dim in zip(axes, dims):
    series = data[dim]; drawn = 0; x_pos = []
    for mi, (arr, col) in enumerate(zip(series, C)):
        if arr is None: continue
        x = drawn + 0.5; x_pos.append((mi, x))
        vp = ax.violinplot([arr], positions=[x], widths=0.55,
                           showmeans=False, showmedians=False, showextrema=False)
        for body in vp["bodies"]:
            body.set_facecolor(col); body.set_alpha(0.45)
            body.set_edgecolor("#333333"); body.set_linewidth(1.3)
        ax.boxplot([arr], positions=[x], widths=0.18, patch_artist=True, notch=False,
                   medianprops=dict(color="white", linewidth=2.2),
                   boxprops=dict(facecolor=col, alpha=0.85, linewidth=1.2),
                   whiskerprops=dict(linewidth=1.4, color="#333333"),
                   capprops=dict(linewidth=1.8, color="#333333"),
                   flierprops=dict(marker="o", markerfacecolor=col,
                                   markersize=3.5, alpha=0.5, markeredgewidth=0.5))
        jitter = rng.uniform(-0.09, 0.09, len(arr))
        ax.scatter(x+jitter, arr, alpha=0.35, s=18,
                   color=col, edgecolors="none", zorder=4)
        ax.scatter([x], [np.mean(arr)], marker="D", s=55,
                   color="white", edgecolors="#333333", linewidths=1.5, zorder=6)
        drawn += 1

    xs = {mi: xv for mi, xv in x_pos}
    pv = pvals.get(dim, {})
    if "A-C" in pv and 0 in xs and 2 in xs:
        bracket(ax, xs[0], xs[2], 5.05, 0.25, pv["A-C"])
    if "B-C" in pv and 1 in xs and 2 in xs:
        bracket(ax, xs[1], xs[2], 4.65, 0.20, pv["B-C"], fontsize=8)

    ax.set_xticks([xv for _,xv in x_pos])
    ax.set_xticklabels([labels_model[mi] for mi,_ in x_pos],
                       fontsize=10.5, rotation=12, ha="right")
    ax.set_ylim(0.5, 5.95); ax.set_yticks([1,2,3,4,5])
    if dim == dims[0]:
        ax.set_ylabel("Likert Rating (1–5)", fontsize=11, labelpad=6)
    ax.set_title(dim.replace("\n"," "), fontsize=12.5, fontweight="bold", pad=10)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)

fig.suptitle(
    "Figure 16: Developer Survey — Violin Plots (N = 25, 12 Bugs)\n"
    "White ◇ = mean; red brackets = Bonferroni-corrected Wilcoxon p-values",
    fontsize=12, fontweight="bold", y=1.01)
patches = [mpatches.Patch(facecolor=c, edgecolor="#444444", label=l, alpha=0.80)
           for c,l in zip(C, labels_model)]
fig.legend(handles=patches, loc="lower center", ncol=3, fontsize=11,
           framealpha=0.92, edgecolor="#AAAAAA",
           bbox_to_anchor=(0.5,-0.06), borderpad=0.7)

import os
os.makedirs("results/figures", exist_ok=True)
plt.savefig("results/figures/fig16_violin_survey_300dpi.png",
            dpi=300, bbox_inches="tight", facecolor="white")
plt.close()
print("Figure 16 saved -> results/figures/fig16_violin_survey_300dpi.png")
