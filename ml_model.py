"""
Synthetic-data demonstration model.
Replace this training pipeline with quality-controlled historical observations
before making any operational or safety claims.
"""
import numpy as np
from sklearn.ensemble import RandomForestClassifier

FEATURES = [
    "rainfall_mm_3h", "temperature_c", "wind_kmh", "snowfall_cm_6h",
    "river_level_change_cm", "slope_deg", "altitude_m"
]

class RiskModel:
    def __init__(self):
        rng = np.random.default_rng(42)
        n = 6000
        X = np.column_stack([
            rng.gamma(1.5, 8, n),              # rainfall
            rng.normal(4, 12, n),              # temperature
            rng.gamma(2, 12, n),               # wind
            rng.gamma(1.2, 3, n),               # snowfall
            rng.normal(0, 18, n),               # river change
            rng.uniform(5, 65, n),              # slope
            rng.uniform(500, 6000, n),          # altitude
        ])
        # Artificial labels from a transparent demo rule, not real incident data.
        rain, temp, wind, snow, river, slope, altitude = X.T
        hazard_signal = (
            (rain > 35) * 1.2 +
            (river > 35) * 1.0 +
            (snow > 18) * 0.9 +
            (wind > 65) * 0.6 +
            ((slope > 35) & (rain > 20)) * 0.8 +
            ((temp > 8) & (altitude > 3500) & (snow > 8)) * 0.5
        )
        y = (hazard_signal + rng.normal(0, 0.35, n) > 1.25).astype(int)
        self.model = RandomForestClassifier(
            n_estimators=160, max_depth=9, min_samples_leaf=4,
            class_weight="balanced", random_state=42
        )
        self.model.fit(X, y)
        self.training_note = "Synthetic demonstration dataset; not suitable for operational decisions."

    def predict_probability(self, values):
        row = np.array([[float(values[k]) for k in FEATURES]])
        return float(self.model.predict_proba(row)[0][1])

    def info(self):
        return {
            "algorithm": "RandomForestClassifier",
            "features": FEATURES,
            "training_samples": 6000,
            "training_data": "synthetic demonstration data",
            "validated_for Nepal": False,
            "operational_use_allowed": False,
            "note": self.training_note,
        }
