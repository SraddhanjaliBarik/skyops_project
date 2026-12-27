import os

from dotenv import load_dotenv

load_dotenv()
from databricks.sdk import WorkspaceClient  # noqa: E402

print("Host:", os.getenv("DATABRICKS_HOST"))
w = WorkspaceClient()
print("User:", w.current_user.me().user_name)
print("Catalogs:", [c.name for c in w.catalogs.list()])
for wh in w.warehouses.list():
    print("Warehouse:", wh.name, wh.id, wh.state)
print("Endpoints:", [e.name for e in w.serving_endpoints.list()])
print("LLM endpoint in .env:", os.getenv("SKYOPS_LLM_ENDPOINT"))
