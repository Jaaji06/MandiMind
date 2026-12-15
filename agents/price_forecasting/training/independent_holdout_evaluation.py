
import warnings
import json
from pathlib import Path

import numpy as np
import pandas as pd

from xgboost import XGBRegressor
from statsmodels.tsa.statespace.sarimax import SARIMAX

warnings.filterwarnings("ignore")

# --------------------------------------------------
# PATHS AND SETTINGS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BASE_DIR / "eda_outputs" / "selected_crop_market_series.csv"
RESULTS_DIR = BASE_DIR / "results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

HOLDOUT_RATIO = 0.20
INITIAL_TRAIN_RATIO = 0.60
VALIDATION_SIZE = 30
STEP_SIZE = 30

RANDOM_STATE = 42

# Nine XGBoost configurations to compare.
PARAMETER_CONFIGS = [
    {"n_estimators": 200, "max_depth": 2, "learning_rate": 0.05},
    {"n_estimators": 300, "max_depth": 2, "learning_rate": 0.05},
    {"n_estimators": 500, "max_depth": 2, "learning_rate": 0.05},
    {"n_estimators": 200, "max_depth": 3, "learning_rate": 0.05},
    {"n_estimators": 300, "max_depth": 3, "learning_rate": 0.05},
    {"n_estimators": 500, "max_depth": 3, "learning_rate": 0.05},
    {"n_estimators": 200, "max_depth": 4, "learning_rate": 0.05},
    {"n_estimators": 300, "max_depth": 4, "learning_rate": 0.05},
    {"n_estimators": 500, "max_depth": 4, "learning_rate": 0.05},
]


# --------------------------------------------------
# FEATURE ENGINEERING
# --------------------------------------------------

def create_features(history, target_date):
    history = np.asarray(history, dtype=float)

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

        "pct_change_1": (
            history[-1] / history[-2] - 1
            if history[-2] != 0 else 0
        ),

        "pct_change_7": (
            history[-1] / history[-8] - 1
            if history[-8] != 0 else 0
        ),

        "day_of_week": target_date.day_of_week,
        "month": target_date.month,
    }


def build_training_data(prices, dates):
    rows = []
    targets = []

    for i in range(14, len(prices)):
        history = prices[:i]

        features = create_features(
            history,
            dates[i]
        )

        rows.append(features)
        targets.append(prices[i])

    X = pd.DataFrame(rows)
    y = np.asarray(targets, dtype=float)

    return X, y


# --------------------------------------------------
# MODEL AND FORECAST FUNCTIONS
# --------------------------------------------------

def create_xgboost(params):
    return XGBRegressor(
        n_estimators=params["n_estimators"],
        max_depth=params["max_depth"],
        learning_rate=params["learning_rate"],
        subsample=0.8,
        colsample_bytree=0.8,
        objective="reg:squarederror",
        random_state=RANDOM_STATE,
        n_jobs=-1
    )


def forecast_xgboost(history, future_dates, params):
    X_train, y_train = build_training_data(
        history,
        history_dates[:len(history)]
    )

    model = create_xgboost(params)
    model.fit(X_train, y_train)

    recursive_history = list(history)
    predictions = []

    for target_date in future_dates:
        features = create_features(
            recursive_history,
            target_date
        )

        X_future = pd.DataFrame([features])
        prediction = float(model.predict(X_future)[0])

        predictions.append(prediction)
        recursive_history.append(prediction)

    return predictions


def forecast_sarimax(history, steps):
    series = pd.Series(
        np.asarray(history, dtype=float)
    )

    model = SARIMAX(
        series,
        order=(1, 0, 1),
        enforce_stationarity=False,
        enforce_invertibility=False
    )

    fitted_model = model.fit(disp=False)

    predictions = fitted_model.forecast(
        steps=steps
    )

    return np.asarray(predictions, dtype=float)


def forecast_naive(history, steps):
    last_price = float(history[-1])

    return [last_price] * steps


# --------------------------------------------------
# EVALUATION METRICS
# --------------------------------------------------

def calculate_metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = actual - predicted

    mae = np.mean(np.abs(errors))
    rmse = np.sqrt(np.mean(errors ** 2))

    mape = np.mean(
        np.abs(errors / actual)
    ) * 100

    return {
        "MAE": mae,
        "RMSE": rmse,
        "MAPE": mape
    }


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

print("\n========== LOADING TOMATO-KOLAR DATA ==========")

df = pd.read_csv(DATA_PATH)

df["arrival_date"] = pd.to_datetime(
    df["arrival_date"]
)

df = df.sort_values("arrival_date").reset_index(drop=True)

df = df.dropna(
    subset=["arrival_date", "modal_price"]
)

df = df.drop_duplicates(
    subset=["arrival_date"],
    keep="last"
).reset_index(drop=True)

dates = list(df["arrival_date"])
prices = df["modal_price"].astype(float).to_numpy()

# Used by the forecasting function for the current history.
history_dates = dates

total_observations = len(prices)

holdout_start = int(
    total_observations * (1 - HOLDOUT_RATIO)
)

development_prices = prices[:holdout_start]
development_dates = dates[:holdout_start]

holdout_prices = prices[holdout_start:]
holdout_dates = dates[holdout_start:]

print(f"Total observations: {total_observations}")
print(f"Development observations: {len(development_prices)}")
print(f"Holdout observations: {len(holdout_prices)}")

print(
    f"Development period: {development_dates[0].date()} "
    f"to {development_dates[-1].date()}"
)

print(
    f"Untouched holdout period: {holdout_dates[0].date()} "
    f"to {holdout_dates[-1].date()}"
)


# --------------------------------------------------
# PART 1: TUNE XGBOOST ON DEVELOPMENT DATA ONLY
# --------------------------------------------------

print("\n========== PART 1: DEVELOPMENT-DATA TUNING ==========")

initial_train_size = int(
    len(development_prices) * INITIAL_TRAIN_RATIO
)

tuning_results = []

fold = 0
train_end = initial_train_size

while train_end < len(development_prices):
    validation_end = min(
        train_end + VALIDATION_SIZE,
        len(development_prices)
    )

    if validation_end - train_end < 10:
        break

    fold += 1

    train_prices = development_prices[:train_end]
    train_dates = development_dates[:train_end]

    validation_prices = development_prices[
        train_end:validation_end
    ]

    validation_dates = development_dates[
        train_end:validation_end
    ]

    # Set the global date history to the training period.
    history_dates = train_dates

    print(
        f"\nTuning fold {fold} | "
        f"{validation_dates[0].date()} to "
        f"{validation_dates[-1].date()}"
    )

    for config_number, params in enumerate(
        PARAMETER_CONFIGS, start=1
    ):
        predictions = forecast_xgboost(
            train_prices,
            validation_dates,
            params
        )

        metrics = calculate_metrics(
            validation_prices,
            predictions
        )

        tuning_results.append({
            "Fold": fold,
            "Configuration": config_number,
            **params,
            **metrics
        })

    train_end += STEP_SIZE


tuning_df = pd.DataFrame(tuning_results)

tuning_summary = (
    tuning_df
    .groupby(
        ["Configuration", "n_estimators",
         "max_depth", "learning_rate"]
    )
    .agg(
        Mean_MAE=("MAE", "mean"),
        Mean_RMSE=("RMSE", "mean"),
        Mean_MAPE=("MAPE", "mean"),
        MAE_Std=("MAE", "std")
    )
    .reset_index()
    .sort_values(
        ["Mean_MAE", "Mean_RMSE"]
    )
)

best_row = tuning_summary.iloc[0]

best_params = {
    "n_estimators": int(best_row["n_estimators"]),
    "max_depth": int(best_row["max_depth"]),
    "learning_rate": float(best_row["learning_rate"])
}

print("\n========== DEVELOPMENT TUNING SUMMARY ==========")

print(
    tuning_summary.round(2).to_string(index=False)
)

print("\nSelected XGBoost configuration:")
print(json.dumps(best_params, indent=4))


# Save tuning results.
tuning_df.to_csv(
    RESULTS_DIR / "independent_holdout_tuning_folds.csv",
    index=False
)

tuning_summary.to_csv(
    RESULTS_DIR / "independent_holdout_tuning_summary.csv",
    index=False
)

with open(
    RESULTS_DIR / "independent_holdout_best_config.json",
    "w"
) as file:
    json.dump(best_params, file, indent=4)


# --------------------------------------------------
# PART 2: EVALUATE ON UNTOUCHED HOLDOUT
# --------------------------------------------------

print("\n========== PART 2: INDEPENDENT HOLDOUT EVALUATION ==========")

# Begin with the entire development period.
current_history = list(development_prices)
current_dates = list(development_dates)

holdout_predictions = []
block_results = []

block_number = 0

for start in range(0, len(holdout_prices), VALIDATION_SIZE):

    end = min(
        start + VALIDATION_SIZE,
        len(holdout_prices)
    )

    actual_block = holdout_prices[start:end]
    date_block = holdout_dates[start:end]

    steps = len(actual_block)

    block_number += 1

    print(
        f"\nHoldout block {block_number} | "
        f"{date_block[0].date()} to {date_block[-1].date()}"
    )

    # Use only observations available before this block.
    history_dates = current_dates

    xgb_predictions = forecast_xgboost(
        np.asarray(current_history),
        date_block,
        best_params
    )

    sarimax_predictions = forecast_sarimax(
        current_history,
        steps
    )

    naive_predictions = forecast_naive(
        current_history,
        steps
    )

    model_predictions = {
        "Tuned_XGBoost": xgb_predictions,
        "SARIMAX": sarimax_predictions,
        "Naive": naive_predictions
    }

    for model_name, predictions in model_predictions.items():

        metrics = calculate_metrics(
            actual_block,
            predictions
        )

        block_results.append({
            "Block": block_number,
            "Model": model_name,
            "Start_Date": date_block[0],
            "End_Date": date_block[-1],
            "Observations": steps,
            **metrics
        })

        print(
            f"{model_name:15} | "
            f"MAE: {metrics['MAE']:8.2f} | "
            f"RMSE: {metrics['RMSE']:8.2f} | "
            f"MAPE: {metrics['MAPE']:7.2f}%"
        )

        for i in range(steps):
            holdout_predictions.append({
                "Date": date_block[i],
                "Block": block_number,
                "Model": model_name,
                "Actual": actual_block[i],
                "Predicted": predictions[i],
                "Absolute_Error": abs(
                    actual_block[i] - predictions[i]
                )
            })

    # Only after completing this block do we reveal actual prices
    # to the next block's model training.
    current_history.extend(actual_block.tolist())
    current_dates.extend(date_block)


# --------------------------------------------------
# PART 3: FINAL AGGREGATED RESULTS
# --------------------------------------------------

block_df = pd.DataFrame(block_results)
predictions_df = pd.DataFrame(holdout_predictions)

# Aggregate errors across every holdout observation.
overall_results = []

for model_name, group in predictions_df.groupby("Model"):

    metrics = calculate_metrics(
        group["Actual"].to_numpy(),
        group["Predicted"].to_numpy()
    )

    overall_results.append({
        "Model": model_name,
        **metrics
    })

summary_df = pd.DataFrame(overall_results)

summary_df = summary_df.sort_values(
    ["MAE", "RMSE"]
).reset_index(drop=True)

summary_df.insert(
    0,
    "Rank",
    range(1, len(summary_df) + 1)
)

print("\n========== INDEPENDENT HOLDOUT RESULTS ==========")

print(
    summary_df.round(2).to_string(index=False)
)

print("\n========== BLOCK-LEVEL RESULTS ==========")

print(
    block_df.round(2).to_string(index=False)
)


# --------------------------------------------------
# SAVE ALL RESULTS
# --------------------------------------------------

block_df.to_csv(
    RESULTS_DIR / "independent_holdout_block_results.csv",
    index=False
)

predictions_df.to_csv(
    RESULTS_DIR / "independent_holdout_predictions.csv",
    index=False
)

summary_df.to_csv(
    RESULTS_DIR / "independent_holdout_summary.csv",
    index=False
)

print("\n========== SAVED FILES ==========")

print(RESULTS_DIR / "independent_holdout_tuning_folds.csv")
print(RESULTS_DIR / "independent_holdout_tuning_summary.csv")
print(RESULTS_DIR / "independent_holdout_best_config.json")
print(RESULTS_DIR / "independent_holdout_block_results.csv")
print(RESULTS_DIR / "independent_holdout_predictions.csv")
print(RESULTS_DIR / "independent_holdout_summary.csv")

print("\nIndependent holdout evaluation completed successfully.")
