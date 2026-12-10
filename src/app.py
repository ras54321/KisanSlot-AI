import streamlit as st
from predict import recommend_crop
from crop_info import CROP_INFO

st.set_page_config(page_title="KisanSlot AI", page_icon="🌾")

st.title("🌾 KisanSlot AI: Crop Recommendation")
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