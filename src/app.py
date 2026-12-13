import math

import folium
import pandas as pd
import requests
import streamlit as st
from streamlit_folium import st_folium
from streamlit_geolocation import streamlit_geolocation

from crop_info import CROP_INFO
from harvest import (
    META,
    available_crops,
    available_seasons,
    available_states,
    estimate_harvest,
)
from predict import recommend_crop

st.set_page_config(page_title="KisanSlot AI", page_icon="🌾")

# ------------------------------------------------------------------
# Ranges the crop model was trained on. Inputs outside these ranges
# are outside what the model has seen, so the sliders stay inside them.
# ------------------------------------------------------------------
TEMP_MIN, TEMP_MAX = 8.0, 44.0
HUM_MIN, HUM_MAX = 14.0, 100.0
RAIN_MIN, RAIN_MAX = 20.0, 300.0
LOOKBACK_DAYS = 30
LOW_CONFIDENCE = 60


def safe_float(value, default=None):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def clamp(value, low, high):
    return max(low, min(high, value))


def valid_coordinates(lat, lon):
    return (
        lat is not None
        and lon is not None
        and -90 <= lat <= 90
        and -180 <= lon <= 180
    )


# ------------------------------------------------------------------
# Session state (set BEFORE the sliders are created)
# ------------------------------------------------------------------
DEFAULTS = {
    "temperature": 25.0,
    "humidity": 70.0,
    "rainfall": 100.0,
    "selected_latitude": None,
    "selected_longitude": None,
    "location_name": "",
    "weather": None,
    "weather_notices": [],
    "pending_map_location": None,
}
for _key, _value in DEFAULTS.items():
    st.session_state.setdefault(_key, _value)


# ------------------------------------------------------------------
# Location search and weather (both cached)
# ------------------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner=False)
def get_coordinates(village, district, state):
    parts = [village, district, state, "India"]
    query = ", ".join(p.strip() for p in parts if p and p.strip())
    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": query, "format": "jsonv2", "limit": 1, "countrycodes": "in"},
        headers={"User-Agent": "KisanSlotAI/1.0 (student project)"},
        timeout=20,
    )
    response.raise_for_status()
    results = response.json()
    if not results:
        return None
    lat = safe_float(results[0].get("lat"))
    lon = safe_float(results[0].get("lon"))
    if not valid_coordinates(lat, lon):
        return None
    return {
        "latitude": lat,
        "longitude": lon,
        "address": results[0].get("display_name", query),
    }


@st.cache_data(ttl=900, show_spinner=False)
def get_weather(latitude, longitude):
    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
            "daily": (
                "temperature_2m_max,temperature_2m_min,temperature_2m_mean,"
                "relative_humidity_2m_mean,precipitation_sum,"
                "precipitation_probability_max"
            ),
            "past_days": LOOKBACK_DAYS,
            "forecast_days": 7,
            "timezone": "auto",
        },
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict) or "current" not in data or "daily" not in data:
        raise ValueError("The weather service returned an incomplete response.")
    return data


def split_daily(data):
    """Split Open-Meteo daily data into past days and forecast days."""
    daily = data["daily"]
    frame = pd.DataFrame(
        {
            "date": daily["time"],
            "t_mean": daily.get("temperature_2m_mean"),
            "t_max": daily.get("temperature_2m_max"),
            "t_min": daily.get("temperature_2m_min"),
            "humidity": daily.get("relative_humidity_2m_mean"),
            "rain": daily.get("precipitation_sum"),
            "rain_prob": daily.get("precipitation_probability_max"),
        }
    )
    today = str(data["current"].get("time", ""))[:10]
    past = frame[frame["date"] < today]
    forecast = frame[frame["date"] >= today]
    return past, forecast


def load_weather(latitude, longitude, name):
    """Fetch weather and fill the temperature, humidity and rainfall sliders
    with the average of the last 30 days (not the instantaneous reading)."""
    try:
        with st.spinner("Fetching local weather..."):
            data = get_weather(round(latitude, 4), round(longitude, 4))
            past, _ = split_daily(data)

        if past["t_mean"].notna().sum() < 15 or past["humidity"].notna().sum() < 15:
            raise ValueError("Not enough recent weather history for this location.")

        raw_temp = float(past["t_mean"].mean())
        raw_hum = float(past["humidity"].mean())
        raw_rain = float(past["rain"].sum())

        temp = clamp(raw_temp, TEMP_MIN, TEMP_MAX)
        hum = clamp(raw_hum, HUM_MIN, HUM_MAX)
        rain = clamp(raw_rain, RAIN_MIN, RAIN_MAX)

        notices = []
        if rain != raw_rain:
            notices.append(
                f"Rainfall over the last {LOOKBACK_DAYS} days was {raw_rain:.0f} mm, "
                f"outside the model's range ({RAIN_MIN:.0f}-{RAIN_MAX:.0f} mm), "
                f"so the slider was set to {rain:.0f} mm."
            )
        if temp != raw_temp:
            notices.append(
                f"Average temperature ({raw_temp:.1f} °C) was outside the model's range "
                f"and was set to {temp:.1f} °C."
            )
        if hum != raw_hum:
            notices.append(
                f"Average humidity ({raw_hum:.0f}%) was outside the model's range "
                f"and was set to {hum:.0f}%."
            )

        st.session_state["selected_latitude"] = latitude
        st.session_state["selected_longitude"] = longitude
        st.session_state["location_name"] = name
        st.session_state["weather"] = data
        st.session_state["weather_notices"] = notices
        st.session_state["temperature"] = temp
        st.session_state["humidity"] = hum
        st.session_state["rainfall"] = rain
        st.success("Weather loaded. The sliders below now show the last-30-day averages.")

    except requests.RequestException as error:
        st.error(f"Weather service error: {error}")
    except (KeyError, TypeError, ValueError) as error:
        st.error(f"Could not process the weather information: {error}")


def show_weather():
    data = st.session_state.get("weather")
    if not data:
        return

    past, forecast = split_daily(data)
    current = data["current"]

    st.subheader("🌤️ Weather")
    st.caption(f"Location: {st.session_state['location_name']}")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Now", f"{safe_float(current.get('temperature_2m'), float('nan')):.1f} °C")
    c2.metric("Humidity", f"{safe_float(current.get('relative_humidity_2m'), float('nan')):.0f}%")
    c3.metric("Rain now", f"{safe_float(current.get('precipitation'), 0.0):.1f} mm")
    c4.metric("Wind", f"{safe_float(current.get('wind_speed_10m'), float('nan')):.1f} km/h")

    st.markdown(f"**Last {LOOKBACK_DAYS} days** (used to fill the sliders)")
    d1, d2, d3 = st.columns(3)
    d1.metric("Average temperature", f"{past['t_mean'].mean():.1f} °C")
    d2.metric("Average humidity", f"{past['humidity'].mean():.0f}%")
    d3.metric("Total rainfall", f"{past['rain'].sum():.0f} mm")

    for notice in st.session_state.get("weather_notices", []):
        st.warning(notice)

    st.caption(
        "The crop dataset does not document which time period its rainfall values cover. "
        f"The {LOOKBACK_DAYS}-day total is a reasonable stand-in, not a validated match. "
        "You can adjust the sliders by hand."
    )

    table = forecast.rename(
        columns={
            "date": "Date",
            "t_max": "Max °C",
            "t_min": "Min °C",
            "rain": "Rain (mm)",
            "rain_prob": "Rain chance (%)",
        }
    )[["Date", "Max °C", "Min °C", "Rain (mm)", "Rain chance (%)"]]
    st.markdown("**7-day forecast**")
    st.dataframe(table, hide_index=True)


# ------------------------------------------------------------------
# Page
# ------------------------------------------------------------------
st.title("🌾 KisanSlot AI")
tab_crop, tab_harvest = st.tabs(["Crop recommendation", "Harvest estimate"])

# ================================================================== Tab 1
with tab_crop:
    st.write("Pick a location to fill in the weather, then enter your soil details.")

    method = st.radio(
        "How do you want to set your location?",
        ["Search location", "Select on map", "Use my current location"],
        horizontal=True,
        key="location_method",
    )

    # ---- Method 1: search ------------------------------------------
    if method == "Search location":
        col1, col2, col3 = st.columns(3)
        village = col1.text_input("Village", key="village_input")
        district = col2.text_input("District", key="district_input")
        state_text = col3.text_input("State", key="state_input")

        if st.button("🔍 Search and get weather", key="search_button"):
            if not any([village.strip(), district.strip(), state_text.strip()]):
                st.warning("Please enter at least one location detail.")
            else:
                try:
                    with st.spinner("Searching for the location..."):
                        found = get_coordinates(
                            village.strip(), district.strip(), state_text.strip()
                        )
                    if found:
                        load_weather(found["latitude"], found["longitude"], found["address"])
                    else:
                        st.error("Location not found. Try another spelling or use the map.")
                except requests.RequestException as error:
                    st.error(f"Location search failed: {error}")

    # ---- Method 2: map ---------------------------------------------
    elif method == "Select on map":
        st.write("Zoom in and click your field location.")
        lat0 = st.session_state["selected_latitude"]
        lon0 = st.session_state["selected_longitude"]
        center, zoom = ([lat0, lon0], 12) if lat0 is not None else ([22.5, 80.0], 5)

        farm_map = folium.Map(location=center, zoom_start=zoom, control_scale=True)
        if lat0 is not None:
            folium.Marker([lat0, lon0], tooltip="Selected location").add_to(farm_map)

        # Only clicks trigger a rerun, not panning or zooming.
        map_state = st_folium(
            farm_map,
            height=420,
            use_container_width=True,
            key="farm_map",
            returned_objects=["last_clicked"],
        )

        click = (map_state or {}).get("last_clicked")
        if click:
            lat = safe_float(click.get("lat"))
            lon = safe_float(click.get("lng"))
            if valid_coordinates(lat, lon) and (lat, lon) != (lat0, lon0):
                st.session_state["pending_map_location"] = (lat, lon)

        pending = st.session_state.get("pending_map_location")
        if pending:
            st.info(f"Selected point: {pending[0]:.5f}, {pending[1]:.5f}")
            if st.button("🌤️ Get weather for this point", key="map_button"):
                load_weather(pending[0], pending[1], f"Map point ({pending[0]:.4f}, {pending[1]:.4f})")
                st.session_state["pending_map_location"] = None

    # ---- Method 3: GPS ---------------------------------------------
    else:
        st.write("Press the button below and allow location access in your browser.")
        gps = streamlit_geolocation()
        lat = safe_float(gps.get("latitude")) if isinstance(gps, dict) else None
        lon = safe_float(gps.get("longitude")) if isinstance(gps, dict) else None

        if valid_coordinates(lat, lon):
            accuracy = safe_float(gps.get("accuracy"))
            st.success(f"Location detected: {lat:.5f}, {lon:.5f}")
            if accuracy is not None:
                st.caption(f"Reported accuracy: about {accuracy:.0f} metres.")
            if st.button("🌤️ Get weather at my location", key="gps_button"):
                load_weather(lat, lon, f"My location ({lat:.4f}, {lon:.4f})")
        else:
            st.info("No location yet. If permission is denied, use another method.")

    show_weather()
    st.divider()

    # ---- Inputs -----------------------------------------------------
    st.subheader("🧪 Soil and weather")
    col1, col2 = st.columns(2)

    with col1:
        N = st.slider("Nitrogen (N)", 0, 140, 50)
        P = st.slider("Phosphorus (P)", 5, 145, 50)
        K = st.slider("Potassium (K)", 5, 205, 50)
        ph = st.slider("Soil pH", 3.5, 10.0, 6.5)

    with col2:
        # Values for these three come from session state (key=), so no value= here.
        temperature = st.slider("Temperature (°C)", TEMP_MIN, TEMP_MAX, key="temperature")
        humidity = st.slider("Humidity (%)", HUM_MIN, HUM_MAX, key="humidity")
        rainfall = st.slider("Rainfall (mm)", RAIN_MIN, RAIN_MAX, step=1.0, key="rainfall")

    if st.button("🌱 Recommend crop", type="primary", key="recommend_button"):
        results = recommend_crop(N, P, K, temperature, humidity, ph, rainfall)
        best = results[0]

        if best["confidence"] >= LOW_CONFIDENCE:
            st.success(f"Best match: **{best['crop'].title()}** ({best['confidence']}% confidence)")
        else:
            st.warning(
                f"Low confidence: the closest match is **{best['crop'].title()}** "
                f"({best['confidence']}%). Your inputs don't clearly fit one crop, "
                "so double-check them or ask a local agriculture officer."
            )

        info = CROP_INFO.get(best["crop"])
        if info:
            st.info(f"Season: **{info['season']}**  |  Sowing time: **{info['sowing']}**")

        st.subheader("Top 3 suggestions")
        for r in results:
            st.write(f"{r['crop'].title()}: {r['confidence']}%")
            st.progress(r["confidence"] / 100)

        st.caption(
            "Confidence is the model's score, not a guarantee. "
            "This tool supports decisions and does not replace local agricultural advice."
        )

# ================================================================== Tab 2
with tab_harvest:
    st.write("Estimate the harvest for a crop, state, season and area.")

    crops = available_crops()
    crop = st.selectbox("Crop", crops, index=crops.index("Rice") if "Rice" in crops else 0)

    states = available_states(crop)
    state = st.selectbox(
        "State", states, index=states.index("West Bengal") if "West Bengal" in states else 0
    )

    seasons = available_seasons(crop, state)
    # Pick by priority order (not by list order), so West Bengal rice opens on Winter.
    preferred = next((s for s in ["Kharif", "Whole Year", "Winter"] if s in seasons), seasons[0])
    season = st.selectbox("Season", seasons, index=seasons.index(preferred))
    if crop == "Rice" and {"Autumn", "Winter", "Summer"} & set(seasons):
        st.caption(
            "In eastern states, rice seasons are recorded as Autumn (Aus), "
            "Winter (Aman) and Summer (Boro)."
        )

    area = st.number_input("Area (hectares)", min_value=0.1, value=10.0, step=1.0)

    if st.button("Estimate harvest", key="harvest_button"):
        r = estimate_harvest(crop, state, season, area)

        c1, c2 = st.columns(2)
        c1.metric("Expected yield", f"{r['yield_t_per_ha']} t/ha")
        c2.metric("Expected production", f"{r['production_t']:,} t")

        st.info(
            f"Likely range: **{r['low_t']:,} to {r['high_t']:,} tonnes** "
            f"(typical error for {crop} is about ±{r['typical_error_pct']:.0f}%)."
        )
        if area < 10:
            st.warning(
                "The model was trained on district-level data (areas of 10 hectares or more), "
                "so estimates for very small plots are less reliable."
            )
        st.caption(
            f"Based on government district-level data up to {META['latest_year']}-"
            f"{META['latest_year'] + 1} and state-level averages. It cannot account for "
            "your soil, weather, seeds or farming practices, and it is not a forecast "
            "for future years."
        )
