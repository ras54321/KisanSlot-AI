import pandas as pd
import joblib
import os
from src.crop_mapping import CROP_MAPPING

# 1. Load models using absolute paths for Render
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
crop_model = joblib.load(os.path.join(BASE_DIR, "models", "crop_model.pkl"))
yield_model = joblib.load(os.path.join(BASE_DIR, "models", "yield_model.pkl"))

# 2. Define the Default Soil (THIS WAS MISSING)
DEFAULT_SOIL = {"N": 50, "P": 53, "K": 48, "ph": 6.5}

def get_highest_yield_crop(weather, state_name, farmer_crop=None):
    # Create DataFrame with explicit column order for the crop model
    X_input = pd.DataFrame([{
        "N": DEFAULT_SOIL["N"],
        "P": DEFAULT_SOIL["P"],
        "K": DEFAULT_SOIL["K"],
        "temperature": weather["temperature"],
        "humidity": weather["humidity"],
        "ph": DEFAULT_SOIL["ph"],
        "rainfall": weather["rainfall"]
    }], columns=["N", "P", "K", "temperature", "humidity", "ph", "rainfall"])
    
    probs = crop_model.predict_proba(X_input)[0]
    crops = crop_model.classes_
    suitable = [{"crop": c, "suitability": p} for c, p in zip(crops, probs) if p > 0.10]
            
    results = []
    for item in suitable:
        mapped_name = CROP_MAPPING.get(item["crop"], item["crop"])
        
        try:
            # Create DataFrame with explicit column order for the yield model
            y_input = pd.DataFrame([{
                "area": 10.0,
                "year_num": 2026,
                "crop_name": mapped_name,
                "crop_type": "Cereal", 
                "season": "Kharif",
                "state_name": state_name
            }], columns=["area", "year_num", "crop_name", "crop_type", "season", "state_name"])
            
            expected_yield = float(yield_model.predict(y_input)[0])
            
            if expected_yield < 0 or expected_yield > 100:
                expected_yield = item["suitability"] * 10 
        except Exception as e:
            print(f"Yield model failed for {mapped_name}: {e}")
            expected_yield = 0.0

        item["expected_yield"] = round(expected_yield, 2)
        item["mapped_name"] = mapped_name
        results.append(item)
        
    results = sorted(results, key=lambda x: (x["expected_yield"], x["suitability"]), reverse=True)
    best_crop = results[0]["mapped_name"]
    
    if farmer_crop:
        if farmer_crop.lower() == best_crop.lower():
            return {
                "status": "success",
                "message": f"{farmer_crop.upper()} IS THE BETTER CHOICE TO PLANT ACCORDING TO CURRENT WEATHER CONDITION.",
                "recommended": best_crop
            }
        else:
            return {
                "status": "warning",
                "message": f"Current season is not suitable for {farmer_crop.upper()} but for {best_crop.upper()}.",
                "recommended": best_crop,
                "farmer_choice": farmer_crop
            }
    return {"status": "success", "recommended": best_crop, "top_3": results[:3]}