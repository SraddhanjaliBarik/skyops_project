import datetime as dt
import json
import math
import pathlib
import random
import string
import sys

import pandas as pd
from faker import Faker

sys.path.insert(0, "src")
from skyops.rules import assess  # noqa: E402

random.seed(42)
Faker.seed(42)
fake = Faker()
OUT = pathlib.Path("data/generated")
(OUT / "policies").mkdir(parents=True, exist_ok=True)

AIRPORTS = {"ARN": (59.65, 17.92), "CPH": (55.62, 12.65), "OSL": (60.20, 11.10),
            "HEL": (60.32, 24.96), "LHR": (51.47, -0.45), "CDG": (49.01, 2.55),
            "FRA": (50.04, 8.56), "AMS": (52.31, 4.77), "MAD": (40.50, -3.57),
            "FCO": (41.80, 12.24), "IST": (41.28, 28.75), "DXB": (25.25, 55.37),
            "JFK": (40.64, -73.78)}


def km(a, b):
    la1, lo1 = AIRPORTS[a]
    la2, lo2 = AIRPORTS[b]
    p1, p2 = math.radians(la1), math.radians(la2)
    dphi, dl = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def build_flights():
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    start = (now - dt.timedelta(days=20)).replace(hour=0, minute=0, second=0, microsecond=0)
    codes = list(AIRPORTS)
    pairs = [(a, b) for i, a in enumerate(codes) for b in codes[i + 1:] if km(a, b) >= 300]
    pairs = random.sample(pairs, 20)
    routes = pairs + [(b, a) for a, b in pairs]
    rows = []
    for i, (origin, dest) in enumerate(routes):
        dist = int(km(origin, dest))
        flight_no = f"SJ{100 + i}"
        hour = random.randint(6, 21)
        for day in range(34):                       # 20 days past, 14 days future
            dep = start + dt.timedelta(days=day, hours=hour)
            arr = dep + dt.timedelta(minutes=int(dist / 800 * 60 + 30))
            weather = random.betavariate(1.2, 6)
            if random.random() < 0.04:
                weather = random.uniform(0.85, 1.0)
            delay = None
            if dep > now:
                status = "Scheduled"
            elif random.random() < 0.02 + 0.15 * weather ** 2:
                status = "Cancelled"
            else:
                status = "Landed"
                minutes = random.expovariate(1 / 15) + 60 * weather
                if random.random() < 0.06:
                    minutes += random.expovariate(1 / 180)
                delay = int(round(minutes + random.gauss(-5, 10)))
            rows.append({"flight_id": f"{flight_no}-{dep:%Y%m%d}", "flight_no": flight_no,
                         "origin": origin, "dest": dest, "sched_dep": f"{dep:%Y-%m-%d %H:%M:%S}",
                         "sched_arr": f"{arr:%Y-%m-%d %H:%M:%S}", "distance_km": dist,
                         "status": status, "arr_delay_min": delay,
                         "weather_severity": round(weather, 3)})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "flights.csv", index=False)
    return df


def build_bookings(flights):
    past = flights[flights.status != "Scheduled"].sample(300, random_state=42)
    future = flights[flights.status == "Scheduled"].sample(100, random_state=42)
    used, rows = set(), []
    for f in pd.concat([past, future]).itertuples():
        while True:
            pnr = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
            if pnr not in used:
                used.add(pnr)
                break
        rows.append({"pnr": pnr, "first_name": fake.first_name(), "last_name": fake.last_name(),
                     "email": fake.email(), "phone": fake.phone_number(), "flight_id": f.flight_id,
                     "seat": f"{random.randint(1, 40)}{random.choice('ABCDEF')}",
                     "fare_class": random.choice(["Light", "Standard", "Flex"])})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "bookings.csv", index=False)
    return df


def build_golden(bookings, flights):
    merged = bookings.merge(flights, on="flight_id")
    merged = merged[merged.status != "Scheduled"]
    caps = {"eligible": 4, "weather": 2, "no_delay": 3}
    buckets = {k: [] for k in caps}
    for r in merged.itertuples():
        arr = 0 if pd.isna(r.arr_delay_min) else r.arr_delay_min
        res = assess(r.distance_km, arr, r.status == "Cancelled", r.weather_severity)
        if res["eligible"]:
            key = "eligible"
        elif r.weather_severity >= 0.8:
            key = "weather"
        else:
            key = "no_delay"
        if len(buckets[key]) < caps[key]:
            q = (f"My booking reference is {r.pnr} and my last name is {r.last_name}. "
                 f"Am I entitled to compensation for flight {r.flight_no}?")
            buckets[key].append({"inputs": {"q": q},
                                 "expectations": {"eligible": res["eligible"],
                                                  "amount_eur": res["amount_eur"]}})
    cases = [c for b in buckets.values() for c in b]
    (OUT / "eval_cases.json").write_text(json.dumps(cases, indent=2))
    print("golden cases:", {k: len(v) for k, v in buckets.items()})


POLICIES = {
"baggage_policy.md": """# SkyJet Baggage Policy
## Cabin baggage
Each passenger may bring one cabin bag up to 8 kg plus one personal item.
## Checked baggage
Light fare: no checked bag. Standard fare: 1 bag up to 23 kg. Flex fare: 2 bags up to 23 kg each.
Overweight bags (23-32 kg) cost EUR 40 per bag. Bags above 32 kg are not accepted.
## Delayed, damaged or lost baggage
Report damaged baggage within 7 days of arrival and delayed baggage within 21 days.
Contact baggage@skyjet.example or +46 8 555 0100.
""",
"delay_compensation.md": """# SkyJet Delay and Cancellation Compensation
## When compensation applies
Compensation applies if your flight is cancelled at short notice, or you arrive 3 hours or more late,
and the cause is within the airline's control.
## Amounts
Flights up to 1500 km: EUR 250. Flights between 1500 km and 3500 km: EUR 400. Flights over 3500 km: EUR 600.
## How to claim
Provide your booking reference (PNR) and last name. Claims are reviewed within 14 days.
""",
"extraordinary_circumstances.md": """# SkyJet Extraordinary Circumstances
## Definition
Extraordinary circumstances are outside the airline's control: severe weather, air traffic control
strikes, airport closures and security risks. No compensation is due in these cases.
## Not extraordinary
Technical faults found during routine maintenance and crew shortages are NOT extraordinary.
## Passenger rights still apply
Even then, SkyJet provides care (meals, hotel) and rebooking or a refund.
""",
"care_and_rebooking.md": """# SkyJet Care and Rebooking
## Care while you wait
Meal vouchers are provided after a 2 hour delay on flights up to 1500 km, 3 hours on flights between
1500 km and 3500 km, and 4 hours on longer flights. A hotel is provided for overnight delays.
## Rebooking or refund
If your flight is cancelled you can choose a free rebooking on the next SkyJet flight or a full refund.
""",
"refunds_and_changes.md": """# SkyJet Refunds and Changes
## Voluntary changes
Light fare: no changes. Standard fare: EUR 60 change fee plus fare difference. Flex fare: free changes.
## Cancelling a booking
Free cancellation within 24 hours of booking if departure is at least 7 days away.
## Refund timing
Approved refunds are paid to the original payment method within 7 business days.
""",
}

if __name__ == "__main__":
    flights = build_flights()
    bookings = build_bookings(flights)
    build_golden(bookings, flights)
    for name, text in POLICIES.items():
        (OUT / "policies" / name).write_text(text, encoding="utf-8")
    print("flights:", len(flights), "bookings:", len(bookings))