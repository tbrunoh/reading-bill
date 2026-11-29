"""Layer A worker: for one shard of served pages, measure raw HTML tokens, visible text tokens and language.

Each Cloud Run task reads its shard from BigQuery (MOD of a page hash), and appends one row per page to
reading_bill.layer_a. Run locally with --limit for testing.
"""
import os, sys, re, json, time, argparse, hashlib
os.environ.pop("CLOUDSDK_AUTH_ACCESS_TOKEN", None)

import tiktoken
from lxml import html as lxml_html
from tokenizers import Tokenizer
from google.cloud import bigquery

PROJECT = os.environ["GCP_PROJECT"]
SRC = f"{PROJECT}.reading_bill.pages_sharded"
DST = f"{PROJECT}.reading_bill.layer_a"

ENC = tiktoken.get_encoding("o200k_base")
HF = {}
for name, repo in [("qwen3", "Qwen/Qwen3-8B"), ("deepseek_v3", "deepseek-ai/DeepSeek-V3")]:
    try:
        HF[name] = Tokenizer.from_pretrained(repo)
    except Exception as e:  # network or gating problem: record and carry on
        print(f"tokenizer {name} unavailable: {e}", file=sys.stderr)

DROP = {"script", "style", "noscript", "template", "svg", "head", "iframe", "canvas"}
WS = re.compile(r"\s+")
CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


def visible_text(body: str) -> str:
    """Text a reader sees in the served HTML: drop non-visible elements, collapse whitespace."""
    try:
        doc = lxml_html.fromstring(CTRL.sub("", body))
        for el in list(doc.iter()):
            if isinstance(el.tag, str) and el.tag.lower() in DROP:
                el.drop_tree()
        return WS.sub(" ", doc.text_content()).strip()
    except Exception:
        return ""


def count(text: str) -> dict:
    out = {"o200k": len(ENC.encode(text, disallowed_special=()))}
    for name, tok in HF.items():
        try:
            out[name] = len(tok.encode(text, add_special_tokens=False).ids)
        except Exception:
            # pathological runs (very long strings with no breaks) overflow the pre-tokenizer regex; count in 20k-char chunks
            def safe(t, size):
                try:
                    return len(tok.encode(t, add_special_tokens=False).ids)
                except Exception:
                    if size <= 500:
                        return None
                    half = size // 2
                    parts = [safe(t[i:i + half], half) for i in range(0, len(t), half)]
                    return None if None in parts else sum(parts)
            n = sum(safe(text[i:i + 20000], 20000) or 0 for i in range(0, len(text), 20000))
            out[name] = n
            out[name + "_chunked"] = True
    return out


def html_lang(body: str) -> str:
    m = re.search(r"<html[^>]*\blang=[\"']?([A-Za-z\-]+)", body[:5000], re.I)
    return m.group(1).lower() if m else ""


def run(task: int, tasks: int, limit: int | None):
    from google.cloud import storage
    if storage.Client(project=PROJECT).bucket(os.environ["BUCKET"]).blob(f"layer_a/shard_{task:04d}.jsonl").exists():
        print(f"task {task}: already done"); return
    client = bigquery.Client(project=PROJECT)
    where = f"shard = {task}"
    sql = f"SELECT cc, origin, page, is_root_page, response_body FROM `{SRC}` WHERE {where}"
    if limit:
        sql += f" LIMIT {limit}"
    rows = client.query(sql).result(page_size=200)
    batch, t0, n = [], time.time(), 0
    for r in rows:
        body = r.response_body or ""
        text = visible_text(body)
        raw_c, txt_c = count(body), count(text)
        rec = {
            "cc": r.cc, "origin": r.origin, "page": r.page, "is_root_page": r.is_root_page,
            "html_lang": html_lang(body), "body_chars": len(body), "text_chars": len(text),
            "text_bytes": len(text.encode("utf-8")),
        }
        for k, v in raw_c.items():
            rec[f"raw_{k}"] = v
        for k, v in txt_c.items():
            rec[f"text_{k}"] = v
        rec["text_sample"] = text[:2000]
        batch.append(rec); n += 1
        if len(batch) >= 500:
            flush(client, batch); batch = []
    if batch:
        flush(client, batch)
    if OUT:
        from google.cloud import storage
        blob = storage.Client(project=PROJECT).bucket(os.environ["BUCKET"]).blob(f"layer_a/shard_{task:04d}.jsonl")
        blob.upload_from_string("\n".join(json.dumps(r) for r in OUT), content_type="application/json")
    print(f"task {task}: {n} pages in {time.time()-t0:.1f}s")


OUT = []


def flush(client, batch):
    """Collect rows in memory; one file per task is written to Cloud Storage at the end (avoids table rate limits)."""
    if os.environ.get("DRY_LOCAL"):
        print(json.dumps({k: v for k, v in batch[0].items() if k != "text_sample"}))
        return
    OUT.extend(batch)


SCHEMA = [bigquery.SchemaField(n, t) for n, t in [
    ("cc", "STRING"), ("origin", "STRING"), ("page", "STRING"), ("is_root_page", "BOOL"),
    ("html_lang", "STRING"), ("body_chars", "INT64"), ("text_chars", "INT64"), ("text_bytes", "INT64"),
    ("raw_o200k", "INT64"), ("raw_qwen3", "INT64"), ("raw_deepseek_v3", "INT64"),
    ("text_o200k", "INT64"), ("text_qwen3", "INT64"), ("text_deepseek_v3", "INT64"),
    ("text_sample", "STRING")]]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    task = int(os.environ.get("CLOUD_RUN_TASK_INDEX", 0))
    tasks = int(os.environ.get("CLOUD_RUN_TASK_COUNT", 1))
    if os.environ.get("SHARD_LIST"):
        task = [int(x) for x in os.environ["SHARD_LIST"].split("_")][task]
    run(task, tasks, a.limit)
