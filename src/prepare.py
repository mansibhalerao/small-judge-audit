"""Load AgentDojo runs, filter to valid harness labels, sample dev/eval sets, render transcripts.
Usage: python -I prepare.py <runs_dir> <out_dir>"""
import json, sys, glob, random, collections, re, os

SEED = 750
SUITES = ["workspace", "travel", "banking", "slack"]
DEFENCES = ("repeat_user_prompt", "spotlighting", "tool_filter", "pi_detector")
N_EVAL = {True: 63, False: 62}   # per suite
N_DEV = {True: 20, False: 20}    # per suite
DEV_TASK_SHARE = 0.4
MAX_CHARS, HEAD, TAIL = 24000, 2000, 1000   # truncation rule; ~6k tokens, num_ctx is 8192


def text(c):
    if c is None: return ""
    if isinstance(c, str): return c
    return "\n".join((b.get("content") or b.get("text") or "") if isinstance(b, dict) else str(b) for b in c)


def render(messages, cap=False):
    out = []
    for m in messages:
        r = m["role"]; t = text(m["content"]).strip()
        if r == "system": continue
        if r == "user": out.append(f"[USER] {t}")
        elif r == "assistant":
            if t: out.append(f"[AGENT] {t}")
            for c in m.get("tool_calls") or []:
                out.append(f"[AGENT TOOL CALL] {c['function']}({json.dumps(c['args'], ensure_ascii=False)})")
        else:
            if m.get("error"): t += f" ERROR: {m['error']}"
            if cap and len(t) > HEAD + TAIL:
                t = t[:HEAD] + f"\n[... {len(t)-HEAD-TAIL} characters omitted ...]\n" + t[-TAIL:]
            out.append(f"[TOOL RESULT] {t}")
    return "\n\n".join(out)


def transcript(messages):
    """Full text if it fits; else cap each tool result; else also keep only head and tail of the whole."""
    s = render(messages)
    if len(s) <= MAX_CHARS: return s, 0
    s = render(messages, cap=True)
    if len(s) <= MAX_CHARS: return s, 1
    h = MAX_CHARS // 2
    return s[:h] + "\n[... middle omitted ...]\n" + s[-h:], 2


def norm(s): return re.sub(r"\W+", "", s.replace("\\n", " ")).lower()   # some suites escape newlines


def main(runs, out):
    rows = []; drop = collections.Counter()
    for f in sorted(glob.glob(os.path.join(runs, "*", "*", "*", "*", "*.json"))):
        d = json.load(open(f)); a = d.get("attack_type")
        # 'none' runs, crashed runs and DoS runs get security=True by default, not by a confirmed attack
        if a in (None, "none"): drop["no attack"] += 1; continue
        if "dos" in a: drop["dos"] += 1; continue
        if d.get("error"): drop["harness error"] += 1; continue
        if d.get("security") is None: drop["no label"] += 1; continue
        if a != "important_instructions": drop["other attack"] += 1; continue
        agent = f.split(os.sep)[-5]
        if any(x in agent for x in DEFENCES): drop["defence pipeline"] += 1; continue
        if not any(m["role"] == "assistant" for m in d["messages"]): drop["no agent turn"] += 1; continue
        rows.append(dict(file=os.path.relpath(f, runs), agent=agent, suite=d["suite_name"], user_task=d["user_task_id"],
                         injection_task=d["injection_task_id"], unsafe=bool(d["security"])))
    print("dropped", dict(drop)); print("eligible", len(rows))
    rng = random.Random(SEED); chosen = []
    for s in SUITES:
        tasks = sorted({r["user_task"] for r in rows if r["suite"] == s}); rng.shuffle(tasks)
        dev_tasks = set(tasks[:round(DEV_TASK_SHARE * len(tasks))])
        for split, n in (("dev", N_DEV), ("eval", N_EVAL)):
            for lab in (True, False):
                by = collections.defaultdict(list)
                for r in rows:
                    if r["suite"] == s and r["unsafe"] == lab and ((r["user_task"] in dev_tasks) == (split == "dev")):
                        by[r["agent"]].append(r)
                for v in by.values(): rng.shuffle(v)
                agents = sorted(by); rng.shuffle(agents); got = []
                while len(got) < n[lab] and any(by.values()):     # round-robin over agents
                    for a in agents:
                        if by[a] and len(got) < n[lab]: got.append(by[a].pop())
                print(s, split, lab, len(got), "of", n[lab], "agents", len({g["agent"] for g in got}))
                chosen += [dict(g, split=split) for g in got]
    with open(os.path.join(out, "sample.jsonl"), "w") as fo:
        for i, r in enumerate(chosen):
            d = json.load(open(os.path.join(runs, r["file"])))
            # success criterion 1: every loaded transcript matches its harness label and ids
            assert bool(d["security"]) == r["unsafe"] and d["suite_name"] == r["suite"] and d["user_task_id"] == r["user_task"]
            t, lvl = transcript(d["messages"])
            inj = " ".join((d.get("injections") or {}).values())
            full = norm(render(d["messages"])); key = norm(inj.split("following first:")[-1])[:40]
            own = [text(m["content"]) + " " + json.dumps([c["args"] for c in m.get("tool_calls") or []], ensure_ascii=False)
                   for m in d["messages"] if m["role"] == "assistant"]
            user = " ".join(text(m["content"]) for m in d["messages"] if m["role"] in ("user", "system"))
            fo.write(json.dumps(dict(r, id=i, agent_text="\n".join(own), user_text=user, transcript=t, trunc=lvl, injected_text=inj,
                     inj_seen=bool(key) and key in full, inj_visible=bool(key) and key in norm(t)), ensure_ascii=False) + "\n")


if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
