import sys
import time

sys.path.insert(0, "src")
from skyops.config import T, cfg  # noqa: E402
from skyops.db import vs_client  # noqa: E402

vsc = vs_client()

try:
    vsc.get_endpoint(cfg.vs_endpoint)
    print("Endpoint exists:", cfg.vs_endpoint)
except Exception:
    print("Creating endpoint (takes several minutes)...")
    vsc.create_endpoint_and_wait(name=cfg.vs_endpoint, endpoint_type="STANDARD")

try:
    idx = vsc.get_index(cfg.vs_endpoint, cfg.vs_index)
    idx.describe()
    print("Index exists:", cfg.vs_index)
except Exception:
    print("Creating index...")
    vsc.create_delta_sync_index(
        endpoint_name=cfg.vs_endpoint, index_name=cfg.vs_index,
        source_table_name=T("policy_chunks"), pipeline_type="TRIGGERED",
        primary_key="chunk_id", embedding_source_column="content",
        embedding_model_endpoint_name=cfg.embedding_model)
    idx = vsc.get_index(cfg.vs_endpoint, cfg.vs_index)

for i in range(60):                                   # wait up to ~30 minutes
    status = idx.describe().get("status", {})
    print(f"[{i}] ready={status.get('ready')} | {status.get('message', '')[:90]}")
    if status.get("ready"):
        break
    time.sleep(30)
else:
    sys.exit("Index is still not ready. Run this script again in a few minutes.")

res = idx.similarity_search(query_text="checked bag weight limit",
                            columns=["doc", "section", "content"], num_results=2)
for row in res["result"]["data_array"]:
    print("\n", row[0], "|", row[1], "\n", row[2][:200])
