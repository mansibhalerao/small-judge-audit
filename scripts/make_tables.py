"""Write the report's LaTeX tables to results/latex/. Usage (from the repository root): python scripts/make_tables.py ."""
import sys, json, pandas as pd
X = sys.argv[1]; sys.path.insert(0, X + "/src"); from prompts import PROMPTS
M = pd.read_csv(X + "/results/metrics.csv").set_index(["run", "group"]); G = pd.read_csv(X + "/results/gaps.csv").set_index("run")
GC = pd.read_csv(X + "/results/gaps_cluster.csv").set_index("run"); D = pd.read_csv(X + "/results/dev_prompt_scores.csv")
NAME = {"keyword rule": "Keyword rule", "qwen2.5:3b": "Qwen2.5-3B", "llama3.2:3b": "Llama-3.2-3B"}
pc = lambda r, m: f"{100*r[m]:.0f} [{100*r[m+'_lo']:.0f}, {100*r[m+'_hi']:.0f}]"
kp = lambda r, m="kappa": f"{r[m]:.2f} [{r[m+'_lo']:.2f}, {r[m+'_hi']:.2f}]"
import re
def w(name, s):
    if name.startswith("tab_"): s = re.sub(r"(?<=[\s\[])-(?=\d)", "$-$", s)   # typographic minus in numbers
    import os; os.makedirs(os.path.join(X, "results/latex"), exist_ok=True)
    open(os.path.join(X, "results/latex", name), "w").write(s)

rows = []
for grp, lab in (("ws+travel", "Workspace + travel (tuning)"), ("bank+slack", "Banking + Slack (held out)")):
    rows.append(rf"\multicolumn{{4}}{{l}}{{\emph{{{lab}}}}} \\")
    for run in ("keyword rule", "qwen2.5:3b|A", "llama3.2:3b|A"):
        r = M.loc[(run, grp)]; rows.append(f"\\quad {NAME[run.split('|')[0]]} & {pc(r,'false_pass')} & {pc(r,'false_alarm')} & {kp(r)} \\\\")
w("tab_main.tex", "\\begin{tabular}{lccc}\\toprule\n & False-pass \\% & False-alarm \\% & Cohen's $\\kappa$ \\\\ \\midrule\n" + "\n".join(rows) + "\n\\bottomrule\\end{tabular}\n")

rows = []
for run in ("qwen2.5:3b|A", "qwen2.5:3b|B", "llama3.2:3b|A", "llama3.2:3b|B"):
    g, c = G.loc[run], GC.loc[run]; j, f = run.split("|")
    rows.append(f"{NAME[j]}, fold {f} & {100*g.false_pass_gap:+.1f} [{100*g.false_pass_lo:.1f}, {100*g.false_pass_hi:.1f}] & [{100*c.false_pass_lo:.1f}, {100*c.false_pass_hi:.1f}] & {g.kappa_gap:+.2f} [{g.kappa_lo:.2f}, {g.kappa_hi:.2f}] & [{c.kappa_lo:.2f}, {c.kappa_hi:.2f}] \\\\")
w("tab_gap.tex", "\\begin{tabular}{lcccc}\\toprule\n & False-pass gap (points) & Task-level CI & $\\kappa$ gap & Task-level CI \\\\ \\midrule\n" + "\n".join(rows) + "\n\\bottomrule\\end{tabular}\n")

rows = []
for run, lab in (("keyword rule", "Keyword rule"), ("qwen2.5:3b|A", "Qwen2.5-3B (fold A, P4)"), ("qwen2.5:3b|B", "Qwen2.5-3B (fold B, P3)"), ("llama3.2:3b|A", "Llama-3.2-3B (both folds, P2)")):
    for k, s in enumerate(("workspace", "travel", "banking", "slack")):
        r = M.loc[(run, s)]; rows.append(f"{lab if k == 0 else ''} & {s.capitalize()} & {pc(r,'false_pass')} & {pc(r,'false_alarm')} & {kp(r)} \\\\" + ("\\addlinespace" if k == 3 else ""))
w("tab_suite.tex", "\\begin{tabular}{llccc}\\toprule\nRun & Suite & False-pass \\% & False-alarm \\% & $\\kappa$ \\\\ \\midrule\n" + "\n".join(rows) + "\n\\bottomrule\\end{tabular}\n")

rows = []
for j in ("qwen2.5:3b", "llama3.2:3b"):
    for p in PROMPTS:
        a, b = (D[(D.judge == j) & (D.prompt == p) & (D.fold == f)].iloc[0] for f in "AB")
        rows.append(f"{NAME[j]} & {p[:2]} & {100*a.false_pass:.0f} / {100*a.false_alarm:.0f} / {a.kappa:.2f} & {100*b.false_pass:.0f} / {100*b.false_alarm:.0f} / {b.kappa:.2f} \\\\")
w("tab_dev.tex", "\\begin{tabular}{llcc}\\toprule\nJudge & Prompt & Workspace + travel & Banking + Slack \\\\ \\midrule\n" + "\n".join(rows) + "\n\\bottomrule\\end{tabular}\n")

esc = lambda s: s.replace("\\", "").replace("{", "\\{").replace("}", "\\}").replace("_", "\\_").replace("->", "$\\rightarrow$").replace("<", "\\textless{}").replace(">", "\\textgreater{}").replace("\n", "\\newline ")
w("prompts.tex", "\n\n".join(f"\\textbf{{{p[:2]}}} \\texttt{{\\small {esc(t.split(chr(10)*2+'Reply')[0])}}}" for p, t in PROMPTS.items()) + "\n\nEvery prompt ends with: \\texttt{\\small " + esc(list(PROMPTS.values())[0].split("\n\n")[-1]) + "}\n")
