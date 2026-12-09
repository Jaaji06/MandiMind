
import os
import numpy as np
import pandas as pd

from xgboost import XGBRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


# ============================================================
# CONFIGURATION
# ============================================================

DATA_PATH = (
    "agents/price_forecasting/eda_outputs/"
    "selected_crop_market_series.csv"
)

OUTPUT_DIR = "agents/price_forecasting/results"

INITIAL_TRAIN_RATIO = 0.60
VALIDATION_SIZE = 30
STEP_SIZE = 30

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ============================================================
# LOAD AND PREPARE DATA
# ============================================================

df = pd.read_csv(DATA_PATH)

df["arrival_date"] = pd.to_datetime(
    df["arrival_date"], errors="coerce"
)

df["modal_price"] = pd.to_numeric(
    df["modal_price"], errors="coerce"
)

df = (
    df.dropna(subset=["arrival_date", "modal_price"])
    .sort_values("arrival_date")
    .reset_index(drop=True)
)

df = df[df["modal_price"] > 0].reset_index(drop=True)

dates = df["arrival_date"]
prices = df["modal_price"].to_numpy(dtype=float)

print("\nDATASET INFORMATION")
print("Observations:", len(df))
print("Date range:", dates.min(), "to", dates.max())


# ============================================================
# FEATURE DEFINITIONS
# ============================================================

BASE_FEATURES = [
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_std_7",
    "day_of_week",
    "month"
]

ENHANCED_FEATURES = BASE_FEATURES + [
    "rolling_std_14",
    "pct_change_1",
    "pct_change_7"
]


# ============================================================
# FEATURE GENERATION
# ============================================================

def create_features(history, target_date):

    history = np.asarray(history, dtype=float)

    if len(history) < 14:
        raise ValueError("At least 14 historical prices required.")

    row = {
        "lag_1": history[-1],
        "lag_2": history[-2],
        "lag_3": history[-3],
        "lag_7": history[-7],
        "lag_14": history[-14],

        "rolling_mean_7": np.mean(history[-7:]),
        "rolling_mean_14": np.mean(history[-14:]),

        "rolling_std_7": np.std(history[-7:], ddof=1),

        "day_of_week": target_date.day_of_week,
        "month": target_date.month
    }

    # Additional volatility and price movement features
    row["rolling_std_14"] = np.std(
        history[-14:], ddof=1
    )

    row["pct_change_1"] = (
        (history[-1] - history[-2]) /
        history[-2] * 100
    )

    row["pct_change_7"] = (
        (history[-1] - history[-8]) /
        history[-8] * 100
    )

    return row


# ============================================================
# MODEL CONFIGURATION
# ============================================================

def build_model():

    return XGBRegressor(
        n_estimators=300,
        max_depth=3,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        objective="reg:squarederror",
        random_state=42,
        n_jobs=-1,
        verbosity=0
    )


# ============================================================
# RECURSIVE FORECASTING
# ============================================================

def recursive_forecast(model, history, future_dates, feature_names):

    history = list(history)
    predictions = []

    for target_date in future_dates:

        row = create_features(history, target_date)

        X = pd.DataFrame(
            [row],
            columns=feature_names
        )

        prediction = float(model.predict(X)[0])

        predictions.append(prediction)

        # Use the predicted price for the next observation.
        history.append(prediction)

    return np.array(predictions)


# ============================================================
# EXPANDING WINDOW CROSS-VALIDATION
# ============================================================

initial_train_size = int(
    len(prices) * INITIAL_TRAIN_RATIO
)

results = []
prediction_records = []

fold = 1

for start in range(
    initial_train_size,
    len(prices) - VALIDATION_SIZE + 1,
    STEP_SIZE
):

    end = start + VALIDATION_SIZE

    train_dates = dates.iloc[:start]
    test_dates = dates.iloc[start:end]

    train_prices = prices[:start]
    actual_prices = prices[start:end]

    print(f"\n========== FOLD {fold} ==========")
    print(
        "Training observations:", len(train_prices),
        "| Validation observations:", len(actual_prices)
    )
    print(
        "Validation dates:",
        test_dates.iloc[0].date(),
        "to",
        test_dates.iloc[-1].date()
    )

    # Generate training features using only past observations.
    X_train_base = []
    X_train_enhanced = []
    y_train = []

    for i in range(14, start):

        row = create_features(
            prices[:i],
            dates.iloc[i]
        )

        X_train_base.append(
            {key: row[key] for key in BASE_FEATURES}
        )

        X_train_enhanced.append(
            {key: row[key] for key in ENHANCED_FEATURES}
        )

        y_train.append(prices[i])

    X_train_base = pd.DataFrame(
        X_train_base, columns=BASE_FEATURES
    )

    X_train_enhanced = pd.DataFrame(
        X_train_enhanced, columns=ENHANCED_FEATURES
    )

    y_train = np.array(y_train)

    # Train baseline-feature XGBoost.
    base_model = build_model()
    base_model.fit(X_train_base, y_train)

    # Train enhanced-feature XGBoost.
    enhanced_model = build_model()
    enhanced_model.fit(X_train_enhanced, y_train)

    # Forecast recursively over the same validation dates.
    base_predictions = recursive_forecast(
        base_model,
        train_prices,
        test_dates,
        BASE_FEATURES
    )

    enhanced_predictions = recursive_forecast(
        enhanced_model,
        train_prices,
        test_dates,
        ENHANCED_FEATURES
    )

    # Evaluate both models.
    predictions_by_model = {
        "XGBoost_BaseFeatures": base_predictions,
        "XGBoost_EnhancedFeatures": enhanced_predictions
    }

    for model_name, predictions in predictions_by_model.items():

        mae = mean_absolute_error(
            actual_prices, predictions
        )

        rmse = np.sqrt(
            mean_squared_error(actual_prices, predictions)
        )

        mape = np.mean(
            np.abs(
                (actual_prices - predictions) / actual_prices
            )
        ) * 100

        results.append({
            "Fold": fold,
            "Model": model_name,
            "MAE": mae,
            "RMSE": rmse,
            "MAPE": mape
        })

        for j in range(VALIDATION_SIZE):

            prediction_records.append({
                "Fold": fold,
                "Model": model_name,
                "Arrival_Date": test_dates.iloc[j],
                "Actual_Price": actual_prices[j],
                "Predicted_Price": predictions[j]
            })

        print(
            f"{model_name}: "
            f"MAE={mae:.2f}, "
            f"RMSE={rmse:.2f}, "
            f"MAPE={mape:.2f}%"
        )

    fold += 1


# ============================================================
# SAVE RESULTS
# ============================================================

results_df = pd.DataFrame(results)

summary_df = (
    results_df.groupby("Model")[["MAE", "RMSE", "MAPE"]]
    .agg(["mean", "std", "median"])
    .round(2)
)

results_path = os.path.join(
    OUTPUT_DIR, "feature_experiment_results.csv"
)

summary_path = os.path.join(
    OUTPUT_DIR, "feature_experiment_summary.csv"
)

predictions_path = os.path.join(
    OUTPUT_DIR, "feature_experiment_predictions.csv"
)

results_df.to_csv(results_path, index=False)
summary_df.to_csv(summary_path)

pd.DataFrame(prediction_records).to_csv(
    predictions_path, index=False
)


# ============================================================
# FINAL REPORT
# ============================================================

print("\n\n========================================")
print("FEATURE EXPERIMENT SUMMARY")
print("========================================")

print(summary_df)

print("\nFOLDS WON BY MAE")

print(
    results_df.loc[
        results_df.groupby("Fold")["MAE"].idxmin(),
        "Model"
    ].value_counts()
)

print("\nFiles saved:")
print(results_path)
print(summary_path)
print(predictions_path)

print("\nFEATURE EXPERIMENT COMPLETED SUCCESSFULLY!")
