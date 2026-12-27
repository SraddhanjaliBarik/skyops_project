import sys

sys.path.insert(0, "src")
from skyops.config import T, cfg  # noqa: E402
from skyops.db import vs_client  # noqa: E402

vsc = vs_client()
try:
    vsc.get_endpoint(cfg.vs_endpoint)
except Exception:
    vsc.create_endpoint_and_wait(name=cfg.vs_endpoint, endpoint_type="STANDARD")

try:
    vsc.create_delta_sync_index_and_wait(
        endpoint_name=cfg.vs_endpoint, index_name=cfg.vs_index,
        source_table_name=T("policy_chunks"), pipeline_type="TRIGGERED",
        primary_key="chunk_id", embedding_source_column="content",
        embedding_model_endpoint_name=cfg.embedding_model)
except Exception as e:
    print("Index exists or failed:", e)
    vsc.get_index(cfg.vs_endpoint, cfg.vs_index).sync()

res = vsc.get_index(cfg.vs_endpoint, cfg.vs_index).similarity_search(
    query_text="checked bag weight limit", columns=["doc", "section", "content"], num_results=2)
print(res["result"]["data_array"])