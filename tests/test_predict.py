import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from predict import recommend_crop, _model
from crop_info import CROP_INFO

RICE = dict(N=90, P=42, K=43, temperature=20.9, humidity=82.0, ph=6.5, rainfall=202.9)


def test_returns_three_sorted_results():
    results = recommend_crop(**RICE)
    assert len(results) == 3
    confs = [r["confidence"] for r in results]
    assert confs == sorted(confs, reverse=True)


def test_known_rice_sample():
    assert recommend_crop(**RICE)[0]["crop"] == "rice"


def test_confidence_values_are_valid():
    results = recommend_crop(**RICE)
    assert all(0 <= r["confidence"] <= 100 for r in results)
    assert sum(r["confidence"] for r in results) <= 100.5


def test_every_crop_has_season_info():
    assert set(_model.classes_) <= set(CROP_INFO)
