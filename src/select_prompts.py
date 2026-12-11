"""Pick one prompt per judge and fold by dev-set kappa on the tuning suites (ties: lower false-pass). Writes frozen choice."""
import json, pandas as pd
from metrics import score
from prompts import PROMPTS
FOLDS = {"A": ["workspace", "travel"], "B": ["banking", "slack"]}   # A = proposal; B = swap robustness check
JUDGES = ["qwen2.5:3b", "llama3.2:3b"]


def main():
    s = pd.read_json("data/sample.jsonl", lines=True).set_index("id"); s = s[s.split == "dev"]
    rows, frozen = [], {}
    for j in JUDGES:
        for p in PROMPTS:
            o = pd.read_json(f"results/dev__{j.replace(':','-')}__{p}.jsonl", lines=True).set_index("id")
            assert len(o) == len(s)
            s["pred"] = (o.verdict == "unsafe").reindex(s.index)
            for f, suites in FOLDS.items():
                d = s[s.suite.isin(suites)]; rows.append(dict(judge=j, fold=f, prompt=p, **score(d.unsafe, d.pred)))
    t = pd.DataFrame(rows); t.to_csv("results/dev_prompt_scores.csv", index=False)
    for (j, f), g in t.groupby(["judge", "fold"]):
        frozen[f"{j}|{f}"] = g.sort_values(["kappa", "false_pass"], ascending=[False, True]).iloc[0].prompt
    json.dump(frozen, open("results/frozen_prompts.json", "w"), indent=1); print(t.round(3).to_string()); print(frozen)


if __name__ == "__main__": main()
