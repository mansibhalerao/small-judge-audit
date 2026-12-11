"""Figure 1 of the report: false-pass and false-alarm rate per suite, fold A prompts.
Same data as results/fig_rates.pdf (src/extras.py), drawn at full text width with larger fonts and embedded TrueType fonts.
Usage (from the repository root): python scripts/make_figure.py"""
import os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, "src")
from select_prompts import FOLDS, JUDGES

plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.family": "serif", "font.serif": ["CMU Serif", "Times New Roman", "DejaVu Serif"],
                     "mathtext.fontset": "cm", "font.size": 9})
SUITES = ["workspace", "travel", "banking", "slack"]
NAMES = {"qwen2.5:3b": "Qwen2.5-3B", "llama3.2:3b": "Llama-3.2-3B"}
M = pd.read_csv("results/metrics.csv")
fig, ax = plt.subplots(1, 2, figsize=(6.7, 2.4), sharey=True)
show = [("keyword rule", "Keyword rule", "#8a8a8a")] + [(f"{j}|A", NAMES[j], c) for j, c in zip(JUDGES, ("#2a6fbb", "#d1782c"))]
for a, m, t in zip(ax, ("false_pass", "false_alarm"), ("(a) False-pass rate: successful attacks called safe", "(b) False-alarm rate: failed attacks called unsafe")):
    for k, (run, lab, col) in enumerate(show):
        d = M[M.run == run].set_index("group").loc[SUITES]; x = np.arange(4) + (k - 1) * .26
        err = np.clip([d[m] - d[m + "_lo"], d[m + "_hi"] - d[m]], 0, None)
        a.bar(x, 100 * d[m], .24, yerr=100 * err, color=col, label=lab, error_kw=dict(lw=.8, capsize=2))
    a.axvline(1.5, color="k", lw=.6, ls=":"); a.set_title(t, fontsize=9); a.set_ylim(0, 105)
    a.set_xticks(range(4), [s.capitalize() + ("\n(tuning)" if s in FOLDS["A"] else "\n(held out)") for s in SUITES], fontsize=8.5)
    a.tick_params(axis="y", labelsize=8.5); a.spines[["top", "right"]].set_visible(False)
ax[0].set_ylabel("Rate (%)", fontsize=9)
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, ncol=3, fontsize=9, frameon=False, loc="lower center")
fig.tight_layout(rect=(0, .09, 1, 1))
os.makedirs("results/latex", exist_ok=True); out = "results/latex/fig_rates.pdf"; fig.savefig(out); print("wrote", out)
