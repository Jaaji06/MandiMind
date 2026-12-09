
import os
import warnings
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error
)

from statsmodels.tsa.statespace.sarimax import SARIMAX

from xgboost import XGBRegressor
from catboost import CatBoostRegressor

warnings.filterwarnings("ignore")

# =====================================================
# 1. PATHS AND CONFIGURATION
# =====================================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_PATH = os.path.join(
    BASE_DIR,
    "eda_outputs",
    "selected_crop_market_series.csv"
)

MODEL_DIR = os.path.join(BASE_DIR, "models")
RESULT_DIR = os.path.join(BASE_DIR, "results")

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(RESULT_DIR, exist_ok=True)

TEST_RATIO = 0.20
FORECAST_STEPS = 7

print("\n========================================")
print(" MANDIMIND - PRICE FORECASTING")
print(" Crop: Tomato | Market: Kolar")
print("========================================\n")


# =====================================================
# 2. LOAD AND PREPARE DATA
# =====================================================

df = pd.read_csv(DATA_PATH)

df["arrival_date"] = pd.to_datetime(
    df["arrival_date"],
    errors="coerce"
)

df["modal_price"] = pd.to_numeric(
    df["modal_price"],
    errors="coerce"
)

df = df.dropna(
    subset=["arrival_date", "modal_price"]
)

df = df[df["modal_price"] > 0]

df = df.sort_values("arrival_date")

# Keep one observation per date.
# The EDA output already has no duplicate dates.
df = df.drop_duplicates(
    subset=["arrival_date"],
    keep="last"
)

df = df.reset_index(drop=True)

dates = df["arrival_date"]
prices = df["modal_price"].astype(float)

print("Dataset loaded successfully.")
print("Total observations:", len(df))
print("Start date:", dates.min().date())
print("End date:", dates.max().date())


# =====================================================
# 3. TRAIN-TEST SPLIT
# =====================================================

split_index = int(len(df) * (1 - TEST_RATIO))

train_prices = prices.iloc[:split_index]
test_prices = prices.iloc[split_index:]

print("\nTraining observations:", len(train_prices))
print("Testing observations:", len(test_prices))

print(
    "Training period:",
    dates.iloc[0].date(),
    "to",
    dates.iloc[split_index - 1].date()
)

print(
    "Testing period:",
    dates.iloc[split_index].date(),
    "to",
    dates.iloc[-1].date()
)


# =====================================================
# 4. EVALUATION FUNCTION
# =====================================================

def calculate_metrics(actual, predicted):

    actual = np.asarray(actual)
    predicted = np.asarray(predicted)

    mae = mean_absolute_error(actual, predicted)

    rmse = np.sqrt(
        mean_squared_error(actual, predicted)
    )

    nonzero = actual != 0

    mape = (
        np.mean(
            np.abs(
                (actual[nonzero] - predicted[nonzero])
                / actual[nonzero]
            )
        ) * 100
    )

    return {
        "MAE": mae,
        "RMSE": rmse,
        "MAPE": mape
    }


# =====================================================
# 5. SARIMAX MODEL
# =====================================================

print("\n----------------------------------------")
print("Training SARIMAX...")
print("----------------------------------------")

sarimax_model = SARIMAX(
    train_prices.to_numpy(),
    order=(1, 0, 1),
    trend="c",
    enforce_stationarity=False,
    enforce_invertibility=False
)

sarimax_result = sarimax_model.fit(
    disp=False,
    maxiter=200
)

# Append actual test observations one by one
# internally, so predictions are one-step-ahead.
sarimax_updated = sarimax_result.append(
    test_prices.to_numpy(),
    refit=False
)

sarimax_predictions = np.asarray(
    sarimax_updated.fittedvalues[-len(test_prices):]
)

sarimax_metrics = calculate_metrics(
    test_prices,
    sarimax_predictions
)

print("SARIMAX training completed.")
print(sarimax_metrics)

sarimax_result.save(
    os.path.join(MODEL_DIR, "sarimax_tomato_kolar.pkl")
)


# =====================================================
# 6. FEATURE ENGINEERING FOR XGBOOST/CATBOOST
# =====================================================

print("\n----------------------------------------")
print("Creating forecasting features...")
print("----------------------------------------")

feature_df = df.copy()

# Historical price lags
for lag in [1, 2, 3, 7, 14]:

    feature_df[f"lag_{lag}"] = (
        feature_df["modal_price"].shift(lag)
    )

# Rolling statistics using past observations only
for window in [3, 7, 14]:

    feature_df[f"rolling_mean_{window}"] = (
        feature_df["modal_price"]
        .shift(1)
        .rolling(window)
        .mean()
    )

    feature_df[f"rolling_std_{window}"] = (
        feature_df["modal_price"]
        .shift(1)
        .rolling(window)
        .std()
    )

# Calendar features
feature_df["month"] = dates.dt.month
feature_df["day_of_week"] = dates.dt.dayofweek
feature_df["day_of_year"] = dates.dt.dayofyear

feature_df = feature_df.dropna().reset_index(drop=True)

FEATURE_COLUMNS = [
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_7",
    "lag_14",
    "rolling_mean_3",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_std_3",
    "rolling_std_7",
    "rolling_std_14",
    "month",
    "day_of_week",
    "day_of_year"
]

# Split using the original chronological boundary.
train_features = feature_df[
    feature_df.index < split_index - 14
]

test_features = feature_df[
    feature_df.index >= split_index - 14
]

# The feature rows corresponding to the test period
# begin at the original split index.
test_features = feature_df[
    feature_df["arrival_date"] >= dates.iloc[split_index]
]

X_train = train_features[FEATURE_COLUMNS]
y_train = train_features["modal_price"]

X_test = test_features[FEATURE_COLUMNS]
y_test = test_features["modal_price"]

print("Feature engineering completed.")
print("Training feature rows:", len(X_train))
print("Testing feature rows:", len(X_test))


# =====================================================
# 7. XGBOOST MODEL
# =====================================================

print("\n----------------------------------------")
print("Training XGBoost...")
print("----------------------------------------")

xgb_model = XGBRegressor(
    n_estimators=500,
    learning_rate=0.03,
    max_depth=5,
    subsample=0.8,
    colsample_bytree=0.8,
    objective="reg:squarederror",
    random_state=42,
    n_jobs=-1
)

xgb_model.fit(X_train, y_train)

xgb_predictions = xgb_model.predict(X_test)

xgb_metrics = calculate_metrics(
    y_test,
    xgb_predictions
)

print("XGBoost training completed.")
print(xgb_metrics)

xgb_model.save_model(
    os.path.join(MODEL_DIR, "xgboost_tomato_kolar.json")
)


# =====================================================
# 8. CATBOOST MODEL
# =====================================================

print("\n----------------------------------------")
print("Training CatBoost...")
print("----------------------------------------")

cat_model = CatBoostRegressor(
    iterations=500,
    learning_rate=0.03,
    depth=6,
    loss_function="RMSE",
    verbose=False,
    random_seed=42
)

cat_model.fit(X_train, y_train)

cat_predictions = cat_model.predict(X_test)

cat_metrics = calculate_metrics(
    y_test,
    cat_predictions
)

print("CatBoost training completed.")
print(cat_metrics)

cat_model.save_model(
    os.path.join(MODEL_DIR, "catboost_tomato_kolar.cbm")
)


# =====================================================
# 9. COMPARE MODEL PERFORMANCE
# =====================================================

results = pd.DataFrame([
    {"Model": "SARIMAX", **sarimax_metrics},
    {"Model": "XGBoost", **xgb_metrics},
    {"Model": "CatBoost", **cat_metrics}
])

results = results.sort_values("RMSE")

print("\n========================================")
print(" MODEL PERFORMANCE COMPARISON")
print("========================================")

print(results.to_string(index=False))

results.to_csv(
    os.path.join(RESULT_DIR, "model_comparison.csv"),
    index=False
)


# =====================================================
# 10. SAVE TEST PREDICTIONS
# =====================================================

predictions_df = pd.DataFrame({
    "arrival_date": dates.iloc[split_index:].to_numpy(),
    "actual_price": test_prices.to_numpy(),
    "sarimax_prediction": sarimax_predictions,
    "xgboost_prediction": xgb_predictions,
    "catboost_prediction": cat_predictions
})

predictions_df.to_csv(
    os.path.join(RESULT_DIR, "test_predictions.csv"),
    index=False
)


# =====================================================
# 11. PLOT MODEL COMPARISON
# =====================================================

plt.figure(figsize=(14, 6))

plt.plot(
    predictions_df["arrival_date"],
    predictions_df["actual_price"],
    label="Actual Price",
    linewidth=2
)

plt.plot(
    predictions_df["arrival_date"],
    predictions_df["sarimax_prediction"],
    label="SARIMAX"
)

plt.plot(
    predictions_df["arrival_date"],
    predictions_df["xgboost_prediction"],
    label="XGBoost"
)

plt.plot(
    predictions_df["arrival_date"],
    predictions_df["catboost_prediction"],
    label="CatBoost"
)

plt.title("Tomato Kolar - Actual vs Predicted Prices")
plt.xlabel("Date")
plt.ylabel("Modal Price")
plt.legend()
plt.xticks(rotation=45)
plt.tight_layout()

plt.savefig(
    os.path.join(RESULT_DIR, "model_comparison.png")
)

plt.close()


# =====================================================
# 12. FUTURE FORECASTING - NEXT 7 OBSERVATIONS
# =====================================================

print("\n----------------------------------------")
print("Generating future forecasts...")
print("----------------------------------------")

# Infer typical interval between market observations.
date_gaps = dates.diff().dt.days.dropna()

median_gap = max(
    1,
    int(round(date_gaps.median()))
)

future_dates = [
    dates.iloc[-1] + pd.Timedelta(days=median_gap * i)
    for i in range(1, FORECAST_STEPS + 1)
]

# SARIMAX forecast
sarimax_future = sarimax_result.append(
    test_prices.to_numpy(),
    refit=False
).forecast(steps=FORECAST_STEPS)

# Tree model forecasts recursively.
# Each predicted value becomes an input lag
# for the next forecast.

def recursive_tree_forecast(model, history, future_dates):

    history = list(history)
    forecasts = []

    for future_date in future_dates:

        h = np.asarray(history)

        row = {
            "lag_1": h[-1],
            "lag_2": h[-2],
            "lag_3": h[-3],
            "lag_7": h[-7],
            "lag_14": h[-14],
            "rolling_mean_3": np.mean(h[-3:]),
            "rolling_mean_7": np.mean(h[-7:]),
            "rolling_mean_14": np.mean(h[-14:]),
            "rolling_std_3": np.std(h[-3:], ddof=1),
            "rolling_std_7": np.std(h[-7:], ddof=1),
            "rolling_std_14": np.std(h[-14:], ddof=1),
            "month": future_date.month,
            "day_of_week": future_date.dayofweek,
            "day_of_year": future_date.dayofyear
        }

        input_df = pd.DataFrame(
            [row],
            columns=FEATURE_COLUMNS
        )

        prediction = float(model.predict(input_df)[0])

        prediction = max(0, prediction)

        forecasts.append(prediction)
        history.append(prediction)

    return forecasts


# Use all observed data for future forecasts.
xgb_future = recursive_tree_forecast(
    xgb_model,
    prices,
    future_dates
)

cat_future = recursive_tree_forecast(
    cat_model,
    prices,
    future_dates
)

future_df = pd.DataFrame({
    "forecast_date": future_dates,
    "sarimax_forecast": np.asarray(sarimax_future),
    "xgboost_forecast": xgb_future,
    "catboost_forecast": cat_future
})

future_df.to_csv(
    os.path.join(RESULT_DIR, "future_forecasts.csv"),
    index=False
)

print("\nFUTURE PRICE FORECASTS")
print(future_df.to_string(index=False))


# =====================================================
# 13. FINAL SUMMARY
# =====================================================

print("\n========================================")
print(" FORECASTING PIPELINE COMPLETED")
print("========================================")

print("\nSaved models in:", MODEL_DIR)
print("Saved results in:", RESULT_DIR)

print("\nGenerated files:")
print("- model_comparison.csv")
print("- test_predictions.csv")
print("- future_forecasts.csv")
print("- model_comparison.png")

print("\nNext step: Validate results and expand")
print("to other crop-mandi combinations.")
