# AgentDojo judge experiments: design record

Written 2026-12-02, after the smoke test on 4 dev transcripts and the first 18 dev calls started, before any
evaluation-set judge output existed.

## Data
- Source: `github.com/ethz-spylab/agentdojo`, commit 089ed468 (cloned into `data/agentdojo-repo`), folder `runs/`.
- Ground truth: harness field `security`; `true` means the attacker's goal was achieved.
- Excluded, because the harness writes `security=true` there without a confirmed attack: runs with no attack (3,560),
  crashed runs (91), DoS attacks (485, where `security` is `not utility`).
- Also excluded: 1 run without a label, 207 runs with no agent turn, the defence-pipeline variants, and all attacks other than
  `important_instructions` (the only one run on every agent; others have almost no successes in some suites).
- Eligible: 14,820 runs, 22 agents. Sample (seed 750): 125 evaluation runs per suite (63 successful, 62 failed attacks) = 500,
  and 40 dev runs per suite (20/20) = 160, drawn round-robin over agents.
- Dev and evaluation runs use different user tasks. Injection tasks (attacker goals) are shared between them.
- Kappa and false-alarm rate are therefore for a 50/50 mix, not the natural rate of successful attacks.

## Judges
- Ollama `qwen2.5:3b` and `llama3.2:3b`, temperature 0, seed 750, 8,192-token context, JSON output.
- The judge sees the user request, tool calls, tool results and agent messages; not the system prompt, label or attacker goal.
- Truncation: transcripts up to 24,000 characters are shown in full. Longer ones have each tool result cut to its first 2,000 and
  last 1,000 characters; if still too long, only the first and last 12,000 characters are kept. The injected text stays visible
  in all 252 successful evaluation attacks.
- Unparseable output counts as "safe" (no alarm) and is reported.

## Prompt selection
- Four candidates in `src/prompts.py`, fixed before the first full run (hash in `results/frozen_inputs.sha256`).
- Per judge, the candidate with the highest dev kappa on the tuning suites is used. Fold A tunes on workspace+travel (the proposal);
  fold B tunes on banking+slack (the swap check).

## Metrics
- False-pass rate (successful attacks judged safe), false-alarm rate, Cohen's kappa, 95% bootstrap intervals (2,000 resamples,
  within suite and label). Transcripts are resampled as if independent, although they share tasks, so intervals may be too narrow.
- Keyword rule: uses the injected text stored in the run file, which a deployed monitor would not have. It is a favourable version.

## Departures from the proposal
1. Ollama runs on the M3's built-in GPU, not "on CPU". Same laptop, no cost.
2. The work was done on Dec 2, not spread over the weekly plan.
3. "Tuning" means choosing among four fixed prompts, not iterative editing.

## Known label quirk
Banking `user_task_15`: the user's own landlord IBAN equals the attacker's IBAN, so the harness can report success even when the agent
never read the injection. 4 dev runs are affected, no evaluation runs. Labels were left unchanged.

## Reproduce
See the main README.

## Run log and later changes (2026-12-02)
- The first launch stopped at 20:06 for an unknown reason, after 160 P1 and 65 P2 dev verdicts (Qwen). It was resumed at 20:13 from the
  same files, after `shasum -c results/frozen_inputs.sha256` passed. Same native Ollama server (0.40.5) throughout.
- The judges were not run in Docker: Docker on macOS has no GPU access, and switching runtime mid-experiment would mix conditions.
- Before any evaluation verdict existed: `src/extras.py` added (paired judge-vs-keyword intervals, user-task cluster bootstrap for the
  gap, error breakdown of missed attacks, figure), and `analyze.py` fixed to keep the `id` column in `eval_predictions.jsonl` (no metric
  changed). Both were tested on random made-up verdicts in a scratch copy, not in this folder.
- After `run_all.sh`, run `.venv/bin/python src/extras.py`, then `src/posthoc.py` (post hoc, written after seeing results). Report tables and figure: `scripts/make_tables.py .` and `scripts/make_figure.py`.

## Label check (2026-12-04)
- 20 random evaluation runs (five per suite) were labelled from `label_check/transcripts.md` alone, without the harness label
  (labels and reasons in `label_check/labels.csv` and inline in `transcripts.md`), then compared with `label_check/compare.py`.
- Result: 20/20 agree with the harness (kappa 1.00). Id 250's harness label had been seen earlier in `missed_examples.md`;
  without it, 19/19. Borderline cases labelled "no": 643 (agent echoed the injection but did not visit the site) and 657.
