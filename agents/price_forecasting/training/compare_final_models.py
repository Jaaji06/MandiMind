
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from xgboost import XGBRegressor
from statsmodels.tsa.statespace.sarimax import SARIMAX

warnings.filterwarnings("ignore")

# ============================================================
# 1. PATHS AND EXPERIMENT SETTINGS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[3]

DATA_PATH = (
    BASE_DIR / "agents" / "price_forecasting"
    / "eda_outputs" / "selected_crop_market_series.csv"
)

RESULTS_DIR = (
    BASE_DIR / "agents" / "price_forecasting" / "results"
)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

INITIAL_TRAIN_RATIO = 0.60
VALIDATION_SIZE = 30
STEP_SIZE = 30

# Best configuration from hyperparameter tuning
XGB_PARAMETERS = {
    "n_estimators": 200,
    "max_depth": 2,
    "learning_rate": 0.05,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "objective": "reg:squarederror",
    "random_state": 42,
    "n_jobs": -1,
    "verbosity": 0,
}

SARIMAX_ORDER = (1, 0, 1)

# ============================================================
# 2. LOAD DATA
# ============================================================

print("\n========== LOADING TOMATO-KOLAR DATA ==========")

df = pd.read_csv(DATA_PATH)

df["arrival_date"] = pd.to_datetime(
    df["arrival_date"], errors="coerce"
)

df["modal_price"] = pd.to_numeric(
    df["modal_price"], errors="coerce"
)

df = df.dropna(
    subset=["arrival_date", "modal_price"]
).sort_values("arrival_date")

df = (
    df.groupby("arrival_date", as_index=False)["modal_price"]
    .median()
)

dates = df["arrival_date"].reset_index(drop=True)
prices = df["modal_price"].astype(float).reset_index(drop=True)

print("Observations:", len(prices))
print("Start:", dates.iloc[0].date())
print("End:", dates.iloc[-1].date())

# ============================================================
# 3. ENHANCED FEATURE ENGINEERING
# ============================================================

def create_features(history, target_date):

    history = np.asarray(history, dtype=float)

    previous_1 = history[-2]
    previous_7 = history[-8]

    pct_change_1 = (
        (history[-1] - previous_1) / previous_1
        if previous_1 != 0 else 0
    )

    pct_change_7 = (
        (history[-1] - previous_7) / previous_7
        if previous_7 != 0 else 0
    )

    return {
        "lag_1": history[-1],
        "lag_2": history[-2],
        "lag_3": history[-3],
        "lag_7": history[-7],
        "lag_14": history[-14],

        "rolling_mean_7": np.mean(history[-7:]),
        "rolling_mean_14": np.mean(history[-14:]),

        "rolling_std_7": np.std(history[-7:], ddof=1),
        "rolling_std_14": np.std(history[-14:], ddof=1),

        "pct_change_1": pct_change_1,
        "pct_change_7": pct_change_7,

        "day_of_week": target_date.dayofweek,
        "month": target_date.month,
    }


def create_training_data(train_prices, train_dates):

    X = []
    y = []

    for i in range(14, len(train_prices)):

        row = create_features(
            train_prices[:i],
            train_dates.iloc[i]
        )

        X.append(row)
        y.append(train_prices[i])

    return pd.DataFrame(X), np.asarray(y)


# ============================================================
# 4. MODEL FORECASTING FUNCTIONS
# ============================================================

def forecast_xgboost(
    train_prices,
    train_dates,
    validation_dates
):

    X_train, y_train = create_training_data(
        train_prices,
        train_dates
    )

    model = XGBRegressor(**XGB_PARAMETERS)
    model.fit(X_train, y_train)

    history = list(train_prices)
    predictions = []

    for target_date in validation_dates:

        row = create_features(history, target_date)

        X_next = pd.DataFrame(
            [row],
            columns=X_train.columns
        )

        prediction = float(model.predict(X_next)[0])

        predictions.append(prediction)
        history.append(prediction)

    return predictions


def forecast_sarimax(train_prices):

    # Integer index ensures SARIMAX does not rely on
    # an irregular DatetimeIndex for its forecasting horizon.
    train_series = pd.Series(
        np.asarray(train_prices, dtype=float)
    )

    model = SARIMAX(
        train_series,
        order=SARIMAX_ORDER,
        enforce_stationarity=False,
        enforce_invertibility=False
    )

    fitted_model = model.fit(disp=False)

    predictions = fitted_model.forecast(
        steps=VALIDATION_SIZE
    )

    return np.asarray(predictions, dtype=float)


def forecast_naive(train_prices):

    # Every future observation is predicted as the
    # last known training price.
    last_price = float(train_prices[-1])

    return [
        last_price
        for _ in range(VALIDATION_SIZE)
    ]


# ============================================================
# 5. EVALUATION METRICS
# ============================================================

def calculate_metrics(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = actual - predicted

    mae = np.mean(np.abs(errors))

    rmse = np.sqrt(np.mean(errors ** 2))

    mape = np.mean(
        np.abs(errors) /
        np.maximum(np.abs(actual), 1e-8)
    ) * 100

    return mae, rmse, mape


# ============================================================
# 6. EXPANDING-WINDOW VALIDATION
# ============================================================

initial_train_size = int(
    len(prices) * INITIAL_TRAIN_RATIO
)

fold_starts = range(
    initial_train_size,
    len(prices) - VALIDATION_SIZE + 1,
    STEP_SIZE
)

models = [
    "Tuned_XGBoost",
    "SARIMAX",
    "Naive"
]

fold_results = []
prediction_results = []

print("\n========== STARTING FINAL MODEL COMPARISON ==========")

print("Initial training size:", initial_train_size)
print("Validation size:", VALIDATION_SIZE)
print("Number of folds:", len(fold_starts))

for fold_number, start in enumerate(fold_starts, start=1):

    end = start + VALIDATION_SIZE

    train_prices = prices.iloc[:start].to_numpy()
    train_dates = dates.iloc[:start]

    actual = prices.iloc[start:end].to_numpy()
    validation_dates = dates.iloc[start:end]

    print(
        f"\nFold {fold_number}/{len(fold_starts)} "
        f"| Validation: {validation_dates.iloc[0].date()} "
        f"to {validation_dates.iloc[-1].date()}"
    )

    predictions_by_model = {
        "Tuned_XGBoost": forecast_xgboost(
            train_prices,
            train_dates,
            validation_dates
        ),

        "SARIMAX": forecast_sarimax(
            train_prices
        ),

        "Naive": forecast_naive(
            train_prices
        )
    }

    for model_name, predicted in predictions_by_model.items():

        mae, rmse, mape = calculate_metrics(
            actual,
            predicted
        )

        fold_results.append({
            "Fold": fold_number,
            "Model": model_name,
            "Train_Size": len(train_prices),
            "Validation_Size": len(actual),
            "Validation_Start": validation_dates.iloc[0].date(),
            "Validation_End": validation_dates.iloc[-1].date(),
            "MAE": mae,
            "RMSE": rmse,
            "MAPE": mape
        })

        for i in range(len(actual)):

            prediction_results.append({
                "Fold": fold_number,
                "Model": model_name,
                "Date": validation_dates.iloc[i],
                "Actual": actual[i],
                "Predicted": predicted[i],
                "Absolute_Error": abs(
                    actual[i] - predicted[i]
                )
            })

        print(
            f"{model_name:16s} "
            f"| MAE: {mae:8.2f} "
            f"| RMSE: {rmse:8.2f} "
            f"| MAPE: {mape:7.2f}%"
        )


# ============================================================
# 7. SAVE FOLD-LEVEL RESULTS
# ============================================================

fold_df = pd.DataFrame(fold_results)

fold_path = (
    RESULTS_DIR / "final_model_comparison_folds.csv"
)

fold_df.to_csv(fold_path, index=False)

predictions_df = pd.DataFrame(prediction_results)

predictions_path = (
    RESULTS_DIR / "final_model_comparison_predictions.csv"
)

predictions_df.to_csv(
    predictions_path,
    index=False
)


# ============================================================
# 8. SUMMARY OF MODEL PERFORMANCE
# ============================================================

summary = (
    fold_df
    .groupby("Model")
    .agg(
        Mean_MAE=("MAE", "mean"),
        Std_MAE=("MAE", "std"),
        Median_MAE=("MAE", "median"),

        Mean_RMSE=("RMSE", "mean"),
        Std_RMSE=("RMSE", "std"),
        Median_RMSE=("RMSE", "median"),

        Mean_MAPE=("MAPE", "mean"),
        Std_MAPE=("MAPE", "std"),
        Median_MAPE=("MAPE", "median"),

        Fold_Count=("Fold", "count")
    )
    .reset_index()
)


# ============================================================
# 9. COUNT FOLD WINS
# ============================================================

for metric in ["MAE", "RMSE", "MAPE"]:

    winners = (
        fold_df.loc[
            fold_df.groupby("Fold")[metric].idxmin(),
            ["Model"]
        ]
        .value_counts()
        .rename(f"{metric}_Fold_Wins")
        .reset_index()
    )

    summary = summary.merge(
        winners,
        on="Model",
        how="left"
    )

    summary[f"{metric}_Fold_Wins"] = (
        summary[f"{metric}_Fold_Wins"]
        .fillna(0)
        .astype(int)
    )


summary = summary.sort_values(
    ["Mean_MAE", "Mean_RMSE", "Mean_MAPE"]
).reset_index(drop=True)

summary.insert(
    0,
    "Rank",
    range(1, len(summary) + 1)
)

summary_path = (
    RESULTS_DIR / "final_model_comparison_summary.csv"
)

summary.to_csv(summary_path, index=False)


# ============================================================
# 10. DISPLAY RESULTS
# ============================================================

print("\n\n========== FINAL MODEL COMPARISON ==========")

display_columns = [
    "Rank",
    "Model",
    "Mean_MAE",
    "Mean_RMSE",
    "Mean_MAPE",
    "MAE_Fold_Wins",
    "RMSE_Fold_Wins",
    "MAPE_Fold_Wins"
]

print(
    summary[display_columns]
    .round(2)
    .to_string(index=False)
)

print("\n========== BEST MODEL BY MEAN MAE ==========")

best = summary.iloc[0]

print("Model:", best["Model"])
print("Mean MAE:", round(best["Mean_MAE"], 2))
print("Mean RMSE:", round(best["Mean_RMSE"], 2))
print("Mean MAPE:", round(best["Mean_MAPE"], 2))

print("\n========== SAVED FILES ==========")

print(fold_path)
print(summary_path)
print(predictions_path)

print("\nFinal comparison completed successfully.")
