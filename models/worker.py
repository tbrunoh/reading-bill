"""Layer C worker: each model answers each fact task from each serving format, structured data removed."""
import os, re, json, gzip, time, threading
from concurrent.futures import ThreadPoolExecutor
from google.cloud import storage
from models import ask

BUCKET = os.environ["BUCKET"]
RUN = os.environ.get("RUN_ID", "c1")
MODELS = os.environ.get("MODELS", "gemini,grok,deepseek").split(",")
FORMATS = os.environ.get("FORMATS", "aria,md_markitdown,md_trafilatura").split(",")
REPS = int(os.environ.get("REPS", "3"))
MAX_INPUT = int(os.environ.get("MAX_INPUT_TOKENS", "0"))  # 0 = no cap; else skip formats whose o200k count exceeds it
THREADS = int(os.environ.get("THREADS", "12"))
SYSTEM = ("You are an assistant reading a single web page on a user's behalf. Use only the page content provided. "
          "Do not guess. Reply with a JSON object only.")
DESC = {"served_html": "the HTML the server sent", "rendered_html": "the HTML after scripts ran in a browser",
        "aria": "the browser accessibility tree (ARIA snapshot)", "md_markitdown": "a Markdown conversion (MarkItDown)",
        "md_trafilatura": "a main-content Markdown extraction (Trafilatura)"}
Q = {"price": "What is the price of the main product or service offered on this page? Give the amount and currency as shown.",
     "phone": "What telephone number does this business or organisation list on this page? Give the number as shown.",
     "date": "On what date was this article published? Give the date in YYYY-MM-DD format."}
LD = re.compile(r"<script[^>]*application/ld\+json[^>]*>.*?</script>", re.I | re.S)
META_IP = re.compile(r"<meta[^>]*\bitemprop=[^>]*>", re.I)

def strip(fmt, text):
    text = text or ""
    if fmt.endswith("html"):
        text = META_IP.sub("", LD.sub("", text))
    return text

def main():
    task_i = int(os.environ.get("CLOUD_RUN_TASK_INDEX", 0)); n_tasks = int(os.environ.get("CLOUD_RUN_TASK_COUNT", 1))
    b = storage.Client().bucket(BUCKET)
    out_key = f"layer_c/{RUN}/results_{task_i:04d}.jsonl"
    done = set(); prior = []
    if b.blob(out_key).exists():
        prior = [json.loads(l) for l in b.blob(out_key).download_as_text().splitlines() if l.strip()]
        done = {(r["task_id"], r["model"], r["format"], r["rep"]) for r in prior if r.get("status") == 200}
    for other in [x for x in os.environ.get("DONE_FROM", "").split(",") if x]:
        for bl in b.list_blobs(prefix=f"layer_c/{other}/results_"):
            for l in bl.download_as_text().splitlines():
                if l.strip():
                    x = json.loads(l)
                    if x.get("status") == 200:
                        done.add((x["task_id"], x["model"], x["format"], 0 if os.environ.get("ANY_REP") else x["rep"]))
    tasks = [json.loads(l) for l in b.blob(f"layer_c/{RUN}/tasks.jsonl").download_as_text().splitlines() if l.strip()]
    mine = [t for i, t in enumerate(tasks) if i % n_tasks == task_i]
    results = [r for r in prior if r.get("status") == 200]; lock = threading.Lock()
    jobs = []
    for t in mine:
        if os.environ.get("LOCAL_CAPS"):
            cap = json.load(gzip.open(f"{os.environ['LOCAL_CAPS']}/{t['sample_id']}.json.gz"))
        else:
            cap = json.loads(gzip.decompress(b.blob(f"run1/africa-south1/{t['sample_id']}.json.gz").download_as_bytes()))
        for fmt in FORMATS:
            ntok = cap["meta"].get(f"tok_{fmt}_o200k") or 0
            content = strip(fmt, cap["formats"].get(fmt))
            for m in MODELS:
                for rep in range(REPS):
                    if (t["task_id"], m, fmt, rep) in done: continue
                    jobs.append((t, fmt, content, ntok, m, rep))
    def run(j):
        t, fmt, content, ntok, m, rep = j
        base = {"task_id": t["task_id"], "sample_id": t["sample_id"], "cc": t["cc"], "fact": t["fact"], "model": m,
                "format": fmt, "rep": rep, "o200k_page": ntok, "run": RUN}
        if not content.strip():
            r = {"status": "empty_format"}
        elif MAX_INPUT and ntok > MAX_INPUT:
            r = {"status": "over_cap"}
        else:
            user = (f"Below is {DESC[fmt]} of a web page ({t['url']}).\n\n<page>\n{content}\n</page>\n\n"
                    f"Question: {Q[t['fact']]}\nReply with JSON only: {{\"answer\": <string, or null if the page does not state it>}}")
            try: r = ask(m, SYSTEM, user, 1024)
            except Exception as e: r = {"status": "client_error", "error": str(e)[:300]}
        rec = {**base, **r}
        with lock:
            results.append(rec)
            if len(results) % 25 == 0:
                b.blob(out_key).upload_from_string("\n".join(json.dumps(x, ensure_ascii=False) for x in results), content_type="application/json")
    t0 = time.time()
    with ThreadPoolExecutor(THREADS) as ex: list(ex.map(run, jobs))
    b.blob(out_key).upload_from_string("\n".join(json.dumps(r, ensure_ascii=False) for r in results), content_type="application/json")
    print(f"task {task_i}: {len(jobs)} calls in {time.time()-t0:.0f}s, ok {sum(r.get('status')==200 for r in results)}")

if __name__ == "__main__":
    main()
