# KisanSlot AI

![Tests](https://github.com/ras54321/KisanSlot-AI/actions/workflows/tests.yml/badge.svg)

A farming assistant with two tools, built with scikit-learn and Streamlit:

1. **Crop recommendation:** suggests the best crops from soil nutrients (N, P, K), pH, temperature, humidity and rainfall.
2. **Harvest estimate:** estimates yield and production for a chosen crop, state, season and area.

**Live app:** https://kisanslot-ai.streamlit.app

![Crop recommendation](docs/crop_tab.png)
![Harvest estimate](docs/harvest_tab.png)

## Crop recommendation model
- Random Forest trained on the Kaggle Crop Recommendation dataset (2,200 rows, 22 crops, 100 rows each).
- About 99.5% accuracy on a held-out test set and in 5-fold cross-validation.
- Shows the top 3 crops with confidence scores, a low-confidence warning below 60%, and typical sowing seasons.

## Harvest estimate model
- Gradient boosting (HistGradientBoostingRegressor) that predicts yield in tonnes per hectare, then multiplies by area.
- Data: Crop Wise Area, Production and Yield, Ministry of Agriculture & Farmers Welfare, Government of India (district level, 1997-98 to 2022-23).
- Cleaning: removed the double-counting "Total" season, coconut (counted in nuts), zero or missing values, areas under 10 hectares, crops with fewer than 1,000 rows and implausible yields. About 353,000 rows and 51 crops remain.
- Evaluation: trained on years up to 2018 and tested on 2019-2022.
  - Mean absolute error 1.07 t/ha, against 1.31 t/ha for a simple "average yield of this crop in this state" baseline (about 18% better). R-squared 0.92.
  - Typical error by crop: rice and wheat about 18-19%, onion 21%, maize, groundnut, mustard and urad 27-28%, moong and sesamum 33-36%.
  - Held-out district check (Nadia, West Bengal, never seen in training): median error 17% on production.

## Limitations
- The crop dataset is very clean and looks synthetic, so real-world accuracy will be lower. Accuracy falls to roughly 88% when inputs are 20% noisy.
- Confidence is the model's score, not the probability that a crop will succeed on a real farm.
- The harvest model works at state level and cannot tell districts apart, or account for soil, weather, seeds or farming practices.
- Estimates use the latest data year and are not forecasts for future years.
- Very small plots (under 10 hectares) are outside the training range.
- Season names follow the government dataset, and states use different names. For example, some record rice as Autumn, Winter and Summer instead of Kharif and Rabi.
- Sowing seasons in the recommendation tool are general guidelines for India and vary by region.
- This tool supports decisions and does not replace local agricultural advice.

## Project structure
- `Data/`: crop recommendation dataset (the large government dataset is not stored in the repo)
- `Notebooks/`: exploration and model training
- `models/`: saved models and metadata
- `src/`: `app.py`, `predict.py`, `harvest.py`, `crop_info.py`
- `tests/`: pytest tests

## Run locally
```
pip install -r requirements.txt
streamlit run src/app.py
```

## Run the tests
```
python -m pytest -q
```
