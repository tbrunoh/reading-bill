"""Run a SQL file on BigQuery: dry run first, then execute, printing bytes and seconds."""
import sys, time, os
os.environ.pop("CLOUDSDK_AUTH_ACCESS_TOKEN", None)
from google.cloud import bigquery
client = bigquery.Client(project=os.environ["GCP_PROJECT"])
sql = open(sys.argv[1]).read() if sys.argv[1].endswith(".sql") else sys.argv[1]
dry = client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
print(f"dry run: {dry.total_bytes_processed/1e9:.2f} GB")
if "--dry" in sys.argv: sys.exit()
t = time.time(); job = client.query(sql); rows = job.result()
print(f"done in {time.time()-t:.1f}s, billed {(job.total_bytes_billed or 0)/1e9:.2f} GB")
if rows.total_rows and rows.schema:
    df = rows.to_dataframe()
    print(df.head(60).to_string(index=False))
