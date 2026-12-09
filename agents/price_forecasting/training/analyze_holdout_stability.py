
from pathlib import Path

import numpy as np
import pandas as pd

try:
    from scipy.stats import wilcoxon, binomtest
except ImportError:
    raise ImportError(
        "SciPy is required. Install it using: pip install scipy"
    )


# ---------------------------------------------------------
# PATHS AND SETTINGS
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

RESULTS_DIR = BASE_DIR / "results"

INPUT_FILE = RESULTS_DIR / "independent_holdout_block_results.csv"

OUTPUT_BLOCKS = RESULTS_DIR / "holdout_stability_analysis.csv"
OUTPUT_SUMMARY = RESULTS_DIR / "holdout_stability_summary.csv"
OUTPUT_TESTS = RESULTS_DIR / "holdout_statistical_tests.csv"

MODELS = ["Naive", "Tuned_XGBoost", "SARIMAX"]

METRICS = ["MAE", "RMSE", "MAPE"]

BOOTSTRAP_ITERATIONS = 10000
RANDOM_SEED = 42


# ---------------------------------------------------------
# LOAD RESULTS
# ---------------------------------------------------------

print("\n========== LOADING HOLDOUT RESULTS ==========")

if not INPUT_FILE.exists():
    raise FileNotFoundError(f"File not found: {INPUT_FILE}")

df = pd.read_csv(INPUT_FILE)

required_columns = {
    "Block",
    "Model",
    "Observations",
    "MAE",
    "RMSE",
    "MAPE"
}

missing_columns = required_columns - set(df.columns)

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

print("Rows:", len(df))
print("Blocks:", df["Block"].nunique())
print("Models:", sorted(df["Model"].unique()))


# ---------------------------------------------------------
# PREPARE DATA
# ---------------------------------------------------------

df["Block"] = pd.to_numeric(df["Block"])
df["Observations"] = pd.to_numeric(df["Observations"])

for metric in METRICS:
    df[metric] = pd.to_numeric(df[metric], errors="coerce")

if df.duplicated(["Block", "Model"]).any():
    raise ValueError("Duplicate Block-Model combinations found.")

for model in MODELS:
    if model not in df["Model"].unique():
        raise ValueError(f"Missing model: {model}")

observations = (
    df.groupby("Block")["Observations"]
    .first()
    .sort_index()
)

# One row per block, one column per model.
wide = {}

for metric in METRICS:
    wide[metric] = df.pivot(
        index="Block",
        columns="Model",
        values=metric
    ).sort_index()

    if wide[metric][MODELS].isna().any().any():
        raise ValueError(
            f"Missing {metric} results for one or more models."
        )


# ---------------------------------------------------------
# PART 1: BLOCK-WISE WINNERS
# ---------------------------------------------------------

print("\n========== PART 1: BLOCK-WISE WINNERS ==========")

block_analysis = pd.DataFrame(index=observations.index)

block_analysis["Observations"] = observations

for metric in METRICS:

    metric_data = wide[metric][MODELS]

    block_analysis[f"Best_{metric}_Model"] = (
        metric_data.idxmin(axis=1)
    )

    for model in MODELS:
        block_analysis[f"{model}_{metric}"] = (
            metric_data[model]
        )

    print(f"\n{metric} winners:")

    print(
        block_analysis[f"Best_{metric}_Model"]
        .value_counts()
        .reindex(MODELS, fill_value=0)
    )


# ---------------------------------------------------------
# PART 2: XGBOOST VS NAIVE
# ---------------------------------------------------------

print("\n========== PART 2: XGBOOST VS NAIVE ==========")

for metric in METRICS:

    xgb_values = wide[metric]["Tuned_XGBoost"]
    naive_values = wide[metric]["Naive"]

    # Negative difference means XGBoost is better.
    difference = xgb_values - naive_values

    block_analysis[
        f"XGBoost_minus_Naive_{metric}"
    ] = difference

    better = int((difference < 0).sum())
    worse = int((difference > 0).sum())
    ties = int((difference == 0).sum())

    print(f"\n{metric}")
    print("XGBoost better:", better)
    print("Naive better:", worse)
    print("Ties:", ties)

    print(
        "Mean block difference:",
        round(difference.mean(), 2)
    )

    print(
        "Median block difference:",
        round(difference.median(), 2)
    )

    weighted_difference = np.average(
        difference.to_numpy(),
        weights=observations.loc[difference.index].to_numpy()
    )

    print(
        "Observation-weighted block difference:",
        round(weighted_difference, 2)
    )


# ---------------------------------------------------------
# PART 3: MODEL SUMMARY
# ---------------------------------------------------------

print("\n========== PART 3: MODEL SUMMARY ==========")

summary_rows = []

for model in MODELS:

    row = {"Model": model}

    for metric in METRICS:

        values = wide[metric][model]

        row[f"Mean_Block_{metric}"] = values.mean()
        row[f"Median_Block_{metric}"] = values.median()
        row[f"Std_Block_{metric}"] = values.std()

        row[f"Observation_Weighted_{metric}"] = np.average(
            values.to_numpy(),
            weights=observations.loc[values.index].to_numpy()
        )

        row[f"Block_Wins_{metric}"] = int(
            (block_analysis[f"Best_{metric}_Model"] == model).sum()
        )

    summary_rows.append(row)

summary = pd.DataFrame(summary_rows)

print(
    summary.round(2).to_string(index=False)
)


# ---------------------------------------------------------
# PART 4: PAIRED STATISTICAL COMPARISON
# ---------------------------------------------------------

print("\n========== PART 4: PAIRED STATISTICAL TESTS ==========")

test_rows = []

rng = np.random.default_rng(RANDOM_SEED)

for metric in METRICS:

    xgb_values = wide[metric]["Tuned_XGBoost"].to_numpy()
    naive_values = wide[metric]["Naive"].to_numpy()

    differences = xgb_values - naive_values

    # Wilcoxon signed-rank test.
    if np.allclose(differences, 0):
        wilcoxon_stat = 0.0
        wilcoxon_p = 1.0
    else:
        result = wilcoxon(
            xgb_values,
            naive_values,
            alternative="two-sided"
        )

        wilcoxon_stat = result.statistic
        wilcoxon_p = result.pvalue

    # Sign test: compare the number of blocks won by each model.
    xgb_wins = int((differences < 0).sum())
    naive_wins = int((differences > 0).sum())

    non_ties = xgb_wins + naive_wins

    if non_ties > 0:
        sign_p = binomtest(
            xgb_wins,
            n=non_ties,
            p=0.5,
            alternative="two-sided"
        ).pvalue
    else:
        sign_p = 1.0

    # Bootstrap confidence interval for mean block difference.
    bootstrap_means = []

    for _ in range(BOOTSTRAP_ITERATIONS):

        sample = rng.choice(
            differences,
            size=len(differences),
            replace=True
        )

        bootstrap_means.append(sample.mean())

    lower_ci, upper_ci = np.percentile(
        bootstrap_means,
        [2.5, 97.5]
    )

    test_rows.append({
        "Metric": metric,
        "XGBoost_Better_Blocks": xgb_wins,
        "Naive_Better_Blocks": naive_wins,
        "Mean_Difference_XGB_minus_Naive": differences.mean(),
        "Median_Difference": np.median(differences),
        "Bootstrap_95CI_Lower": lower_ci,
        "Bootstrap_95CI_Upper": upper_ci,
        "Wilcoxon_Statistic": wilcoxon_stat,
        "Wilcoxon_P_Value": wilcoxon_p,
        "Sign_Test_P_Value": sign_p
    })

    print(f"\n{metric}")
    print("Wilcoxon p-value:", round(wilcoxon_p, 5))
    print("Sign-test p-value:", round(sign_p, 5))
    print(
        "95% bootstrap CI:",
        (round(lower_ci, 2), round(upper_ci, 2))
    )


# ---------------------------------------------------------
# PART 5: SAVE RESULTS
# ---------------------------------------------------------

block_analysis = block_analysis.reset_index()

summary = summary.sort_values(
    by="Observation_Weighted_MAE"
)

tests = pd.DataFrame(test_rows)

block_analysis.to_csv(OUTPUT_BLOCKS, index=False)
summary.to_csv(OUTPUT_SUMMARY, index=False)
tests.to_csv(OUTPUT_TESTS, index=False)


# ---------------------------------------------------------
# FINAL INTERPRETATION
# ---------------------------------------------------------

print("\n========== FINAL INTERPRETATION ==========")

mae_test = tests[tests["Metric"] == "MAE"].iloc[0]

print(
    "XGBoost better MAE blocks:",
    int(mae_test["XGBoost_Better_Blocks"])
)

print(
    "Naive better MAE blocks:",
    int(mae_test["Naive_Better_Blocks"])
)

print(
    "Mean block MAE difference:",
    round(
        mae_test["Mean_Difference_XGB_minus_Naive"],
        2
    )
)

print(
    "95% bootstrap interval:",
    (
        round(mae_test["Bootstrap_95CI_Lower"], 2),
        round(mae_test["Bootstrap_95CI_Upper"], 2)
    )
)

print(
    "Wilcoxon p-value:",
    round(mae_test["Wilcoxon_P_Value"], 5)
)

print("\n========== SAVED FILES ==========")
print(OUTPUT_BLOCKS)
print(OUTPUT_SUMMARY)
print(OUTPUT_TESTS)

print("\nHoldout stability analysis completed.")
