
import json
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

warnings.filterwarnings("ignore")

# ============================================================
# 1. PATHS AND SETTINGS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[3]

DATA_PATH = (
    BASE_DIR
    / "agents"
    / "price_forecasting"
    / "eda_outputs"
    / "selected_crop_market_series.csv"
)

RESULTS_DIR = (
    BASE_DIR
    / "agents"
    / "price_forecasting"
    / "results"
)

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

INITIAL_TRAIN_RATIO = 0.60
VALIDATION_SIZE = 30
STEP_SIZE = 30

# ============================================================
# 2. HYPERPARAMETER CONFIGURATIONS
# ============================================================

# Nine carefully selected configurations.
# These cover different tree depths, estimator counts,
# and learning rates without an unnecessarily huge grid.

CONFIGURATIONS = [
    {
        "config": "Config_1",
        "n_estimators": 300,
        "max_depth": 3,
        "learning_rate": 0.05,
    },
    {
        "config": "Config_2",
        "n_estimators": 200,
        "max_depth": 2,
        "learning_rate": 0.05,
    },
    {
        "config": "Config_3",
        "n_estimators": 500,
        "max_depth": 2,
        "learning_rate": 0.05,
    },
    {
        "config": "Config_4",
        "n_estimators": 200,
        "max_depth": 3,
        "learning_rate": 0.05,
    },
    {
        "config": "Config_5",
        "n_estimators": 500,
        "max_depth": 3,
        "learning_rate": 0.05,
    },
    {
        "config": "Config_6",
        "n_estimators": 200,
        "max_depth": 4,
        "learning_rate": 0.05,
    },
    {
        "config": "Config_7",
        "n_estimators": 500,
        "max_depth": 4,
        "learning_rate": 0.05,
    },
    {
        "config": "Config_8",
        "n_estimators": 300,
        "max_depth": 3,
        "learning_rate": 0.03,
    },
    {
        "config": "Config_9",
        "n_estimators": 300,
        "max_depth": 3,
        "learning_rate": 0.10,
    },
]

FEATURE_SETS = [
    "BaseFeatures",
    "EnhancedFeatures",
]

# ============================================================
# 3. LOAD AND PREPARE DATA
# ============================================================

print("\n========== LOADING DATA ==========")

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

df = df.sort_values("arrival_date")

# Handle any duplicate dates consistently.
df = (
    df.groupby("arrival_date", as_index=False)["modal_price"]
    .median()
)

dates = df["arrival_date"].reset_index(drop=True)
prices = df["modal_price"].astype(float).reset_index(drop=True)

print("Total observations:", len(prices))
print("Start date:", dates.iloc[0].date())
print("End date:", dates.iloc[-1].date())

# ============================================================
# 4. FEATURE ENGINEERING
# ============================================================

def create_features(history, target_date, feature_set):
    """
    Create features using only prices available before
    the target date.
    """

    history = np.asarray(history, dtype=float)

    features = {
        "lag_1": history[-1],
        "lag_2": history[-2],
        "lag_3": history[-3],
        "lag_7": history[-7],
        "lag_14": history[-14],

        "rolling_mean_7": np.mean(history[-7:]),
        "rolling_mean_14": np.mean(history[-14:]),

        "rolling_std_7": np.std(
            history[-7:],
            ddof=1
        ),

        "day_of_week": target_date.dayofweek,
        "month": target_date.month,
    }

    if feature_set == "EnhancedFeatures":

        previous_1 = history[-2]
        previous_7 = history[-8]

        pct_change_1 = (
            (history[-1] - previous_1) / previous_1
            if previous_1 != 0
            else 0
        )

        pct_change_7 = (
            (history[-1] - previous_7) / previous_7
            if previous_7 != 0
            else 0
        )

        features.update({
            "rolling_std_14": np.std(
                history[-14:],
                ddof=1
            ),
            "pct_change_1": pct_change_1,
            "pct_change_7": pct_change_7,
        })

    return features


def create_training_data(
    train_prices,
    train_dates,
    feature_set
):
    """
    Build training rows using historical observations only.
    """

    X = []
    y = []

    for i in range(14, len(train_prices)):

        history = train_prices[:i]

        row = create_features(
            history,
            train_dates.iloc[i],
            feature_set
        )

        X.append(row)
        y.append(train_prices[i])

    return pd.DataFrame(X), np.asarray(y)


# ============================================================
# 5. MODEL TRAINING AND RECURSIVE FORECASTING
# ============================================================

def train_and_forecast(
    train_prices,
    train_dates,
    validation_dates,
    configuration,
    feature_set
):

    X_train, y_train = create_training_data(
        train_prices,
        train_dates,
        feature_set
    )

    model = XGBRegressor(
        n_estimators=configuration["n_estimators"],
        max_depth=configuration["max_depth"],
        learning_rate=configuration["learning_rate"],
        subsample=0.8,
        colsample_bytree=0.8,
        objective="reg:squarederror",
        random_state=42,
        n_jobs=-1,
        verbosity=0,
    )

    model.fit(X_train, y_train)

    # Begin with actual training prices.
    history = list(train_prices)

    predictions = []

    # Predict recursively: each prediction becomes
    # the historical input for the next prediction.
    for target_date in validation_dates:

        row = create_features(
            history,
            target_date,
            feature_set
        )

        X_next = pd.DataFrame(
            [row],
            columns=X_train.columns
        )

        prediction = float(
            model.predict(X_next)[0]
        )

        predictions.append(prediction)

        history.append(prediction)

    return predictions


# ============================================================
# 6. EVALUATION METRICS
# ============================================================

def calculate_metrics(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = actual - predicted

    mae = np.mean(np.abs(errors))

    rmse = np.sqrt(
        np.mean(errors ** 2)
    )

    mape = np.mean(
        np.abs(errors) /
        np.maximum(np.abs(actual), 1e-8)
    ) * 100

    return mae, rmse, mape


# ============================================================
# 7. EXPANDING-WINDOW CROSS-VALIDATION
# ============================================================

print("\n========== STARTING HYPERPARAMETER TUNING ==========")

initial_train_size = int(
    len(prices) * INITIAL_TRAIN_RATIO
)

fold_starts = list(
    range(
        initial_train_size,
        len(prices) - VALIDATION_SIZE + 1,
        STEP_SIZE
    )
)

total_experiments = (
    len(CONFIGURATIONS)
    * len(FEATURE_SETS)
)

total_fits = total_experiments * len(fold_starts)

print("Initial training observations:", initial_train_size)
print("Validation observations per fold:", VALIDATION_SIZE)
print("Number of folds:", len(fold_starts))
print("Configurations:", len(CONFIGURATIONS))
print("Feature sets:", len(FEATURE_SETS))
print("Total model fits:", total_fits)

all_results = []

experiment_number = 0

overall_start = time.time()

for feature_set in FEATURE_SETS:

    for configuration in CONFIGURATIONS:

        experiment_number += 1

        experiment_start = time.time()

        print("\n----------------------------------------")
        print(
            f"Experiment {experiment_number}/{total_experiments}"
        )
        print("Feature set:", feature_set)
        print("Configuration:", configuration["config"])
        print(
            "Parameters:",
            {
                k: v
                for k, v in configuration.items()
                if k != "config"
            }
        )
        print("----------------------------------------")

        for fold_number, start in enumerate(
            fold_starts,
            start=1
        ):

            end = start + VALIDATION_SIZE

            train_prices = prices.iloc[:start].to_numpy()
            train_dates = dates.iloc[:start]

            actual = prices.iloc[start:end].to_numpy()
            validation_dates = dates.iloc[start:end]

            predicted = train_and_forecast(
                train_prices,
                train_dates,
                validation_dates,
                configuration,
                feature_set
            )

            mae, rmse, mape = calculate_metrics(
                actual,
                predicted
            )

            all_results.append({
                "Feature_Set": feature_set,
                "Configuration": configuration["config"],
                "n_estimators": configuration["n_estimators"],
                "max_depth": configuration["max_depth"],
                "learning_rate": configuration["learning_rate"],
                "Fold": fold_number,
                "Train_Size": len(train_prices),
                "Validation_Size": len(actual),
                "Validation_Start": validation_dates.iloc[0].date(),
                "Validation_End": validation_dates.iloc[-1].date(),
                "MAE": mae,
                "RMSE": rmse,
                "MAPE": mape,
            })

            if fold_number % 5 == 0 or fold_number == len(fold_starts):
                print(
                    f"Fold {fold_number}/{len(fold_starts)} "
                    f"| MAE: {mae:.2f} "
                    f"| RMSE: {rmse:.2f} "
                    f"| MAPE: {mape:.2f}%"
                )

        elapsed = time.time() - experiment_start

        print(
            f"Experiment completed in {elapsed / 60:.2f} minutes."
        )


# ============================================================
# 8. SAVE DETAILED FOLD RESULTS
# ============================================================

results_df = pd.DataFrame(all_results)

fold_results_path = (
    RESULTS_DIR
    / "xgboost_tuning_fold_results.csv"
)

results_df.to_csv(
    fold_results_path,
    index=False
)

print("\nDetailed fold results saved.")


# ============================================================
# 9. CREATE CONFIGURATION SUMMARY
# ============================================================

summary = (
    results_df
    .groupby([
        "Feature_Set",
        "Configuration",
        "n_estimators",
        "max_depth",
        "learning_rate"
    ])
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

summary = summary.sort_values(
    ["Mean_MAE", "Mean_RMSE", "Mean_MAPE"]
).reset_index(drop=True)

summary.insert(
    0,
    "Rank",
    range(1, len(summary) + 1)
)

summary_path = (
    RESULTS_DIR
    / "xgboost_tuning_summary.csv"
)

summary.to_csv(
    summary_path,
    index=False
)


# ============================================================
# 10. COUNT FOLD WINS FOR EACH CONFIGURATION
# ============================================================

fold_wins = (
    results_df
    .groupby([
        "Feature_Set",
        "Configuration"
    ])
    .agg(
        MAE_Fold_Wins=(
            "MAE",
            lambda x: 0
        )
    )
    .reset_index()
)

# Calculate fold wins separately for each metric.
for metric in ["MAE", "RMSE", "MAPE"]:

    winners = (
        results_df
        .loc[
            results_df.groupby("Fold")[metric].idxmin(),
            ["Feature_Set", "Configuration"]
        ]
        .value_counts()
        .reset_index(name=f"{metric}_Fold_Wins")
    )

    fold_wins = fold_wins.drop(
        columns=[f"{metric}_Fold_Wins"],
        errors="ignore"
    ).merge(
        winners,
        on=["Feature_Set", "Configuration"],
        how="left"
    )

    fold_wins[f"{metric}_Fold_Wins"] = (
        fold_wins[f"{metric}_Fold_Wins"]
        .fillna(0)
        .astype(int)
    )

summary = summary.merge(
    fold_wins,
    on=["Feature_Set", "Configuration"],
    how="left"
)

summary.to_csv(
    summary_path,
    index=False
)


# ============================================================
# 11. SELECT THE BEST CONFIGURATION
# ============================================================

best_row = summary.iloc[0]

best_configuration = {
    "feature_set": best_row["Feature_Set"],
    "configuration": best_row["Configuration"],
    "n_estimators": int(best_row["n_estimators"]),
    "max_depth": int(best_row["max_depth"]),
    "learning_rate": float(best_row["learning_rate"]),
    "mean_mae": float(best_row["Mean_MAE"]),
    "mean_rmse": float(best_row["Mean_RMSE"]),
    "mean_mape": float(best_row["Mean_MAPE"]),
    "mae_fold_wins": int(best_row["MAE_Fold_Wins"]),
    "rmse_fold_wins": int(best_row["RMSE_Fold_Wins"]),
    "mape_fold_wins": int(best_row["MAPE_Fold_Wins"]),
}

best_path = (
    RESULTS_DIR
    / "best_xgboost_configuration.json"
)

with open(best_path, "w") as file:
    json.dump(
        best_configuration,
        file,
        indent=4
    )


# ============================================================
# 12. DISPLAY FINAL RESULTS
# ============================================================

total_elapsed = time.time() - overall_start

print("\n\n========== HYPERPARAMETER TUNING COMPLETE ==========")

print("\nTOP 10 CONFIGURATIONS:")

display_columns = [
    "Rank",
    "Feature_Set",
    "Configuration",
    "n_estimators",
    "max_depth",
    "learning_rate",
    "Mean_MAE",
    "Mean_RMSE",
    "Mean_MAPE",
    "MAE_Fold_Wins",
    "RMSE_Fold_Wins",
    "MAPE_Fold_Wins",
]

print(
    summary[display_columns]
    .head(10)
    .round(2)
    .to_string(index=False)
)

print("\n========== BEST CONFIGURATION ==========")

for key, value in best_configuration.items():
    print(f"{key}: {value}")

print("\n========== SAVED FILES ==========")

print(fold_results_path)
print(summary_path)
print(best_path)

print(
    f"\nTotal execution time: {total_elapsed / 60:.2f} minutes"
)
