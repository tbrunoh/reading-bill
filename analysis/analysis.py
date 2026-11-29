"""Confirmatory and descriptive analysis for The Reading Bill. Writes out/results.json."""
import json, glob, gzip, math, re, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
rng = np.random.default_rng(20261129)
R = {}
DEEP = ["ke","za","bw","na","zw","ng","gh","rw","tz","ug","tg","sn","ci","et","eg","ma","ao","mz"]
COMP = ["in","br","us"]
NAMES = {"ke":"Kenya","za":"South Africa","bw":"Botswana","na":"Namibia","zw":"Zimbabwe","ng":"Nigeria","gh":"Ghana","rw":"Rwanda",
         "tz":"Tanzania","ug":"Uganda","tg":"Togo","sn":"Senegal","ci":"Ivory Coast","et":"Ethiopia","eg":"Egypt","ma":"Morocco",
         "ao":"Angola","mz":"Mozambique","in":"India","br":"Brazil","us":"United States"}
AFR_LID = {"swh","kin","amh","hau","yor","zul","som","afr","xho","ibo","gaz","orm","tir","lug","nya","sna","wol","run","lin","mlg","sot","tsn","nso","ewe","twi","aka","fon"}

def wmedian(x, w):
    x = np.asarray(x, float); w = np.asarray(w, float); o = np.argsort(x); x, w = x[o], w[o]
    c = np.cumsum(w); return float(x[np.searchsorted(c, c[-1] / 2)])

def boot_by_site(df, stat, n=1000, site="origin"):
    sites = df[site].unique(); g = {s: d for s, d in df.groupby(site)}; out = []
    for _ in range(n):
        pick = rng.choice(sites, len(sites), replace=True)
        out.append(stat(pd.concat([g[s] for s in pick])))
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]

# ---------- frame weights ----------
frame = pd.read_parquet("data/la")[["cc","origin","country_rank"]].drop_duplicates(["cc","origin"])
# ---------- Layer A ----------
A = pd.read_parquet("data/layer_a_deep_plat.parquet")
A = A.merge(frame, on=["cc","origin"], how="left", suffixes=("","_f"))
A["w"] = 1000 / A["country_rank"].fillna(10000)
A["share"] = A.text_o200k / A.raw_o200k
R["A"] = {"rows_total": 256018, "rows_expected": 256703, "deep_pages": int(len(A)),
          "deep_sites": int(A.origin.nunique()),
          "median_raw": float(A.raw_o200k.median()), "median_text": float(A.text_o200k.median()),
          "median_share": float(A.share.median()), "aggregate_share": float(A.text_o200k.sum() / A.raw_o200k.sum()),
          "wmedian_raw": wmedian(A.raw_o200k, A.w), "wmedian_share": wmedian(A.share, A.w),
          "und_share": float((A.lid == "und").mean())}
allA = pd.read_parquet("data/layer_a_lid.parquet")
grp = np.where(allA.is_deep, "deep", np.where(allA.is_comparator, "comparator", "other_africa"))
allA["grp"] = grp; allA = allA[allA.raw_o200k > 0]
R["A"]["groups"] = {g: {"pages": int(len(x)), "median_raw": float(x.raw_o200k.median()), "median_text": float(x.text_o200k.median()),
                        "median_share": float((x.text_o200k / x.raw_o200k).median())} for g, x in allA.groupby("grp")}
R["A"]["countries"] = [{"cc": c, "name": NAMES[c], "pages": int(len(x)), "median_raw": float(x.raw_o200k.median()),
                        "median_text": float(x.text_o200k.median()), "median_share": float(x.share.median())}
                       for c, x in A.groupby("cc")]
lang = A[A.lid != "und"].lid.str.split("_").str[0]
R["A"]["language_mix"] = {k: float(v) for k, v in lang.value_counts(normalize=True).head(12).items()}
R["A"]["african_language_share"] = float(lang.isin(AFR_LID).mean())
plats = ["Wix","Shopify","WooCommerce","Divi","Elementor","WordPress Block Editor","WordPress","wpBakery","Joomla","Webflow","Drupal","Odoo"]
pl = []
for p in plats:
    s = A[A.plat.fillna("").str.split("|").apply(lambda x: p in x)]
    pl.append({"platform": p, "pages": int(len(s)), "median_raw": float(s.raw_o200k.median()), "median_text": float(s.text_o200k.median()),
               "over_200k": float((s.raw_o200k > 200000).mean())})
none = A[A.plat.fillna("") == ""]
pl.append({"platform": "No platform detected", "pages": int(len(none)), "median_raw": float(none.raw_o200k.median()),
           "median_text": float(none.text_o200k.median()), "over_200k": float((none.raw_o200k > 200000).mean())})
R["A"]["platforms"] = pl
R["A"]["over_200k_all"] = float((A.raw_o200k > 200000).mean())

# ---------- H5: divide by four ----------
L = allA[(allA.text_o200k >= 50) & (allA.lid != "und")].copy()
L["iso"] = L.lid.str.split("_").str[0]
L["err_chars"] = (np.ceil(L.text_chars / 4) - L.text_o200k) / L.text_o200k
L["err_bytes"] = (np.ceil(L.text_bytes / 4) - L.text_o200k) / L.text_o200k
keep = [l for l, n in L.iso.value_counts().items() if n >= 40]
h5 = []
for l in keep:
    x = L[L.iso == l]
    bc = [np.median(rng.choice(x.err_chars.values, len(x))) for _ in range(500)]
    h5.append({"lang": l, "n": int(len(x)), "err_chars": float(x.err_chars.median()), "err_bytes": float(x.err_bytes.median()),
               "ci_chars": [float(np.percentile(bc, 2.5)), float(np.percentile(bc, 97.5))], "african": l in AFR_LID})
R["H5"] = {"by_language": sorted(h5, key=lambda r: r["err_chars"])}
eng = L[L.iso == "eng"]; afr = L[L.iso.isin(AFR_LID)]
R["H5"]["english"] = {"chars": float(eng.err_chars.median()), "bytes": float(eng.err_bytes.median()), "n": int(len(eng))}
R["H5"]["african"] = {"chars": float(afr.err_chars.median()), "bytes": float(afr.err_bytes.median()), "n": int(len(afr))}
R["H5"]["gap_pp_chars"] = 100 * (R["H5"]["english"]["chars"] - R["H5"]["african"]["chars"])
R["H5"]["gap_pp_bytes"] = 100 * (R["H5"]["english"]["bytes"] - R["H5"]["african"]["bytes"])
R["H5"]["rejected_chars"] = abs(R["H5"]["gap_pp_chars"]) < 10
R["H5"]["rejected_bytes"] = abs(R["H5"]["gap_pp_bytes"]) < 10
raw = allA[allA.raw_o200k > 1000]
R["H5"]["raw_html_err_chars"] = float(((np.ceil(raw.body_chars / 4) - raw.raw_o200k) / raw.raw_o200k).median())

# ---------- Layer B ----------
B = pd.read_parquet("data/layer_b.parquet"); lid = pd.read_parquet("data/layer_b_lid.parquet")
af = B[B.vantage == "africa-south1"].merge(lid, on="sample_id", how="left")
us = B[B.vantage == "us-central1"]
af["grp"] = np.where(af.cc.isin(COMP), "comparator", "africa")
oc = af[af.grp == "africa"].outcome.value_counts()
R["B"] = {"pages": int(len(af)), "africa_pages": int((af.grp == "africa").sum()), "outcomes_africa": {k: int(v) for k, v in oc.items()},
          "unreadable_share_africa": float(1 - oc.get("ok", 0) / oc.sum())}
occ = af[af.grp == "comparator"].outcome.value_counts()
R["B"]["unreadable_share_comparator"] = float(1 - occ.get("ok", 0) / occ.sum()); R["B"]["comparator_pages"] = int(occ.sum())
m = af.merge(us, on="sample_id", suffixes=("_af", "_us"))
R["B"]["vantage_pairs"] = int(len(m)); R["B"]["vantage_same_outcome"] = float((m.outcome_af == m.outcome_us).mean())
both = m[(m.outcome_af == "ok") & (m.outcome_us == "ok")]
r = (both.tok_aria_o200k_af / both.tok_aria_o200k_us).astype(float)
R["B"]["vantage_aria_within10"] = float(((r > 0.9) & (r < 1.1)).mean())
ok = af[(af.outcome == "ok") & (af.grp == "africa")].copy()
F = ["served_html", "rendered_html", "aria", "md_markitdown", "md_trafilatura", "visible_text"]
R["B"]["format_median"] = {f: float(ok[f"tok_{f}_o200k"].astype(float).median()) for f in F}
R["B"]["format_median_qwen3"] = {f: float(ok[f"tok_{f}_qwen3"].astype(float).median()) for f in F}
R["B"]["format_median_deepseek"] = {f: float(ok[f"tok_{f}_deepseek_v3"].astype(float).median()) for f in F}
R["B"]["ok_pages_africa"] = int(len(ok))
# H6 adoption
af["md"] = af.md_neg_type.fillna("").str.startswith("text/markdown")
afr_md = af[af.grp == "africa"].md; com_md = af[af.grp == "comparator"].md
def newcombe(x1, n1, x2, n2, z=1.96):
    def wilson(x, n):
        p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return c - h, c + h
    l1, u1 = wilson(x1, n1); l2, u2 = wilson(x2, n2); p1, p2 = x1 / n1, x2 / n2; d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
d, lo, hi = newcombe(int(afr_md.sum()), len(afr_md), int(com_md.sum()), len(com_md))
R["H6"] = {"africa_md": int(afr_md.sum()), "africa_n": int(len(afr_md)), "comp_md": int(com_md.sum()), "comp_n": int(len(com_md)),
           "africa_rate": float(afr_md.mean()), "comp_rate": float(com_md.mean()), "diff": d, "ci": [lo, hi],
           "header_pages": int(af.md_neg_header_tokens.notna().sum()), "rejected": bool(afr_md.mean() >= com_md.mean())}

# ---------- pairs: H2 ----------
pairs = pd.read_csv("data/pairs_verified.csv")
pb = af.set_index("url")
rows = []
for _, p in pairs.iterrows():
    sub = af[af.pair_id == p.pair]
    en = sub[sub.pair_lang == "en"]; lo_ = sub[sub.pair_lang != "en"]
    if len(en) == 1 and len(lo_) == 1:
        rows.append({"pair": p.pair, "lang": p.lang, "aria_ratio": float(lo_.tok_aria_o200k.iloc[0] / en.tok_aria_o200k.iloc[0]),
                     "text_ratio": float(p.L_text), "html_ratio": float(p.html_ratio)})
P = pd.DataFrame(rows)
def bmed(v): v = np.asarray(v, float); v = v[~np.isnan(v)]; b = [np.median(rng.choice(v, len(v))) for _ in range(2000)]; return float(np.median(v)), [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]
a_med, a_ci = bmed(P.aria_ratio); t_med, t_ci = bmed(P.text_ratio); h_med, h_ci = bmed(P.html_ratio)
R["H2"] = {"pairs": int(len(P)), "aria_ratio": a_med, "aria_ci": a_ci, "text_ratio": t_med, "text_ci": t_ci, "html_ratio": h_med, "html_ci": h_ci,
           "rejected": a_ci[0] < 1.25,
           "by_lang": [{"lang": l, "n": int(len(x)), "text_ratio": float(x.text_ratio.median()), "aria_ratio": float(x.aria_ratio.median()),
                        "html_ratio": float(x.html_ratio.median())} for l, x in P.groupby("lang")]}
Lmap = {r["lang"]: r["text_ratio"] for r in R["H2"]["by_lang"] if r["n"] >= 5}
iso2 = {"amh": "am", "yor": "yo", "som": "so", "swh": "sw", "afr": "af", "kin": "rw", "hau": "ha", "zul": "zu"}

# ---------- H1 (primary: aria, o200k, 18 deep, weighted) ----------
d1 = ok[ok.cc.isin(DEEP)].copy()
d1 = d1.merge(frame, on=["cc", "origin"], how="left"); d1["w"] = 1000 / d1.country_rank.fillna(10000)
d1["markup"] = (d1.tok_aria_o200k - d1.tok_visible_text_o200k).astype(float).clip(lower=0)
def prem(r):
    iso = str(r.lid).split("_")[0]; L_ = Lmap.get(iso2.get(iso, ""), None)
    if L_ is None or L_ <= 1: return 0.0
    return float(r.tok_visible_text_o200k) * (L_ - 1) / L_
d1["premium"] = d1.apply(prem, axis=1)
h1 = []
for c, x in d1.groupby("cc"):
    h1.append({"cc": c, "name": NAMES[c], "pages": int(len(x)), "markup_wmedian": wmedian(x.markup, x.w), "premium_wmedian": wmedian(x.premium, x.w),
               "premium_p90": float(np.percentile(x.premium, 90)), "aria_wmedian": wmedian(x.tok_aria_o200k.astype(float), x.w)})
below = sum(1 for r in h1 if r["markup_wmedian"] < r["premium_wmedian"])
R["H1"] = {"countries": h1, "countries_markup_below_premium": below, "rejected": below >= 9,
           "markup_share_aria": float((d1.markup / d1.tok_aria_o200k.astype(float)).median())}

# ---------- H3: mixed model ----------
import statsmodels.formula.api as smf
tech = pd.read_parquet("data/tech").drop_duplicates("page")
order = ["Wix", "Shopify", "WooCommerce", "Elementor", "Divi", "wpBakery", "WordPress", "Joomla", "Drupal", "Webflow", "Odoo", "YouCan"]
def prim(x):
    x = list(x) if isinstance(x, (list, np.ndarray)) else []
    for o in order:
        if o in x: return o
    return x[0] if x else "none"
tech["platform"] = tech.platforms.apply(prim)
def fit(df, y):
    df = df.copy(); df["y"] = np.log1p(df[y]); df["g"] = 1
    md = smf.mixedlm("y ~ C(page_type)", df, groups="g", re_formula="0",
                     vc_formula={"platform": "0 + C(platform)", "country": "0 + C(cc)"}).fit(reml=True)
    vc = dict(zip(md.model.exog_vc.names, md.vcomp)); res = md.scale
    tot = vc["platform"] + vc["country"] + res
    return {"platform_var": float(vc["platform"]), "country_var": float(vc["country"]), "resid_var": float(res),
            "platform_share": float(vc["platform"] / tot), "country_share": float(vc["country"] / tot), "n": int(len(df)),
            "platforms": int(df.platform.nunique())}
hb = d1.merge(tech[["page", "platform"]], left_on="url", right_on="page", how="left")
hb["platform"] = hb.platform.fillna("none"); hb["page_type"] = np.where(hb.stratum == "random_root", "root", "inner")
R["H3"] = {"primary_aria_layerB": fit(hb, "markup"), "join_rate": float(hb.page.notna().mean())}
ha = A.merge(tech[["page", "platform"]], on="page", how="left"); ha["platform"] = ha.platform.fillna("none")
ha["page_type"] = np.where(ha.is_root_page, "root", "inner"); ha["markup_html"] = (ha.raw_o200k - ha.text_o200k).clip(lower=0)
R["H3"]["secondary_html_layerA"] = fit(ha.sample(40000, random_state=1), "markup_html")
p, c = R["H3"]["primary_aria_layerB"]["platform_share"], R["H3"]["primary_aria_layerB"]["country_share"]
R["H3"]["rejected"] = not (p > c)

json.dump(R, open("out/results_partial.json", "w"), indent=1, default=float)
print(json.dumps({k: (v if k not in ("A",) else {kk: vv for kk, vv in v.items() if kk not in ("countries", "platforms", "groups")}) for k, v in R.items()}, indent=1, default=float)[:6000])
