"""Layer C scoring and H4. Appends to out/results_partial.json -> out/results.json."""
import json, glob, math, sys
import numpy as np, pandas as pd
from scipy.stats import binomtest
sys.path.insert(0, "src")
from score_c import parse_answer, correct

keys = {json.loads(l)["task_id"]: json.loads(l) for l in open("data/layer_c_tasks.jsonl")}
bal_ids = set(json.load(open("data/c_topup_ids.json")))
rows = []
for p in sorted(glob.glob("data/lc/*/results_*.jsonl")):
    if "smoke" in p or "batch_test" in p: continue
    for l in open(p):
        if l.strip():
            r = json.loads(l)
            if r.get("status") == 200: rows.append(r)
df = pd.DataFrame(rows).sort_values(["task_id", "model", "format", "rep"])
df = df.drop_duplicates(["task_id", "model", "format", "rep"])
df["answer"] = df.text.map(parse_answer)
df["correct"] = [correct(r.fact, keys[r.task_id]["key"], r.answer) for r in df.itertuples()]
df["abstain"] = ~df.answer.apply(lambda a: isinstance(a, str) and bool(a.strip()))
for c in ["input_tokens", "output_tokens", "reasoning_tokens"]:
    df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
df["tokens"] = df.input_tokens + df.output_tokens + df.reasoning_tokens
first = df.sort_values("rep").drop_duplicates(["task_id", "model", "format"])  # one answer per cell
M = ["claude", "gpt", "gemini", "grok", "deepseek"]; LEAN = ["aria", "md_markitdown", "md_trafilatura"]
cell = first.set_index(["task_id", "model", "format"])
complete = [t for t in bal_ids if all((t, m, f) in cell.index for m in M for f in LEAN)]
B = first[first.task_id.isin(complete) & first.format.isin(LEAN)]

def wilson(k, n, z=1.96):
    if n == 0: return [None, None]
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [c - h, c + h]

out = {"answers_total": int(len(df)), "cells": int(len(first)), "balanced_questions": len(complete)}
out["balanced_fact_mix"] = B.drop_duplicates("task_id").fact.value_counts().to_dict()
fmt = []
for f, x in B.groupby("format"):
    k, n = int(x.correct.sum()), len(x)
    fmt.append({"format": f, "n": n, "accuracy": k / n, "ci": wilson(k, n), "abstain": float(x.abstain.mean()),
                "median_page_o200k": float(x.o200k_page.median()), "mean_tokens_per_call": float(x.tokens.mean()),
                "tokens_per_correct": float(x.tokens.sum() / max(k, 1))})
out["by_format_pooled"] = fmt
mf = []
for (m, f), x in B.groupby(["model", "format"]):
    k, n = int(x.correct.sum()), len(x)
    mf.append({"model": m, "format": f, "n": n, "accuracy": k / n, "ci": wilson(k, n), "abstain": float(x.abstain.mean()),
               "mean_input": float(x.input_tokens.mean()), "tokens_per_correct": float(x.tokens.sum() / max(k, 1))})
out["by_model_format"] = mf
fact = []
for (f, fa), x in B.groupby(["format", "fact"]):
    k, n = int(x.correct.sum()), len(x); fact.append({"format": f, "fact": fa, "n": n, "accuracy": k / n})
out["by_format_fact"] = fact
# McNemar between lean formats, pooled over models, paired on (task, model)
piv = B.pivot_table(index=["task_id", "model"], columns="format", values="correct", aggfunc="first")
mc = []
for a, b in [("aria", "md_markitdown"), ("aria", "md_trafilatura"), ("md_markitdown", "md_trafilatura")]:
    x = piv[[a, b]].dropna(); n01 = int(((x[a] == True) & (x[b] == False)).sum()); n10 = int(((x[a] == False) & (x[b] == True)).sum())
    p = binomtest(n01, n01 + n10, 0.5).pvalue if n01 + n10 else 1.0
    mc.append({"a": a, "b": b, "a_only": n01, "b_only": n10, "p": float(p)})
out["mcnemar"] = mc
# H4: rank by tokens per page versus by cost (tokens) per correct fact
rank_tokens = [r["format"] for r in sorted(fmt, key=lambda r: r["median_page_o200k"])]
rank_cost = [r["format"] for r in sorted(fmt, key=lambda r: r["tokens_per_correct"])]
rank_acc = [r["format"] for r in sorted(fmt, key=lambda r: -r["accuracy"])]
out["H4"] = {"rank_by_tokens": rank_tokens, "rank_by_cost_per_correct": rank_cost, "rank_by_accuracy": rank_acc,
             "rejected": rank_tokens == rank_cost}
# HTML comparisons on the balanced questions: DeepSeek (served, rendered) and Claude (served)
html = []
for m, fl in [("deepseek", ["served_html", "rendered_html", "aria", "md_markitdown", "md_trafilatura"]),
              ("claude", ["served_html", "aria", "md_markitdown", "md_trafilatura"])]:
    tids = [t for t in complete if all((t, m, f) in cell.index for f in fl)]
    x = first[(first.model == m) & first.task_id.isin(tids) & first.format.isin(fl)]
    for f, y in x.groupby("format"):
        k, n = int(y.correct.sum()), len(y)
        html.append({"model": m, "format": f, "n": n, "accuracy": k / n, "ci": wilson(k, n), "mean_input": float(y.input_tokens.mean()),
                     "tokens_per_correct": float(y.tokens.sum() / max(k, 1))})
out["html_comparison"] = html
# consistency across repeats (DeepSeek, lean, 3 reps)
ds = df[(df.model == "deepseek") & df.format.isin(LEAN)]
g = ds.groupby(["task_id", "format"]).correct.agg(["count", "mean"]); g = g[g["count"] >= 3]
out["deepseek_repeat_agreement"] = float(((g["mean"] == 0) | (g["mean"] == 1)).mean())
out["deepseek_all735"] = [{"format": f, "n": int(len(y)), "accuracy": float(y.correct.mean())}
                          for f, y in first[(first.model == "deepseek") & first.format.isin(LEAN)].groupby("format")]
df[["task_id", "model", "format", "rep", "fact", "cc", "answer", "correct", "input_tokens", "output_tokens", "reasoning_tokens", "o200k_page", "run"]].to_csv("out/layer_c_answers.csv", index=False)
R = json.load(open("out/results_partial.json")); R["C"] = out
json.dump(R, open("out/results.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float)[:7000])
