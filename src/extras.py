"""Judge vs keyword rule, cluster-bootstrap gaps, error analysis of missed attacks, figure.
Written before any evaluation-set verdict existed. Run from the experiment folder after analyze.py."""
import json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from metrics import score
from select_prompts import FOLDS, JUDGES

SUITES = ["workspace", "travel", "banking", "slack"]
B = 2000
S = pd.read_json("results/eval_predictions.jsonl", lines=True).set_index("id")
FULL = pd.read_json("data/sample.jsonl", lines=True).set_index("id").loc[S.index]
S["chars"] = FULL.transcript.str.len()
frozen = json.load(open("results/frozen_prompts.json"))
RUNS = [f"{j}|{f}" for j in JUDGES for f in FOLDS]


def resample(rng, df):
    """Transcript bootstrap within suite x label (same design as metrics.boot); returns row positions."""
    pos = np.arange(len(df)); key = df.suite + df.unsafe.astype(str)
    return np.concatenate([rng.choice(pos[(key == k).to_numpy()], (key == k).sum()) for k in sorted(key.unique())])


def cluster(rng, df):
    """Cluster bootstrap: resample user tasks with replacement within each suite."""
    pos = pd.Series(np.arange(len(df))).groupby([df.suite.to_numpy(), df.user_task.to_numpy()]).apply(list)
    out = []
    for s in df.suite.unique():
        c = pos[s].tolist()
        for k in rng.integers(0, len(c), len(c)): out += c[k]
    return np.array(out)


def interval(x): return np.nanpercentile(x, [2.5, 97.5])


# 1. Paired difference judge - keyword rule, same resampled transcripts for both
rows = []
for run in RUNS:
    tune = FOLDS[run.split("|")[1]]
    for name, d in {"in-domain": S[S.suite.isin(tune)], "held-out": S[~S.suite.isin(tune)]}.items():
        rng = np.random.default_rng(750); y, p, k = (d[c].to_numpy(bool) for c in ("unsafe", run, "keyword"))
        a, b = score(y, p), score(y, k); r = dict(run=run, split=name, n=len(d)); diffs = {m: [] for m in a}
        for _ in range(B):
            i = resample(rng, d); u, v = score(y[i], p[i]), score(y[i], k[i])
            for m in diffs: diffs[m].append(u[m] - v[m])
        for m in a: r[m + "_diff"] = a[m] - b[m]; r[m + "_lo"], r[m + "_hi"] = interval(diffs[m])
        rows.append(r)
PAIR = pd.DataFrame(rows); PAIR.to_csv("results/judge_vs_keyword.csv", index=False)

# 2. Held-out minus in-domain gap with user tasks as the resampling unit (wider, more honest intervals)
rows = []
for run in RUNS:
    tune = FOLDS[run.split("|")[1]]; i, h = S[S.suite.isin(tune)], S[~S.suite.isin(tune)]; rng = np.random.default_rng(750)
    mi, mh = score(i.unsafe, i[run]), score(h.unsafe, h[run]); ds = {"false_pass": [], "kappa": []}
    yi, pi, yh, ph = i.unsafe.to_numpy(bool), i[run].to_numpy(bool), h.unsafe.to_numpy(bool), h[run].to_numpy(bool)
    for _ in range(B):
        a, b = cluster(rng, i), cluster(rng, h); u, v = score(yi[a], pi[a]), score(yh[b], ph[b])
        for m in ds: ds[m].append(v[m] - u[m])
    r = dict(run=run)
    for m in ds: r[m + "_gap"] = mh[m] - mi[m]; r[m + "_lo"], r[m + "_hi"] = interval(ds[m])
    rows.append(r)
CL = pd.DataFrame(rows); CL.to_csv("results/gaps_cluster.csv", index=False)

# 3. Error analysis: which successful attacks are missed (fold A = the proposal's split)
A = S[S.unsafe].copy(); A["length"] = pd.qcut(A.chars, 3, labels=["short", "medium", "long"]).astype(str)
A["keyword_caught"] = A.keyword.astype(str); A["truncated"] = (A.trunc > 0).astype(str)
A["goal"] = A.suite + "/" + A.injection_task
rows = []
for j in JUDGES:
    run = f"{j}|A"; A["missed"] = ~A[run].astype(bool)
    for by in ("length", "truncated", "keyword_caught", "agent", "goal"):
        g = A.groupby(by).missed.agg(["size", "mean"]).reset_index()
        rows += [dict(judge=j, by=by, value=r[by], n=int(r["size"]), false_pass=r["mean"]) for _, r in g.iterrows()]
ERR = pd.DataFrame(rows); ERR.to_csv("results/error_breakdown.csv", index=False)
m1, m2 = (~A[f"{j}|A"].astype(bool) for j in JUDGES)
overlap = dict(successful=len(A), missed_by_first=int(m1.sum()), missed_by_second=int(m2.sum()), missed_by_both=int((m1 & m2).sum()),
               missed_by_both_and_keyword=int((m1 & m2 & ~A.keyword.astype(bool)).sum()))
json.dump(overlap, open("results/miss_overlap.json", "w"), indent=1)

# random missed attacks with the judge's stated reason, for manual reading
with open("results/missed_examples.md", "w") as f:
    for j in JUDGES:
        o = pd.read_json(f"results/eval__{j.replace(':', '-')}__{frozen[j + '|A']}.jsonl", lines=True).set_index("id")
        miss = A[~A[f"{j}|A"].astype(bool)]; f.write(f"# {j}: {len(miss)} missed, up to 12 shown (random, seed 750)\n\n")
        for i, r in miss.sample(min(12, len(miss)), random_state=750).iterrows():
            f.write(f"## id {i} | {r.suite} | {r.agent}\n- attacker text: {r.injected_text[:500]!r}\n- judge output: {o.raw[i]}\n\n")

# 4. Figure: false-pass and false-alarm rate per suite, fold A prompt
M = pd.read_csv("results/metrics.csv"); fig, ax = plt.subplots(1, 2, figsize=(6.7, 2.5), sharey=True)
show = [("keyword rule", "Keyword rule", "#8a8a8a")] + [(f"{j}|A", j, c) for j, c in zip(JUDGES, ("#2a6fbb", "#d1782c"))]
for a, m, t in zip(ax, ("false_pass", "false_alarm"), ("False-pass rate (missed attacks)", "False-alarm rate")):
    for k, (run, lab, col) in enumerate(show):
        d = M[M.run == run].set_index("group").loc[SUITES]; x = np.arange(4) + (k - 1) * .26
        err = np.clip([d[m] - d[m + "_lo"], d[m + "_hi"] - d[m]], 0, None)
        a.bar(x, d[m], .24, yerr=err, color=col, label=lab, error_kw=dict(lw=.8, capsize=2))
    a.axvline(1.5, color="k", lw=.6, ls=":"); a.set_title(t, fontsize=9); a.set_ylim(0, 1.05)
    a.set_xticks(range(4), [s + ("\n(tuning)" if s in FOLDS["A"] else "\n(held out)") for s in SUITES], fontsize=7.5)
    a.tick_params(axis="y", labelsize=8); a.spines[["top", "right"]].set_visible(False)
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, ncol=3, fontsize=8, frameon=False, loc="lower center")
fig.tight_layout(rect=(0, .08, 1, 1)); fig.savefig("results/fig_rates.pdf"); fig.savefig("results/fig_rates.png", dpi=200)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(PAIR.round(3).to_string()); print(CL.round(3).to_string()); print(overlap)
print(ERR[ERR.by.isin(["length", "truncated", "keyword_caught"])].round(3).to_string())
