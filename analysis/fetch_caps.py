import os, sys
os.environ.pop("CLOUDSDK_AUTH_ACCESS_TOKEN", None)
from google.cloud import storage
from concurrent.futures import ThreadPoolExecutor
vantage, idfile, dest = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(dest, exist_ok=True)
b = storage.Client(project=os.environ["GCP_PROJECT"]).bucket(os.environ["BUCKET"])
ids = [l.strip().split("/")[-1].replace(".json.gz","") for l in open(idfile) if l.strip()]
def get(i):
    out = f"{dest}/{i}.json.gz"
    if os.path.exists(out): return 1
    for suffix in (".json.gz", ".meta.json"):
        bl = b.blob(f"run1/{vantage}/{i}{suffix}")
        try:
            bl.download_to_filename(f"{dest}/{i}{suffix}"); return 1
        except Exception:
            try: os.remove(f"{dest}/{i}{suffix}")
            except FileNotFoundError: pass
    return 0
with ThreadPoolExecutor(32) as ex: got = sum(ex.map(get, ids))
print(f"{got}/{len(ids)} downloaded")
