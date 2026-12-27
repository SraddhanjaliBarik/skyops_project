import sys

sys.path.insert(0, "src")
from skyops.config import cfg  # noqa: E402
from skyops.db import vs_client  # noqa: E402

ep = vs_client().get_endpoint(cfg.vs_endpoint)
print("Name:", ep.get("name"))
print("Type:", ep.get("endpoint_type"))
print("State:", ep.get("endpoint_status", {}).get("state"))
print("Message:", ep.get("endpoint_status", {}).get("message"))
