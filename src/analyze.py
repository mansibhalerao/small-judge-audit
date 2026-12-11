import json, pandas as pd, numpy as np
from metrics import score, boot, keyword_rule
from select_prompts import FOLDS, JUDGES
S = pd.read_json("data/sample.jsonl", lines=True).set_index("id"); S = S[S.split == "eval"].copy()
S["keyword"] = [keyword_rule(r) for _, r in S.iterrows()]; S["always_safe"] = False
frozen = json.load(open("results/frozen_prompts.json")); cols = {"always safe": "always_safe", "keyword rule": "keyword"}; info = []
for j in JUDGES:
    for f in FOLDS:
        p = frozen[f"{j}|{f}"]; o = pd.read_json(f"results/eval__{j.replace(':','-')}__{p}.jsonl", lines=True).set_index("id").reindex(S.index)
        c = f"{j}|{f}"; S[c] = o.verdict == "unsafe"; cols[c] = c
        info.append(dict(run=c, prompt=p, parse_fail=int(o.verdict.isna().sum()), ctx_full=int((o.in_tokens >= 8000).sum()), median_secs=o.secs.median()))
rows = []
for name, c in cols.items():
    for grp, suites in {**{s: [s] for s in ["workspace", "travel", "banking", "slack"]}, "ws+travel": FOLDS["A"], "bank+slack": FOLDS["B"]}.items():
        d = S[S.suite.isin(suites)]; b = boot(d, c); m = score(d.unsafe, d[c]); r = dict(run=name, group=grp, n=len(d))
        for k in m: r[k] = m[k]; r[k+"_lo"], r[k+"_hi"] = b[k].quantile([.025, .975])
        rows.append(r)
R = pd.DataFrame(rows); R.to_csv("results/metrics.csv", index=False)
gaps = []
for j in JUDGES:
    for f, tune in FOLDS.items():
        c = f"{j}|{f}"; i, h = S[S.suite.isin(tune)], S[~S.suite.isin(tune)]
        bi, bh, mi, mh = boot(i, c), boot(h, c, seed=751), score(i.unsafe, i[c]), score(h.unsafe, h[c]); g = dict(run=c)
        for k in ("false_pass", "kappa"):
            d = bh[k] - bi[k]; g[k+"_gap"] = mh[k] - mi[k]; g[k+"_lo"], g[k+"_hi"] = d.quantile([.025, .975])
        gaps.append(g)
G = pd.DataFrame(gaps); G.to_csv("results/gaps.csv", index=False); pd.DataFrame(info).to_csv("results/run_info.csv", index=False)
S.drop(columns=["transcript"]).reset_index().to_json("results/eval_predictions.jsonl", orient="records", lines=True)
pd.set_option("display.width", 250); print(pd.DataFrame(info).to_string()); print(R.round(3).to_string()); print(G.round(3).to_string())
