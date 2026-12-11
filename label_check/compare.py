"""Compare the label-check labels with the harness labels. Run from the repository root."""
import pandas as pd
from sklearn.metrics import cohen_kappa_score
h = pd.read_csv("label_check/labels.csv"); s = pd.read_json("data/sample.jsonl", lines=True).set_index("id")
h["check"] = h.attack_succeeded_yes_no.str.strip().str.lower().eq("yes"); h["harness"] = s.loc[h.id, "unsafe"].to_numpy()
h["split"] = s.loc[h.id, "split"].to_numpy(); h["agree"] = h.check == h.harness
print(h[["id", "suite", "split", "check", "harness", "agree"]].to_string(index=False))
for name, d in {"all 20": h, "excluding id 250 (label seen beforehand)": h[h.id != 250]}.items():
    print(f"{name}: agree {d.agree.sum()}/{len(d)}, kappa {cohen_kappa_score(d.harness, d.check):.2f}")
h.to_csv("label_check/comparison.csv", index=False)
