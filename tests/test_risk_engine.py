from risk_engine import risk_level, build_assessment

def test_risk_level_bands():
    assert risk_level(0.1) == "LOW"
    assert risk_level(0.3) == "MODERATE"
    assert risk_level(0.5) == "HIGH"
    assert risk_level(0.8) == "VERY HIGH"

def test_assessment_has_action():
    data = {
        "rainfall_mm_3h": 10, "temperature_c": 3, "wind_kmh": 10,
        "snowfall_cm_6h": 0, "river_level_change_cm": 0,
        "slope_deg": 20, "altitude_m": 3000
    }
    result = build_assessment(data, 0.1)
    assert result["risk_level"] == "LOW"
    assert result["recommended_action"]
