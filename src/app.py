import streamlit as st
from predict import recommend_crop
from crop_info import CROP_INFO
from harvest import (
    estimate_harvest, available_crops, available_states, available_seasons, META
)

st.set_page_config(page_title="KisanSlot AI", page_icon="🌾")

st.title("🌾 KisanSlot AI")
tab_crop, tab_harvest = st.tabs(["Crop recommendation", "Harvest estimate"])

# ---------------------------------------------------------------- Tab 1
with tab_crop:
    st.write("Enter your soil and weather details to get crop suggestions.")

    col1, col2 = st.columns(2)

    with col1:
        N = st.slider("Nitrogen (N)", 0, 140, 50)
        P = st.slider("Phosphorus (P)", 5, 145, 50)
        K = st.slider("Potassium (K)", 5, 205, 50)
        ph = st.slider("Soil pH", 3.5, 10.0, 6.5)

    with col2:
        temperature = st.slider("Temperature (°C)", 8.0, 44.0, 25.0)
        humidity = st.slider("Humidity (%)", 14.0, 100.0, 70.0)
        rainfall = st.slider("Rainfall (mm)", 20.0, 300.0, 100.0)

    if st.button("Recommend Crop"):
        results = recommend_crop(N, P, K, temperature, humidity, ph, rainfall)
        best = results[0]

        if best["confidence"] >= 60:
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

# ---------------------------------------------------------------- Tab 2
with tab_harvest:
    st.write("Estimate the harvest for a crop, state, season and area.")

    crop = st.selectbox("Crop", available_crops(), index=available_crops().index("Rice"))
    states = available_states(crop)
    state = st.selectbox("State", states,
                         index=states.index("West Bengal") if "West Bengal" in states else 0)
    seasons = available_seasons(crop, state)
    preferred = next((s for s in ["Kharif", "Whole Year", "Winter"] if s in seasons), seasons[0])
    season = st.selectbox("Season", seasons, index=seasons.index(preferred))
    if crop == "Rice" and {"Autumn", "Winter", "Summer"} & set(seasons):
        st.caption("In eastern states, rice seasons are recorded as Autumn (Aus), "
                   "Winter (Aman) and Summer (Boro).")
    area = st.number_input("Area (hectares)", min_value=0.1, value=10.0, step=1.0)

    if st.button("Estimate harvest"):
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