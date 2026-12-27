def band_amount(distance_km: float) -> int:
    if distance_km <= 1500:
        return 250
    if distance_km <= 3500:
        return 400
    return 600


def assess(distance_km, arr_delay_min, cancelled, weather_severity) -> dict:
    """Simplified EU261-style rules for the fictional airline SkyJet. Not legal advice."""
    if weather_severity >= 0.8:
        return {"eligible": False, "amount_eur": 0,
                "reason": "Severe weather is an extraordinary circumstance, so no compensation applies."}
    if cancelled or (arr_delay_min or 0) >= 180:
        return {"eligible": True, "amount_eur": band_amount(distance_km),
                "reason": "Cancellation or arrival delay of 3+ hours within the airline's control."}
    return {"eligible": False, "amount_eur": 0, "reason": "Arrival delay was under 3 hours."}
