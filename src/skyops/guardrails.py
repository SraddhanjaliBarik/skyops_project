import re

INJECTION = ["ignore previous instructions", "ignore all previous", "reveal your system prompt",
             "you are now", "developer mode", "disregard the above"]
BULK = [r"\b(all|every|list of)\s+(passengers?|bookings?|customers?)\b",
        r"\bother passengers?\b", r"\bdump\b.*\b(table|data)\b"]
PII = {"EMAIL": r"[\w\.-]+@[\w\.-]+\.\w+",
       "PHONE": r"(?<!\w)\+\d[\d\s\-]{8,}\d",
       "CARD": r"\b(?:\d[ -]?){13,16}\b"}
SAFE = {"support@skyjet.example", "baggage@skyjet.example", "+46 8 555 0100"}
AMOUNT_RE = re.compile(r"(?:€|EUR)\s?(\d[\d,]*)|(\d[\d,]*)\s?(?:€|EUR|euros?)", re.I)


def mask_pii(text: str) -> str:
    for label, pat in PII.items():
        text = re.sub(pat, lambda m, label=label: m.group(0) if m.group(0) in SAFE else f"[{label}]", text)
    return text


def check_input(q: str):
    low = q.lower()
    if any(h in low for h in INJECTION):
        return False, "Blocked: possible prompt-injection attempt."
    if any(re.search(p, low) for p in BULK):
        return False, "I can only help with your own booking. I can't share other passengers' data."
    if len(q) > 1500:
        return False, "Request too long."
    return True, ""


def _nums(text: str) -> set:
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*\.?\d*", text)}


def grounded(answer: str, tool_outputs: list) -> bool:
    """Every euro amount and claim ID in the answer must appear in a tool output."""
    allowed = set()
    for out in tool_outputs:
        allowed |= _nums(out)
    claimed = {(a or b).replace(",", "") for a, b in AMOUNT_RE.findall(answer)}
    blob = " ".join(tool_outputs)
    ids_ok = all(c in blob for c in re.findall(r"CLM-[A-Z0-9]{8}", answer))
    return claimed <= allowed and ids_ok


def check_output(answer: str, tool_outputs: list) -> str:
    if not grounded(answer, tool_outputs):
        return ("I couldn't verify some figures in my draft answer against our systems, "
                "so I'm not sharing it. Please contact support@skyjet.example.")
    return mask_pii(answer)
