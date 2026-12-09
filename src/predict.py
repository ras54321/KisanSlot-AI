from pathlib import Path
import joblib
import pandas as pd

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "crop_model.pkl"
FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]

_model = joblib.load(MODEL_PATH)


def recommend_crop(N, P, K, temperature, humidity, ph, rainfall, top_n=3):
    """Return the top_n recommended crops with confidence percentages."""
    sample = pd.DataFrame(
        [[N, P, K, temperature, humidity, ph, rainfall]],
        columns=FEATURES
    )
    probs = _model.predict_proba(sample)[0]
    ranked = sorted(zip(_model.classes_, probs), key=lambda x: x[1], reverse=True)[:top_n]
    return [{"crop": crop, "confidence": round(float(p) * 100, 1)} for crop, p in ranked]
