from core.safety import calculate_risk_score


def test_route_a_demo_score():
    result = calculate_risk_score(20, 75, 70, 60)
    assert result["risk_score"] == 27.25
    assert result["risk_level"] == "Lower estimated risk"


def test_invalid_indicator_is_rejected():
    try:
        calculate_risk_score(120, 75, 70, 60)
    except ValueError:
        return
    assert False, "Expected ValueError for a value outside 0-100"
