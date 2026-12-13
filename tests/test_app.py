import datetime as dt
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))

TODAY = dt.date(2026, 12, 13)
DATES = [(TODAY + dt.timedelta(days=i)).isoformat() for i in range(-30, 7)]


def fake_get(rain_per_day):
    n = len(DATES)
    weather = {
        "current": {"time": TODAY.isoformat() + "T12:00", "temperature_2m": 30.0,
                    "relative_humidity_2m": 60, "precipitation": 0.0, "wind_speed_10m": 9.0},
        "daily": {"time": DATES, "temperature_2m_mean": [28.0] * n,
                  "temperature_2m_max": [33.0] * n, "temperature_2m_min": [23.0] * n,
                  "relative_humidity_2m_mean": [75.0] * n,
                  "precipitation_sum": [rain_per_day] * n,
                  "precipitation_probability_max": [40] * n},
    }
    place = [{"lat": "22.9", "lon": "88.4", "display_name": "Test village, West Bengal, India"}]

    def _get(url, **kwargs):
        response = MagicMock()
        response.raise_for_status.return_value = None
        response.json.return_value = place if "nominatim" in url else weather
        return response

    return _get


def run_app():
    return AppTest.from_file(str(SRC / "app.py"), default_timeout=90).run()


def search(at):
    at.radio(key="location_method").set_value("Search location").run()
    at.text_input(key="village_input").set_value("Test").run()
    at.button(key="search_button").click().run()
    return at


def test_app_starts_without_errors():
    st.cache_data.clear()
    with patch("requests.get", side_effect=fake_get(4.0)):
        at = run_app()
    assert not at.exception


def test_weather_fills_sliders_with_30_day_averages():
    st.cache_data.clear()
    with patch("requests.get", side_effect=fake_get(4.0)):
        at = search(run_app())
    assert not at.exception
    assert at.slider(key="temperature").value == pytest.approx(28.0)
    assert at.slider(key="humidity").value == pytest.approx(75.0)
    assert at.slider(key="rainfall").value == pytest.approx(120.0)  # 30 days x 4 mm


def test_rainfall_is_kept_inside_the_model_range():
    st.cache_data.clear()
    with patch("requests.get", side_effect=fake_get(0.0)):
        at = search(run_app())
    assert at.slider(key="rainfall").value == 20.0


def test_harvest_defaults_to_winter_for_west_bengal_rice():
    st.cache_data.clear()
    with patch("requests.get", side_effect=fake_get(4.0)):
        at = run_app()
    assert at.selectbox[2].value == "Winter"
