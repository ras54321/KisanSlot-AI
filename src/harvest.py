import json
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
_model = joblib.load(ROOT / "models" / "yield_model.pkl")
with open(ROOT / "models" / "yield_meta.json", encoding="utf-8") as f:
    META = json.load(f)

FEATURES = ["area", "year_num", "crop_name", "crop_type", "season", "state_name"]


def available_crops():
    return sorted(META["crops"])


def available_states(crop):
    return sorted(META["crops"][crop]["state_seasons"])


def available_seasons(crop, state):
    return META["crops"][crop]["state_seasons"][state]


def estimate_harvest(crop, state, season, area_ha):
    """Rough harvest estimate. Returns yield (t/ha), production (t) and a typical-error range."""
    if area_ha <= 0:
        raise ValueError("area_ha must be positive")

    info = META["crops"][crop]
    row = pd.DataFrame([{
        "area": float(area_ha),
        "year_num": float(META["latest_year"]),
        "crop_name": crop,
        "crop_type": info["crop_type"],
        "season": season,
        "state_name": state,
    }])[FEATURES]

    y = max(float(_model.predict(row)[0]), 0.0)
    err = info["typical_error_pct"] / 100
    production = y * area_ha
    return {
        "yield_t_per_ha": round(y, 2),
        "production_t": round(production, 1),
        "low_t": round(production * (1 - err), 1),
        "high_t": round(production * (1 + err), 1),
        "typical_error_pct": info["typical_error_pct"],
    }
