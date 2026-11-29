import requests, re, json, random, time, math, sys
import tiktoken
enc = tiktoken.get_encoding("o200k_base")
H = {"Accept": "text/markdown", "User-Agent": "ReadingBillResearch/1.0 (+https://tbrunoh.github.io/reading-bill/)"}
sm = requests.get("https://www.cloudflare.com/sitemap.xml", timeout=30).text
locs = re.findall(r"<loc>([^<]+)</loc>", sm)
random.seed(7); sample = random.sample(locs, 120)
rows = []
for u in sample:
    try: r = requests.get(u, headers=H, timeout=30)
    except Exception as e: continue
    b = r.text; x = r.headers.get("x-markdown-tokens")
    rows.append({"url": u, "status": r.status_code, "ctype": r.headers.get("content-type","").split(";")[0],
                 "xmt": int(x) if x and x.isdigit() else None, "bytes": len(b.encode()), "chars": len(b),
                 "utf16": len(b.encode("utf-16-le"))//2, "o200k": len(enc.encode(b, disallowed_special=()))})
    time.sleep(0.4)
json.dump(rows, open("layer_e/cloudflare_sitemap120.json","w"), indent=1)
h = [r for r in rows if r["xmt"]]
print("fetched", len(rows), "with header", len(h), "md", sum(r["ctype"]=="text/markdown" for r in rows), "403", sum(r["status"]==403 for r in rows))
for k in ("chars","utf16","bytes"):
    print(k, "exact ceil(k/4):", sum(r["xmt"]==math.ceil(r[k]/4) for r in h), "within1:", sum(abs(r["xmt"]-r[k]/4)<=1 for r in h))
import statistics as s
if h: print("o200k/xmt median", round(s.median(r["o200k"]/r["xmt"] for r in h),3), "range", round(min(r["o200k"]/r["xmt"] for r in h),2), round(max(r["o200k"]/r["xmt"] for r in h),2))
