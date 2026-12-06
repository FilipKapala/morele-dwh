import os
import json
from datetime import datetime, timezone
from decimal import Decimal

import pandas as pd
import psycopg2
from google.api_core.exceptions import NotFound
from google.cloud import bigquery
from google.oauth2 import service_account

PROJECT = "ida2projekt"
DATASET = "morele_dw"
LOCATION = "europe-central2"
TABLES = ["categories", "customers", "products", "orders", "order_items", "payments"]
MODE = os.environ.get("MODE", "incremental")  # incremental albo full

creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["GOOGLE_CREDENTIALS"]),
    scopes=["https://www.googleapis.com/auth/cloud-platform"],
)
bq = bigquery.Client(project=PROJECT, credentials=creds, location=LOCATION)

pg = psycopg2.connect(
    host=os.environ["PG_HOST"],
    dbname=os.environ["PG_DATABASE"],
    user=os.environ["PG_USER"],
    password=os.environ["PG_PASSWORD"],
    sslmode="require",
)


def last_loaded(table_id):
    """Najnowsze updated_at w BigQuery albo None, jesli tabeli jeszcze nie ma."""
    try:
        bq.get_table(table_id)
    except NotFound:
        return None
    row = list(bq.query(f"SELECT MAX(updated_at) AS m FROM `{table_id}`").result())[0]
    return row.m.replace(tzinfo=None) if row.m else None


def extract(table, since):
    cur = pg.cursor()
    if since is None:
        cur.execute(f"SELECT * FROM {table}")
    else:
        cur.execute(f"SELECT * FROM {table} WHERE updated_at > %s", (since,))
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    cur.close()
    df = pd.DataFrame(rows, columns=cols)
    for c in df.columns:
        if df[c].map(lambda v: isinstance(v, Decimal)).any():
            df[c] = df[c].astype(float)
    return df


print(f"Tryb: {MODE}")
for t in TABLES:
    table_id = f"{PROJECT}.{DATASET}.landing_{t}"
    since = None if MODE == "full" else last_loaded(table_id)
    df = extract(t, since)
    if df.empty:
        print(f"{t}: brak nowych rekordow")
        continue
    df["_loaded_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    disposition = "WRITE_TRUNCATE" if MODE == "full" else "WRITE_APPEND"
    job = bq.load_table_from_dataframe(
        df, table_id, job_config=bigquery.LoadJobConfig(write_disposition=disposition)
    )
    job.result()
    print(f"{t}: zaladowano {len(df)} rekordow ({disposition})")

pg.close()
