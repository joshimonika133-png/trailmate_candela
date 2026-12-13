def risk_level(score):
    if score < 0.20:
        return "LOW"
    if score < 0.40:
        return "MODERATE"
    if score < 0.65:
        return "HIGH"
    return "VERY HIGH"

def build_assessment(data, ml_probability):
    # This is a demonstration index combining the synthetic ML output with
    # transparent threshold signals. It is not a calibrated disaster probability.
    direct_signals = [
        min(data["rainfall_mm_3h"] / 80, 1.0),
        min(max(data["river_level_change_cm"], 0) / 100, 1.0),
        min(data["snowfall_cm_6h"] / 50, 1.0),
        min(data["wind_kmh"] / 120, 1.0),
    ]
    rule_signal = max(direct_signals)
    combined = min(1.0, 0.55 * ml_probability + 0.45 * rule_signal)
    level = risk_level(combined)

    actions = {
        "LOW": "Continue to monitor official forecasts and local trail conditions.",
        "MODERATE": "Check with local guides and authorities before proceeding; monitor conditions frequently.",
        "HIGH": "Pause travel toward the affected segment and seek advice from local authorities and experienced guides.",
        "VERY HIGH": "Do not proceed into the affected segment. Follow official emergency instructions and move to a locally designated safe area if advised."
    }
    return {
        "risk_score": round(combined, 3),
        "risk_percent_demo_index": round(combined * 100, 1),
        "risk_level": level,
        "ml_signal": round(ml_probability, 3),
        "rule_signal": round(rule_signal, 3),
        "recommended_action": actions[level],
        "hazard_indicators": {
            "heavy_rain_signal": data["rainfall_mm_3h"] >= 35,
            "rapid_river_rise_signal": data["river_level_change_cm"] >= 35,
            "heavy_snowfall_signal": data["snowfall_cm_6h"] >= 18,
            "strong_wind_signal": data["wind_kmh"] >= 65,
            "steep_slope": data["slope_deg"] >= 35
        }
    }
