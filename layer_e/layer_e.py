import requests, re, json, sys, math, time
import tiktoken
from tokenizers import Tokenizer
enc = tiktoken.get_encoding("o200k_base")
tk = {"o200k": lambda t: len(enc.encode(t, disallowed_special=()))}
for name, rid in [("qwen3","Qwen/Qwen3-8B"),("deepseek_v3","deepseek-ai/DeepSeek-V3")]:
    try:
        T = Tokenizer.from_pretrained(rid); tk[name] = (lambda T: lambda t: len(T.encode(t).ids))(T)
    except Exception as e: print("tok fail", name, e, file=sys.stderr)
H = {"Accept": "text/markdown", "User-Agent": "ReadingBillResearch/1.0 (+https://tbrunoh.github.io/reading-bill/)"}
base = "https://www.cloudflare.com"
locales = ["", "/fr-fr", "/de-de", "/es-es", "/pt-br", "/ja-jp", "/ko-kr", "/zh-cn", "/zh-tw", "/it-it", "/id-id", "/th-th", "/vi-vn", "/ru-ru", "/tr-tr", "/pl-pl", "/nl-nl", "/sv-se", "/es-la"]
paths = ["/", "/learning/ai/what-is-large-language-model/", "/learning/ddos/what-is-a-ddos-attack/", "/learning/dns/what-is-dns/", "/plans/", "/application-services/products/cdn/"]
rows = []
for loc in locales:
    for p in paths:
        url = base + loc + p
        try:
            r = requests.get(url, headers=H, timeout=30)
        except Exception as e:
            print("ERR", url, e, file=sys.stderr); continue
        body = r.text
        rec = {"url": url, "locale": loc.strip("/") or "en-us", "status": r.status_code,
               "ctype": r.headers.get("content-type","").split(";")[0],
               "x_markdown_tokens": int(r.headers["x-markdown-tokens"]) if r.headers.get("x-markdown-tokens","").isdigit() else None,
               "x_original_tokens": r.headers.get("x-original-tokens"),
               "bytes": len(body.encode("utf-8")), "chars": len(body)}
        for k, f in tk.items(): rec[f"tok_{k}"] = f(body)
        rows.append(rec); print(json.dumps({k: rec[k] for k in ("locale","status","ctype","x_markdown_tokens","bytes","chars","tok_o200k")}), url, flush=True)
        time.sleep(0.5)
json.dump(rows, open("layer_e/cloudflare_www.json","w"), indent=1)
