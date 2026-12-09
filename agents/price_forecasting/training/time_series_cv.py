
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.metrics import mean_absolute_error, mean_squared_error
from statsmodels.tsa.statespace.sarimax import SARIMAX
from xgboost import XGBRegressor
from catboost import CatBoostRegressor


# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BASE_DIR / "eda_outputs" / "selected_crop_market_series.csv"

RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

df = pd.read_csv(DATA_PATH)

df["arrival_date"] = pd.to_datetime(df["arrival_date"])
df["modal_price"] = pd.to_numeric(df["modal_price"])

df = df.dropna()
df = df.sort_values("arrival_date")
df = df.drop_duplicates(subset="arrival_date", keep="last")

prices = df.set_index("arrival_date")["modal_price"].astype(float)

print("Dataset observations:", len(prices))


# --------------------------------------------------
# FEATURE ENGINEERING
# --------------------------------------------------

def create_features(series):

    data = pd.DataFrame(index=series.index)

    for lag in [1, 2, 3, 7, 14]:
        data[f"lag_{lag}"] = series.shift(lag)

    data["rolling_mean_7"] = series.shift(1).rolling(7).mean()
    data["rolling_mean_14"] = series.shift(1).rolling(14).mean()
    data["rolling_std_7"] = series.shift(1).rolling(7).std()

    data["day_of_week"] = series.index.day_of_week
    data["month"] = series.index.month

    data["target"] = series

    return data.dropna()


# --------------------------------------------------
# METRICS
# --------------------------------------------------

def calculate_metrics(actual, predicted):

    mae = mean_absolute_error(actual, predicted)

    rmse = np.sqrt(mean_squared_error(actual, predicted))

    mape = np.mean(
        np.abs((actual - predicted) / actual)
    ) * 100

    return mae, rmse, mape


# --------------------------------------------------
# EXPANDING WINDOW CROSS VALIDATION
# --------------------------------------------------

INITIAL_TRAIN_SIZE = int(len(prices) * 0.60)
VALIDATION_SIZE = 30
STEP_SIZE = 30

features = create_features(prices)

results = []

fold = 1
start = INITIAL_TRAIN_SIZE

while start + VALIDATION_SIZE <= len(prices):

    train_prices = prices.iloc[:start]
    test_prices = prices.iloc[start:start + VALIDATION_SIZE]

    train_features = features[
        features.index < test_prices.index[0]
    ]

    test_features = features[
        features.index.isin(test_prices.index)
    ]

    if len(test_features) != len(test_prices):
        raise ValueError("Feature and test date mismatch.")

    X_train = train_features.drop(columns="target")
    y_train = train_features["target"]

    X_test = test_features.drop(columns="target")
    y_test = test_features["target"]

    print(f"\n========== FOLD {fold} ==========")
    print("Training observations:", len(train_prices))
    print("Validation observations:", len(test_prices))

    # ----------------------------------------------
    # NAIVE BASELINE
    # ----------------------------------------------

    last_train_price = train_prices.iloc[-1]

    naive_predictions = [
        last_train_price
        for _ in range(VALIDATION_SIZE)
    ]

    # ----------------------------------------------
    # SARIMAX
    # ----------------------------------------------

    # Use an integer index because market observations
# do not have perfectly regular calendar intervals.

    sarimax_train = pd.Series(
        train_prices.to_numpy()
    )

    sarimax_model = SARIMAX(
        sarimax_train,
        order=(1, 0, 1),
        enforce_stationarity=False,
        enforce_invertibility=False
    )

    sarimax_result = sarimax_model.fit(disp=False)

    sarimax_predictions = sarimax_result.forecast(
        steps=VALIDATION_SIZE
    )

    # ----------------------------------------------
    # XGBOOST
    # ----------------------------------------------

    xgb_model = XGBRegressor(
        n_estimators=300,
        max_depth=4,
        learning_rate=0.03,
        subsample=0.8,
        colsample_bytree=0.8,
        objective="reg:squarederror",
        random_state=42
    )

    xgb_model.fit(X_train, y_train)

    xgb_predictions = []
    xgb_history = train_prices.copy()

    for date in test_prices.index:

        row = {}

        for lag in [1, 2, 3, 7, 14]:
            row[f"lag_{lag}"] = xgb_history.iloc[-lag]

        row["rolling_mean_7"] = xgb_history.iloc[-7:].mean()
        row["rolling_mean_14"] = xgb_history.iloc[-14:].mean()
        row["rolling_std_7"] = xgb_history.iloc[-7:].std()

        row["day_of_week"] = date.day_of_week
        row["month"] = date.month

        prediction = xgb_model.predict(
            pd.DataFrame([row])
        )[0]

        xgb_predictions.append(prediction)

        xgb_history.loc[date] = prediction

    # ----------------------------------------------
    # CATBOOST
    # ----------------------------------------------

    cat_model = CatBoostRegressor(
        iterations=300,
        depth=6,
        learning_rate=0.03,
        loss_function="RMSE",
        verbose=False,
        random_seed=42
    )

    cat_model.fit(X_train, y_train)

    cat_predictions = []
    cat_history = train_prices.copy()

    for date in test_prices.index:

        row = {}

        for lag in [1, 2, 3, 7, 14]:
            row[f"lag_{lag}"] = cat_history.iloc[-lag]

        row["rolling_mean_7"] = cat_history.iloc[-7:].mean()
        row["rolling_mean_14"] = cat_history.iloc[-14:].mean()
        row["rolling_std_7"] = cat_history.iloc[-7:].std()

        row["day_of_week"] = date.day_of_week
        row["month"] = date.month

        prediction = cat_model.predict(
            pd.DataFrame([row])
        )[0]

        cat_predictions.append(prediction)

        cat_history.loc[date] = prediction

    # ----------------------------------------------
    # EVALUATION
    # ----------------------------------------------

    predictions = {
        "Naive": naive_predictions,
        "SARIMAX": sarimax_predictions.to_numpy(),
        "XGBoost": xgb_predictions,
        "CatBoost": cat_predictions
    }

    for model_name, predicted in predictions.items():

        mae, rmse, mape = calculate_metrics(
            y_test.to_numpy(),
            np.array(predicted)
        )

        results.append({
            "Fold": fold,
            "Model": model_name,
            "MAE": mae,
            "RMSE": rmse,
            "MAPE": mape
        })

        print(
            f"{model_name}: "
            f"MAE={mae:.2f}, "
            f"RMSE={rmse:.2f}, "
            f"MAPE={mape:.2f}%"
        )

    fold += 1
    start += STEP_SIZE


# --------------------------------------------------
# SAVE RESULTS
# --------------------------------------------------

results_df = pd.DataFrame(results)

results_df.to_csv(
    RESULTS_DIR / "time_series_cv_results.csv",
    index=False
)

summary = results_df.groupby("Model")[
    ["MAE", "RMSE", "MAPE"]
].mean().sort_values("MAE")

summary.to_csv(
    RESULTS_DIR / "time_series_cv_summary.csv"
)

print("\n========== CROSS VALIDATION SUMMARY ==========")
print(summary)

print("\nResults saved successfully.")
