# KisanSlot AI

A crop recommendation system built with Random Forest (scikit-learn) and Streamlit.

**Live app:** https://kisanslot-ai.streamlit.app

## Features
- Predicts the best crop from soil nutrients (N, P, K), pH, temperature, humidity and rainfall
- Shows the top 3 crops with confidence scores
- Shows the typical sowing season for the recommended crop
- Trained on the Kaggle Crop Recommendation dataset (2200 records, 22 crops, ~99.5% test accuracy)

## Project structure
- `Data/`: dataset
- `Notebooks/`: exploration and model training
- `models/`: saved model (`crop_model.pkl`)
- `src/`: `predict.py`, `crop_info.py` and `app.py` (Streamlit app)

## Run locally
```
pip install -r requirements.txt
streamlit run src/app.py
```
