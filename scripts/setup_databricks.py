import pathlib
import re
import sys

sys.path.insert(0, "src")
from skyops.config import T, cfg  # noqa: E402
from skyops.db import sql, ws  # noqa: E402

BASE = f"/Volumes/{cfg.catalog}/{cfg.schema}/raw"
SCHEMAS = {
    "flights": ("flight_id STRING, flight_no STRING, origin STRING, dest STRING, sched_dep TIMESTAMP, "
                "sched_arr TIMESTAMP, distance_km INT, status STRING, arr_delay_min DOUBLE, "
                "weather_severity DOUBLE"),
    "bookings": ("pnr STRING, first_name STRING, last_name STRING, email STRING, phone STRING, "
                 "flight_id STRING, seat STRING, fare_class STRING"),
}


def chunk_markdown(path: pathlib.Path):
    text = path.read_text(encoding="utf-8")
    title = text.splitlines()[0].lstrip("# ").strip()
    out = []
    for i, sec in enumerate(re.split(r"\n(?=## )", text)):
        sec = sec.strip()
        if len(sec) > 50:
            out.append((f"{path.stem}-{i}", title, sec.splitlines()[0].lstrip("# ").strip(), sec))
    return out


def main():
    sql(f"CREATE SCHEMA IF NOT EXISTS {cfg.catalog}.{cfg.schema}")
    sql(f"CREATE VOLUME IF NOT EXISTS {cfg.catalog}.{cfg.schema}.raw")
    for name, schema in SCHEMAS.items():
        with open(f"data/generated/{name}.csv", "rb") as fh:
            ws().files.upload(f"{BASE}/{name}.csv", fh, overwrite=True)
        sql(f"CREATE OR REPLACE TABLE {T(name)} AS SELECT * FROM read_files("
            f"'{BASE}/{name}.csv', format => 'csv', header => true, schema => '{schema}')")
        print("created", T(name))

    sql(f"CREATE TABLE IF NOT EXISTS {T('claims')} (claim_id STRING, pnr STRING, flight_id STRING, "
        "amount_eur INT, status STRING, created_at TIMESTAMP)")

    sql(f"CREATE OR REPLACE TABLE {T('policy_chunks')} (chunk_id STRING, doc STRING, section STRING, "
        "content STRING) TBLPROPERTIES (delta.enableChangeDataFeed = true)")
    chunks = [c for f in pathlib.Path("data/generated/policies").glob("*.md") for c in chunk_markdown(f)]
    for cid, doc, sec, content in chunks:
        sql(f"INSERT INTO {T('policy_chunks')} VALUES (:i, :d, :s, :c)", i=cid, d=doc, s=sec, c=content)
    print("policy chunks:", len(chunks))


if __name__ == "__main__":
    main()