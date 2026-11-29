"""Assemble the Layer B table from per-page capture files (json.gz meta, or meta.json for pages with no capture)."""
import glob, gzip, json, os, sys
import pandas as pd
os.environ.pop("CLOUDSDK_AUTH_ACCESS_TOKEN", None)
rows = []
for d in sys.argv[1:]:
    for p in glob.glob(f"{d}/*.json.gz"):
        try: rows.append(json.load(gzip.open(p))["meta"])
        except Exception as e: print("bad", p, e)
    for p in glob.glob(f"{d}/*.meta.json"):
        rows.append(json.load(open(p)))
df = pd.DataFrame(rows)
for c in df.columns:
    if c.startswith(("tok_", "chars_")) or c in ("status", "md_neg_status", "md_neg_header_tokens", "md_neg_bytes"):
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
df = df.drop_duplicates(["sample_id", "vantage"], keep="last")
df.to_parquet("data/layer_b.parquet")
from google.cloud import bigquery
bq = bigquery.Client(project=os.environ["GCP_PROJECT"])
bq.load_table_from_dataframe(df, f"{os.environ['GCP_PROJECT']}.reading_bill.layer_b_v2",
    job_config=bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE")).result()
print(df.groupby(["vantage", "outcome"]).size())
