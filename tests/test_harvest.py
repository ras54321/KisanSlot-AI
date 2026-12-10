import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from harvest import estimate_harvest, available_crops, available_states, available_seasons, META


def test_rice_estimate_is_sensible():
    season = available_seasons("Rice", "West Bengal")[0]
    r = estimate_harvest("Rice", "West Bengal", season, 100)
    assert 0.3 < r["yield_t_per_ha"] < 10
    assert r["low_t"] <= r["production_t"] <= r["high_t"]


def test_zero_area_raises():
    season = available_seasons("Rice", "West Bengal")[0]
    with pytest.raises(ValueError):
        estimate_harvest("Rice", "West Bengal", season, 0)


def test_every_crop_has_states_and_seasons():
    for crop in available_crops():
        states = available_states(crop)
        assert states
        assert available_seasons(crop, states[0])


def test_error_percentages_are_valid():
    assert all(0 < c["typical_error_pct"] < 100 for c in META["crops"].values())
