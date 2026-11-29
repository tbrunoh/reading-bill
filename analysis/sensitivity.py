"""Sensitivity checks requested by the independent audit. Writes out/sensitivity.json."""
import json, re, sys
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from score_c import digits
rng = np.random.default_rng(7)
S = {}
R = json.load(open("out/results.json"))
DEEP = ["ke","za","bw","na","zw","ng","gh","rw","tz","ug","tg","sn","ci","et","eg","ma","ao","mz"]
AF = {"swh","kin","amh","hau","yor","zul","som","afr","xho","ibo","gaz","orm","tir","lug","nya","sna","wol","run","lin","mlg","sot","tsn","nso","ewe","twi","aka","fon"}

# 1. phone scoring rule: last listed number (original) against any listed number (final)
a = pd.read_csv("out/layer_c_answers.csv")
keys = {json.loads(l)["task_id"]: json.loads(l)["key"] for l in open("data/layer_c_tasks.jsonl")}
first = a.sort_values("rep").drop_duplicates(["task_id", "model", "format"])
def old(r):
    if r.fact != "phone": return bool(r.correct)
    s = r.answer if isinstance(r.answer, str) else ""
    return len(digits(s)) >= 7 and digits(s)[-7:] == keys[r.task_id]["digits_tail9"][-7:]
first["old"] = first.apply(old, axis=1)
M = ["claude", "gpt", "gemini", "grok", "deepseek"]; L = ["aria", "md_markitdown", "md_trafilatura"]
idx = first.set_index(["task_id", "model", "format"]).index
bal = set(json.load(open("data/c_topup_ids.json")))
comp = [t for t in bal if all((t, m, f) in idx for m in M for f in L)]
B = first[first.task_id.isin(comp) & first.format.isin(L)]
S["scoring_rule"] = {"pooled_lean": {f: {"original": float(x.old.mean()), "final": float(x.correct.mean())} for f, x in B.groupby("format")}}
for m, fl in [("deepseek", ["served_html", "rendered_html", "aria"]), ("claude", ["served_html", "aria"])]:
    t = [x for x in comp if all((x, m, f) in idx for f in fl)]
    y = first[(first.model == m) & first.task_id.isin(t) & first.format.isin(fl)]
    S["scoring_rule"][m] = {"n": len(t), **{f: {"original": float(z.old.mean()), "final": float(z.correct.mean())} for f, z in y.groupby("format")}}
tasks = [json.loads(l) for l in open("data/layer_c_tasks.jsonl")]
S["phone_keys_from_tel_links"] = {"balanced": sum(1 for t in tasks if t["task_id"] in set(comp) and t["fact"] == "phone" and t["key"].get("source") == "tel_link"),
                                  "balanced_phone": sum(1 for t in tasks if t["task_id"] in set(comp) and t["fact"] == "phone"),
                                  "all": sum(1 for t in tasks if t["fact"] == "phone" and t["key"].get("source") == "tel_link"),
                                  "all_phone": sum(1 for t in tasks if t["fact"] == "phone")}

# 2. bilingual pairs without adult, gambling and piracy sites
P = pd.read_csv("data/pairs_verified.csv")
bad = re.compile(r"xxx|porn|xnxx|xvix|zoo\d|pizda|bigass|brunette|afropari|melbet|mp3paw|modapk|softonic")
P["flag"] = P.pair.str.split("|").str[0].str.contains(bad)
b = pd.read_parquet("data/layer_b.parquet"); af = b[b.vantage == "africa-south1"]
rows = []
for _, p in P.iterrows():
    s = af[af.pair_id == p.pair]; en = s[s.pair_lang == "en"]; lo = s[s.pair_lang != "en"]
    rows.append({"flag": bool(p.flag), "lang": p.lang, "aria": float(lo.tok_aria_o200k.iloc[0] / en.tok_aria_o200k.iloc[0]),
                 "text": float(p.L_text), "html": float(p.html_ratio), "chars": float(p.L_chars)})
Q = pd.DataFrame(rows)
def bm(v):
    v = np.asarray(v, float); v = v[~np.isnan(v)]; bs = [np.median(rng.choice(v, len(v))) for _ in range(4000)]
    return {"median": float(np.median(v)), "ci": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}
S["pairs"] = {"total": int(len(Q)), "flagged": int(Q.flag.sum()), "chars_ratio_range": [float(Q.chars.min()), float(Q.chars.max())],
              "clean": {k: bm(Q[~Q.flag][k]) for k in ["text", "aria", "html"]}, "clean_n": int((~Q.flag).sum())}

# 3. H1 on local language pages only
lid = pd.read_parquet("data/layer_b_lid.parquet")
ok = af.merge(lid, on="sample_id"); ok = ok[(ok.outcome == "ok") & ok.cc.isin(DEEP)]
Lmap = {r["lang"]: r["text_ratio"] for r in R["H2"]["by_lang"] if r["n"] >= 5}
iso2 = {"amh": "am", "yor": "yo", "som": "so", "swh": "sw", "afr": "af", "kin": "rw", "hau": "ha", "zul": "zu"}
ok["iso"] = ok.lid.str.split("_").str[0]; loc = ok[ok.iso.isin(iso2)].copy()
loc["markup"] = (loc.tok_aria_o200k - loc.tok_visible_text_o200k).astype(float).clip(lower=0)
loc["L"] = loc.iso.map(lambda i: Lmap.get(iso2[i])); loc["prem"] = loc.tok_visible_text_o200k.astype(float) * (loc.L - 1) / loc.L
S["H1_local_pages"] = {"pages": int(len(loc)), "share_of_readable": float(len(loc) / len(ok)), "median_markup": float(loc.markup.median()),
                       "median_premium": float(loc.prem.median()), "markup_exceeds_premium": float((loc.markup > loc.prem).mean())}

# 4. format medians on the random strata only
rnd = ok[ok.stratum.isin(["random_root", "random_inner"])]
F = ["served_html", "rendered_html", "aria", "md_markitdown", "md_trafilatura", "visible_text"]
S["random_strata_formats"] = {"n": int(len(rnd)), **{f: float(rnd[f"tok_{f}_o200k"].astype(float).median()) for f in F}}

# 5. Layer A pages with no visible text in the served HTML
A = pd.read_parquet("data/layer_a_deep_plat.parquet"); z = A.text_o200k == 0
S["zero_text"] = {"share": float(z.mean()), "ethiopia": float(z[A.cc == "et"].mean()),
                  "median_share_excluding": float((A[~z].text_o200k / A[~z].raw_o200k).median())}

# 6. H5 on the 18 countries only
la = pd.read_parquet("data/layer_a_lid.parquet"); la = la[la.is_deep & (la.text_o200k >= 50) & (la.lid != "und")]
la["iso"] = la.lid.str.split("_").str[0]; e = (np.ceil(la.text_chars / 4) - la.text_o200k) / la.text_o200k
S["H5_deep_only"] = {"english": float(e[la.iso == "eng"].median()), "african": float(e[la.iso.isin(AF)].median())}

# 7. markdown responses and who serves them
afr = af[~af.cc.isin(["in", "br", "us"])].copy(); afr["md"] = afr.md_neg_type.fillna("").str.startswith("text/markdown")
x = afr[afr.md]; S["markdown_served_by_cloudflare"] = {"africa_md": int(len(x)), "cloudflare": int((x.server.fillna("").str.lower() == "cloudflare").sum())}

json.dump(S, open("out/sensitivity.json", "w"), indent=1)
print(json.dumps(S, indent=1))
