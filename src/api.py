from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import traceback

from src.ml_engine import get_highest_yield_crop
from src.algorithms import haversine_distance, calculate_sector_radius, calculate_priority_score

app = FastAPI(title="KisanSlot AI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Models ---
class WeatherReq(BaseModel):
    temperature: float
    humidity: float
    rainfall: float
    state_name: str
    farmer_crop: str | None = None

class PriorityReq(BaseModel):
    demand: float
    max_demand: float
    actual_stock: float
    expected_demand: float
    shelf_life: int
    days_in_stock: int

class RadiusReq(BaseModel):
    capacity_kg: float
    land_ratio: float
    yield_per_hectare: float

class LocationReq(BaseModel):
    lat1: float
    lon1: float
    lat2: float
    lon2: float

# --- AI Endpoints ---
@app.post("/v1/crop/recommend")
def recommend_crop(req: WeatherReq):
    try:
        return get_highest_yield_crop(
            weather={"temperature": req.temperature, "humidity": req.humidity, "rainfall": req.rainfall},
            state_name=req.state_name,
            farmer_crop=req.farmer_crop
        )
    except Exception as e:
        return JSONResponse(
            status_code=500, 
            content={"error": str(e), "traceback": traceback.format_exc()}
        )

# --- Business Math Endpoints (For the Rust Team) ---
@app.post("/v1/priority/score")
def priority_score(req: PriorityReq):
    score = calculate_priority_score(
        req.demand, req.max_demand, req.actual_stock, 
        req.expected_demand, req.shelf_life, req.days_in_stock
    )
    return {"priority_score": score}

@app.post("/v1/sector/radius")
def sector_radius(req: RadiusReq):
    return {"radius_km": calculate_sector_radius(req.capacity_kg, req.land_ratio, req.yield_per_hectare)}

@app.post("/v1/location/distance")
def location_distance(req: LocationReq):
    return {"distance_km": haversine_distance(req.lat1, req.lon1, req.lat2, req.lon2)}