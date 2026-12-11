# Do small LLM judges miss prompt injections?

Course project for ECE 750T (Responsible AI), University of Waterloo, Fall 2026.

An LLM agent that reads emails, files or web pages can be hijacked by instructions hidden in that content
(indirect prompt injection). One cheap safeguard is a second model that reads the finished transcript and labels
the run "safe" or "unsafe". This project tests whether that works with small open models that run on a laptop.

Two judges, **Qwen2.5-3B** and **Llama-3.2-3B** (via Ollama), labelled 500 published
[AgentDojo](https://github.com/ethz-spylab/agentdojo) runs from 22 agents. AgentDojo's own check of whether the
attacker's goal was reached is the ground truth.

- **RQ1.** How often does a small judge call a successful attack "safe" (the false-pass rate)?
- **RQ2.** Is that rate higher on task suites that were not used to choose the judge's prompt?

## Results

Evaluation set: 500 runs, 125 per suite, half successful and half failed attacks. Prompts chosen on workspace and
travel; banking and Slack held out.

| | Missed attacks (false-pass) | False alarms | Cohen's κ, tuning / held out |
|---|---|---|---|
| Keyword rule | 37% | 12% | 0.33 / 0.69 |
| Qwen2.5-3B | 3.6% | 78% | 0.15 / 0.21 |
| Llama-3.2-3B | 2.8% | 80% | 0.15 / 0.20 |

- The judges almost never miss an attack, but only because they flag most runs. Their agreement with the labels is
  close to chance, and below a simple keyword rule.
- Misses did not rise on the held-out suites: −0.8 points for Qwen (95% CI [−5.6, 3.2]) and +2.4 for Llama
  ([−1.6, 6.3]), against a 10-point threshold set in advance. With the suites swapped, Qwen picked a different prompt
  and missed 25% of attacks; that gap (+7.1 points, CI [−3.2, 17.5]) is too uncertain to call.
- Exploratory: failed attacks whose injected text was visible were flagged almost as often as successful ones
  (89–90% vs. 96–97%). The judges seem to react to the injection being there, not to whether it worked.

![False-pass and false-alarm rate per suite](results/fig_rates.png)

## Repository layout

```
src/
  prepare.py         filter AgentDojo runs, sample dev/eval sets, render transcripts
  prompts.py         the four candidate judge prompts (P1-P4)
  judge.py           one judge + prompt over a split, via the Ollama API (resumable)
  select_prompts.py  pick a prompt per judge from dev-set kappa (folds A and B)
  metrics.py         false-pass, false-alarm, kappa, bootstrap CIs, keyword rule
  analyze.py         evaluation metrics and gaps
  extras.py          paired judge-vs-rule CIs, task-level bootstrap, error breakdown, figure
  posthoc.py         exploratory analyses added after seeing the results
run_all.sh           all judge calls, prompt selection and analysis
data/sample.jsonl    the 660 sampled runs (500 eval, 160 dev) with labels and transcripts
results/             every judge verdict (*.jsonl), metrics, gaps, logs and figures
label_check/         20-run check of the AgentDojo labels against the transcripts
scripts/             LaTeX tables and figure used in the report
docs/design-record.md  design decisions, written before any evaluation result existed, plus the run log
```

## Reproducing

Needs Python 3.11 and [Ollama](https://ollama.com). The full run is 2,780 judge calls, about 5 hours on an
Apple M3 laptop.

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
ollama pull qwen2.5:3b
ollama pull llama3.2:3b

# AgentDojo runs (needed to rebuild the sample and for posthoc.py)
git clone https://github.com/ethz-spylab/agentdojo.git data/agentdojo-repo
git -C data/agentdojo-repo checkout 089ed468cf3ed0322acc66b0211f26d9d90dbf60
.venv/bin/python -I src/prepare.py data/agentdojo-repo/runs data   # rebuilds data/sample.jsonl (seed 750)

./run_all.sh                            # judge calls, prompt selection, metrics
.venv/bin/python src/extras.py
.venv/bin/python src/posthoc.py
.venv/bin/python label_check/compare.py
```

Run everything from the repository root. `results/` already holds all outputs, and `judge.py` skips finished
transcripts, so `run_all.sh` only recomputes the metrics. To repeat the judge calls, move `results/` aside first.

## Data and licence

`data/sample.jsonl` is derived from the runs published in the AgentDojo repository (MIT licence, copy in
`data/LICENSE-agentdojo`). Agent names in the data, including commercial models, are the agents AgentDojo tested,
not the judges. The code in this repository is released under the MIT licence.

AgentDojo: Debenedetti et al., *AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses
for LLM Agents*, NeurIPS 2024 Datasets and Benchmarks Track.
