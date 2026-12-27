import re
import uuid

from skyops.config import T, cfg
from skyops.db import sql, vs_client
from skyops.rules import assess

NOT_FOUND = {"error": "No booking found for these details."}   # generic message prevents enumeration


def search_policies(query: str, k: int = 3) -> list:
    idx = vs_client().get_index(endpoint_name=cfg.vs_endpoint, index_name=cfg.vs_index)
    res = idx.similarity_search(query_text=query, columns=["doc", "section", "content"], num_results=k)
    cols = [c["name"] for c in res["manifest"]["columns"]]
    return [dict(zip(cols, row)) for row in res["result"]["data_array"]]


def _booking(pnr: str, last_name: str):
    rows = sql(
        f"""SELECT b.pnr, b.first_name, b.fare_class, b.seat, f.flight_id, f.flight_no, f.origin,
            f.dest, CAST(f.sched_dep AS STRING) AS sched_dep, f.status, f.arr_delay_min,
            f.distance_km, f.weather_severity
            FROM {T('bookings')} b JOIN {T('flights')} f ON b.flight_id = f.flight_id
            WHERE b.pnr = :pnr AND lower(b.last_name) = lower(:ln)""",
        pnr=pnr.upper().strip(), ln=last_name.strip())
    return rows[0] if rows else None


def get_booking(pnr: str, last_name: str) -> dict:
    b = _booking(pnr, last_name)
    if not b:
        return NOT_FOUND
    keep = ["pnr", "first_name", "fare_class", "seat", "flight_id", "flight_no", "origin", "dest",
            "sched_dep", "status", "arr_delay_min", "distance_km"]      # never return email or phone
    return {k: b[k] for k in keep}


def check_compensation(pnr: str, last_name: str) -> dict:
    b = _booking(pnr, last_name)
    if not b:
        return NOT_FOUND
    if b["status"] == "Scheduled":
        return {"flight_no": b["flight_no"], "eligible": False, "amount_eur": 0,
                "reason": "This flight has not operated yet, so compensation cannot be assessed."}
    arr = float(b["arr_delay_min"]) if b["arr_delay_min"] is not None else 0.0
    res = assess(float(b["distance_km"]), arr, b["status"] == "Cancelled", float(b["weather_severity"]))
    return {"flight_no": b["flight_no"], "status": b["status"], "arrival_delay_min": int(arr),
            "distance_km": int(float(b["distance_km"])), **res}


def find_alternatives(origin: str, dest: str) -> list:
    if not (re.fullmatch(r"[A-Za-z]{3}", origin) and re.fullmatch(r"[A-Za-z]{3}", dest)):
        return [{"error": "Use 3-letter IATA codes."}]
    return sql(
        f"""SELECT flight_id, flight_no, CAST(sched_dep AS STRING) AS sched_dep,
            CAST(sched_arr AS STRING) AS sched_arr FROM {T('flights')}
            WHERE origin = :o AND dest = :d AND status = 'Scheduled' AND sched_dep > current_timestamp()
            ORDER BY sched_dep LIMIT 3""", o=origin.upper(), d=dest.upper())


def draft_claim(pnr: str, last_name: str) -> dict:
    c = check_compensation(pnr, last_name)
    if "error" in c:
        return c
    if not c["eligible"]:
        return {"error": "Not eligible, so no claim can be drafted.", "reason": c["reason"]}
    b = _booking(pnr, last_name)
    existing = sql(f"SELECT claim_id, status FROM {T('claims')} WHERE pnr = :p AND flight_id = :f",
                   p=b["pnr"], f=b["flight_id"])
    if existing:
        return {"claim_id": existing[0]["claim_id"], "status": existing[0]["status"],
                "note": "A claim already exists for this booking."}
    cid = "CLM-" + uuid.uuid4().hex[:8].upper()
    sql(f"INSERT INTO {T('claims')} VALUES (:c, :p, :f, CAST(:a AS INT), 'DRAFT', current_timestamp())",
        c=cid, p=b["pnr"], f=b["flight_id"], a=c["amount_eur"])
    return {"claim_id": cid, "amount_eur": c["amount_eur"], "status": "DRAFT",
            "next_step": "Tell the user to press the Confirm button in the app to submit the claim."}


def confirm_claim(claim_id: str) -> dict:
    """Called by the UI button only. It is NOT exposed to the LLM."""
    if not re.fullmatch(r"CLM-[A-Z0-9]{8}", claim_id):
        return {"message": "Invalid claim ID."}
    sql(f"UPDATE {T('claims')} SET status = 'SUBMITTED' WHERE claim_id = :c AND status = 'DRAFT'", c=claim_id)
    row = sql(f"SELECT status FROM {T('claims')} WHERE claim_id = :c", c=claim_id)
    if row and row[0]["status"] == "SUBMITTED":
        return {"message": f"Your claim {claim_id} has been submitted. SkyJet reviews claims within 14 days."}
    return {"message": "I couldn't find a pending claim with that ID."}