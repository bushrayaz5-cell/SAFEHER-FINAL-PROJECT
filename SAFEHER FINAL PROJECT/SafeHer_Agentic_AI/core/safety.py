"""Deterministic calculations for illustrative SafeHer demo data."""


def calculate_risk_score(incident_risk, lighting, public_activity, emergency_access):
    values = [incident_risk, lighting, public_activity, emergency_access]
    if any(value < 0 or value > 100 for value in values):
        raise ValueError("All safety indicators must be between 0 and 100.")

    score = round(
        incident_risk * 0.35
        + (100 - lighting) * 0.25
        + (100 - public_activity) * 0.20
        + (100 - emergency_access) * 0.20,
        2,
    )
    if score < 35:
        level = "Lower estimated risk"
    elif score < 65:
        level = "Moderate estimated risk"
    else:
        level = "Higher estimated risk"
    return {"risk_score": score, "risk_level": level}
