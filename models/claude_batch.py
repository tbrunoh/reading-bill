"""Claude Fable 5.2 on served HTML through the Anthropic Message Batches API (half price). MODE=submit or collect."""
import os, json, gzip, time, requests
from google.cloud import storage
from worker import SYSTEM, DESC, Q, strip
B = storage.Client().bucket(os.environ["BUCKET"])
RUN = os.environ.get("RUN_ID", "c4"); FMT = os.environ.get("FORMAT", "served_html")
H = {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
     "anthropic-workspace-id": os.environ.get("ANTHROPIC_WORKSPACE_ID", ""), "content-type": "application/json"}
API = "https://api.anthropic.com/v1/messages/batches"
tasks = [json.loads(l) for l in B.blob(f"layer_c/{RUN}/tasks.jsonl").download_as_text().splitlines() if l.strip()]
byid = {t["task_id"]: t for t in tasks}
def cid(t): return t["task_id"].replace(":", "__")
if os.environ.get("MODE", "submit") == "submit":
    reqs = []
    for t in tasks:
        cap = json.loads(gzip.decompress(B.blob(f"run1/africa-south1/{t['sample_id']}.json.gz").download_as_bytes()))
        content = strip(FMT, cap["formats"].get(FMT))
        user = (f"Below is {DESC[FMT]} of a web page ({t['url']}).\n\n<page>\n{content}\n</page>\n\n"
                f"Question: {Q[t['fact']]}\nReply with JSON only: {{\"answer\": <string, or null if the page does not state it>}}")
        reqs.append({"custom_id": cid(t), "params": {"model": "claude-fable-5-2", "max_tokens": 1024, "system": SYSTEM,
                     "messages": [{"role": "user", "content": user}]}})
    r = requests.post(API, headers=H, json={"requests": reqs}, timeout=600)
    print(r.status_code, r.text[:300]); r.raise_for_status()
    B.blob(f"layer_c/{RUN}/batch_id.txt").upload_from_string(r.json()["id"])
else:
    bid = B.blob(f"layer_c/{RUN}/batch_id.txt").download_as_text().strip()
    while True:
        s = requests.get(f"{API}/{bid}", headers=H, timeout=60).json()
        print(s.get("processing_status"), s.get("request_counts"), flush=True)
        if s.get("processing_status") == "ended": break
        time.sleep(60)
    out = []
    for line in requests.get(s["results_url"], headers=H, timeout=600).text.splitlines():
        if not line.strip(): continue
        x = json.loads(line); tid = x["custom_id"].replace("__", ":"); t = byid[tid]
        base = {"task_id": tid, "sample_id": t["sample_id"], "cc": t["cc"], "fact": t["fact"], "model": "claude",
                "format": FMT, "rep": 0, "run": RUN, "batch": True}
        res = x.get("result", {})
        if res.get("type") == "succeeded":
            m = res["message"]; u = m.get("usage", {})
            base.update({"status": 200, "text": "".join(b.get("text", "") for b in m.get("content", []) if b.get("type") == "text"),
                         "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"), "stop": m.get("stop_reason")})
        else:
            base.update({"status": res.get("type", "error"), "error": json.dumps(res.get("error", {}))[:400]})
        out.append(base)
    B.blob(f"layer_c/{RUN}/results_0000.jsonl").upload_from_string("\n".join(json.dumps(r, ensure_ascii=False) for r in out))
    print("collected", len(out))
