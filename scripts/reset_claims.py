import sys

sys.path.insert(0, "src")
from skyops.config import T  # noqa: E402
from skyops.db import sql  # noqa: E402

sql(f"DELETE FROM {T('claims')}")
print("claims table cleared")
