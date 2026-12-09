
import os
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_PATH = os.path.join(
    BASE_DIR, "eda_outputs", "selected_crop_market_series.csv"
)

RESULT_DIR = os.path.join(BASE_DIR, "results")

predictions = pd.read_csv(
    os.path.join(RESULT_DIR, "test_predictions.csv")
)

series = pd.read_csv(DATA_PATH)

series["arrival_date"] = pd.to_datetime(series["arrival_date"])
series = series.sort_values("arrival_date").reset_index(drop=True)

split_index = int(len(series) * 0.80)

# Previous-observation baseline:
# predict the next price using the last observed price.
baseline = series["modal_price"].iloc[
    split_index - 1:-1
].to_numpy()

predictions["naive_prediction"] = baseline

def evaluate(actual, predicted):
    actual = np.asarray(actual)
    predicted = np.asarray(predicted)

    return {
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": np.sqrt(mean_squared_error(actual, predicted)),
        "MAPE": np.mean(
            np.abs((actual - predicted) / actual)
        ) * 100
    }

models = [
    "sarimax_prediction",
    "xgboost_prediction",
    "catboost_prediction",
    "naive_prediction"
]

# Overall comparison
results = []

for model in models:
    metrics = evaluate(
        predictions["actual_price"],
        predictions[model]
    )

    results.append({
        "Model": model,
        **metrics
    })

comparison = pd.DataFrame(results).sort_values("RMSE")

print("\n========== VALIDATION RESULTS ==========\n")
print(comparison.to_string(index=False))

comparison.to_csv(
    os.path.join(RESULT_DIR, "validation_comparison.csv"),
    index=False
)

# Monthly performance comparison
predictions["arrival_date"] = pd.to_datetime(
    predictions["arrival_date"]
)

predictions["month"] = (
    predictions["arrival_date"].dt.to_period("M").astype(str)
)

monthly_results = []

for month, group in predictions.groupby("month"):

    for model in models:

        metrics = evaluate(
            group["actual_price"],
            group[model]
        )

        monthly_results.append({
            "Month": month,
            "Model": model,
            **metrics
        })

monthly = pd.DataFrame(monthly_results)

monthly.to_csv(
    os.path.join(RESULT_DIR, "monthly_validation.csv"),
    index=False
)

# Find largest SARIMAX errors
predictions["sarimax_absolute_error"] = abs(
    predictions["actual_price"]
    - predictions["sarimax_prediction"]
)

largest_errors = predictions.nlargest(
    10, "sarimax_absolute_error"
)

largest_errors.to_csv(
    os.path.join(RESULT_DIR, "largest_sarimax_errors.csv"),
    index=False
)

print("\n========== LARGEST SARIMAX ERRORS ==========\n")

print(
    largest_errors[
        [
            "arrival_date",
            "actual_price",
            "sarimax_prediction",
            "sarimax_absolute_error"
        ]
    ].to_string(index=False)
)

print("\nValidation completed.")
print("Files saved:")
print("- validation_comparison.csv")
print("- monthly_validation.csv")
print("- largest_sarimax_errors.csv")
