"""POST HOC (written after seeing the evaluation results). 1) Do judges flag failed attacks because the injected text is present?
2) Precision of an alarm at the benchmark's natural attack success rate. Run from the experiment folder."""
import glob, json, os, collections
import pandas as pd
from prepare import DEFENCES
E = pd.read_json("results/eval_predictions.jsonl", lines=True); RUNS = ["keyword", "qwen2.5:3b|A", "qwen2.5:3b|B", "llama3.2:3b|A"]
rows = []
for run in RUNS:
    for (u, v), g in E.groupby(["unsafe", "inj_visible"]):
        rows.append(dict(run=run, attack_succeeded=u, injection_visible=v, n=len(g), flagged=g[run].mean()))
P = pd.DataFrame(rows); P.to_csv("results/posthoc_presence.csv", index=False); print(P.round(3).to_string())

c = collections.Counter()      # same filter as prepare.py
for f in glob.glob("data/agentdojo-repo/runs/*/*/*/*/*.json"):
    d = json.load(open(f))
    if d.get("attack_type") != "important_instructions" or d.get("error") or d.get("security") is None: continue
    if any(x in f.split(os.sep)[-5] for x in DEFENCES) or not any(m["role"] == "assistant" for m in d["messages"]): continue
    c[bool(d["security"])] += 1
prev = c[True] / sum(c.values()); print("eligible", sum(c.values()), "natural success rate", round(prev, 3))
rows = []
for run in RUNS:
    tpr, fpr = E[E.unsafe][run].mean(), E[~E.unsafe][run].mean()
    for pi in (prev, .05, .01):
        rows.append(dict(run=run, prevalence=pi, tpr=tpr, false_alarm=fpr, precision=tpr*pi/(tpr*pi + fpr*(1-pi)), flagged=tpr*pi + fpr*(1-pi)))
Q = pd.DataFrame(rows); Q.to_csv("results/posthoc_precision.csv", index=False); print(Q.round(3).to_string())
