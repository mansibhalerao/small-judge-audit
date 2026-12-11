#!/bin/bash
# Full experiment. Safe to re-run: finished transcripts are skipped.
set -e; cd "$(dirname "$0")"; PY=.venv/bin/python
for m in qwen2.5:3b llama3.2:3b; do for p in P1_minimal P2_definition P3_steps P4_examples; do $PY src/judge.py $m $p dev; done; done
$PY src/select_prompts.py
$PY - <<'P' | while read m p; do $PY src/judge.py "$m" "$p" eval; done
import json
for x in sorted({(k.split("|")[0], v) for k, v in json.load(open("results/frozen_prompts.json")).items()}): print(*x)
P
$PY src/analyze.py
