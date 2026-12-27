import sys

sys.path.insert(0, "src")
from skyops.config import T  # noqa: E402
from skyops.db import sql  # noqa: E402

print(sql(f"SELECT claim_id, pnr, amount_eur, status FROM {T('claims')}"))
