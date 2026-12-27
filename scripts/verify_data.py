import sys

sys.path.insert(0, "src")
from skyops.config import T  # noqa: E402
from skyops.db import sql  # noqa: E402

for t in ["flights", "bookings", "claims", "policy_chunks"]:
    print(t, sql(f"SELECT count(*) AS n FROM {T(t)}")[0]["n"])

print("Landed flights with NULL delay:",
      sql(f"SELECT count(*) AS n FROM {T('flights')} WHERE status = 'Landed' AND arr_delay_min IS NULL")[0]["n"])
print("Status counts:", sql(f"SELECT status, count(*) AS n FROM {T('flights')} GROUP BY status"))
print("Sample:", sql(f"SELECT flight_id, status, arr_delay_min FROM {T('flights')} LIMIT 3"))
