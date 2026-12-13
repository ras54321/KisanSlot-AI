import math

def haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371.0 
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 2)

def calculate_sector_radius(capacity_kg, land_ratio, yield_per_hectare):
    area_hectares = capacity_kg / (land_ratio * yield_per_hectare)
    area_km2 = area_hectares / 100.0 
    radius_km = math.sqrt(area_km2 / math.pi)
    return round(radius_km, 2)

def calculate_priority_score(demand, max_demand, actual_stock, expected_demand, shelf_life, days_in_stock):
    demand_score = (demand / max_demand * 100) if max_demand > 0 else 0
    total_expected_demand = demand + expected_demand
    stock_pressure = (actual_stock / total_expected_demand * 100) if total_expected_demand > 0 else 100
    stock_pressure = min(stock_pressure, 100) 
    remaining_life = max(shelf_life - days_in_stock, 0)
    shelf_urgency = ((shelf_life - remaining_life) / shelf_life * 100) if shelf_life > 0 else 100
    final_score = (0.4 * demand_score) + (0.3 * stock_pressure) + (0.3 * shelf_urgency)
    return round(final_score, 2)