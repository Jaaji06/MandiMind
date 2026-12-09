
from pathlib import Path
import json
import re
import warnings

import joblib
import numpy as np
import pandas as pd
import argparse

from xgboost import XGBRegressor

warnings.filterwarnings("ignore")

def format_date(value):
    return pd.Timestamp(value).strftime("%Y-%m-%d")


# =========================================================
# CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

MASTER_FILE = (
    BASE_DIR.parent.parent
    / "market_intelligence"
    / "data"
    / "combined_mandi_master.csv"
)

RESULTS_DIR = BASE_DIR / "results" / "multi_series"
MODELS_DIR = BASE_DIR / "models" / "multi_series"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

MIN_OBSERVATIONS = 300
MIN_SPAN_DAYS = 365


CV_FOLDS = 3
VALIDATION_SIZE = 30
HOLDOUT_RATIO = 0.20

FEATURE_START = 14

XGB_PARAMS = {
    "n_estimators": 300,
    "max_depth": 2,
    "learning_rate": 0.05,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "objective": "reg:squarederror",
    "random_state": 42,
    "n_jobs": -1,
    "verbosity": 0
}


# =========================================================
# UTILITY FUNCTIONS
# =========================================================

def canonicalize_market(name):

    name = str(name).strip()

    name = re.sub(
        r"\s+APMC\s*$",
        "",
        name,
        flags=re.IGNORECASE
    )

    return name.strip()


def safe_name(value):

    value = str(value).strip().lower()

    value = re.sub(
        r"[^a-z0-9]+",
        "_",
        value
    )

    return value.strip("_")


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

    return {
        "MAE": float(mae),
        "RMSE": float(rmse),
        "MAPE": float(mape)
    }


# =========================================================
# DATA LOADING AND CLEANING
# =========================================================

def load_master_data():

    print("\n========== LOADING MASTER DATA ==========")

    if not MASTER_FILE.exists():
        raise FileNotFoundError(
            f"Master dataset not found: {MASTER_FILE}"
        )

    df = pd.read_csv(MASTER_FILE)

    df.columns = [
        str(column).strip().lower()
        for column in df.columns
    ]

    required = [
        "commodity",
        "market",
        "arrival_date",
        "modal_price"
    ]

    missing = [
        column
        for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns: {missing}"
        )

    df["commodity"] = (
        df["commodity"]
        .astype(str)
        .str.strip()
    )

    df["market"] = (
        df["market"]
        .apply(canonicalize_market)
    )

    df["arrival_date"] = pd.to_datetime(
        df["arrival_date"],
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    df["modal_price"] = pd.to_numeric(
        df["modal_price"],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            "commodity",
            "market",
            "arrival_date",
            "modal_price"
        ]
    )

    df = df[
        (df["modal_price"] > 0) &
        (df["arrival_date"] <= pd.Timestamp.today().normalize())
    ]

    # Do not overwrite the original master dataset.
    # Aggregate duplicate crop-market-date observations.
    df = (
        df.groupby(
            [
                "commodity",
                "market",
                "arrival_date"
            ],
            as_index=False
        )["modal_price"]
        .median()
    )

    df = df.sort_values(
        ["commodity", "market", "arrival_date"]
    )

    print("Cleaned observations:", len(df))
    print("Crops:", df["commodity"].nunique())
    print("Markets:", df["market"].nunique())

    return df


# =========================================================
# SERIES CATALOG
# =========================================================

def build_series_catalog(df):

    print("\n========== BUILDING SERIES CATALOG ==========")

    rows = []

    grouped = df.groupby(
        ["commodity", "market"]
    )

    for (commodity, market), group in grouped:

        group = group.sort_values("arrival_date")

        count = len(group)

        span_days = (
            group["arrival_date"].max() -
            group["arrival_date"].min()
        ).days

        rows.append({
            "Commodity": commodity,
            "Market": market,
            "Observations": count,
            "Start_Date": group["arrival_date"].min(),
            "End_Date": group["arrival_date"].max(),
            "Span_Days": span_days
        })

    catalog = pd.DataFrame(rows)

    catalog["Eligible"] = (
        (catalog["Observations"] >= MIN_OBSERVATIONS) &
        (catalog["Span_Days"] >= MIN_SPAN_DAYS)
    )

    catalog = catalog.sort_values(
        ["Commodity", "Observations"],
        ascending=[True, False]
    )

    catalog.to_csv(
        RESULTS_DIR / "all_series_catalog.csv",
        index=False
    )

    eligible = catalog[
        catalog["Eligible"]
    ].copy()

    selected = (
        eligible
        .sort_values(
            ["Commodity", "Observations"],
            ascending=[True, False]
        )
        .reset_index(drop=True)
    )

    selected.to_csv(
        RESULTS_DIR / "selected_series_catalog.csv",
        index=False
    )

    print("Total crop-market combinations:", len(catalog))
    print("Eligible combinations:", len(eligible))
    print("Selected combinations:", len(selected))

    print("\nSelected series:")
    print(
        selected[
            [
                "Commodity",
                "Market",
                "Observations",
                "Span_Days"
            ]
        ].to_string(index=False)
    )

    return selected


# =========================================================
# FEATURE ENGINEERING
# =========================================================

def create_features(history, target_date):

    history = np.asarray(
        history,
        dtype=float
    )

    if len(history) < FEATURE_START:
        raise ValueError(
            "Insufficient history for feature generation."
        )

    features = {}

    for lag in [1, 2, 3, 7, 14]:

        features[f"lag_{lag}"] = history[-lag]

    features["rolling_mean_7"] = np.mean(
        history[-7:]
    )

    features["rolling_mean_14"] = np.mean(
        history[-14:]
    )

    features["rolling_std_7"] = np.std(
        history[-7:],
        ddof=1
    )

    features["rolling_std_14"] = np.std(
        history[-14:],
        ddof=1
    )

    features["pct_change_1"] = (
        (history[-1] - history[-2]) /
        max(abs(history[-2]), 1e-8)
    ) * 100

    features["pct_change_7"] = (
        (history[-1] - history[-8]) /
        max(abs(history[-8]), 1e-8)
    ) * 100

    features["day_of_week"] = target_date.day_of_week
    features["month"] = target_date.month

    return features


def create_training_data(prices, dates):

    rows = []
    targets = []

    prices = np.asarray(prices, dtype=float)

    for index in range(FEATURE_START, len(prices)):

        history = prices[:index]

        target_date = pd.Timestamp(
            dates[index]
        )

        rows.append(
            create_features(
                history,
                target_date
            )
        )

        targets.append(
            prices[index]
        )

    X = pd.DataFrame(rows)
    y = np.asarray(targets)

    return X, y


# =========================================================
# XGBOOST MODEL
# =========================================================

def train_xgboost(prices, dates):

    X, y = create_training_data(
        prices,
        dates
    )

    model = XGBRegressor(
        **XGB_PARAMS
    )

    model.fit(X, y)

    return model


def recursive_forecast(model, history, future_dates):

    history = list(
        np.asarray(history, dtype=float)
    )

    predictions = []

    for target_date in future_dates:

        features = create_features(
            history,
            pd.Timestamp(target_date)
        )

        X = pd.DataFrame([features])

        prediction = float(
            model.predict(X)[0]
        )

        # Prices cannot be negative.
        prediction = max(0.0, prediction)

        predictions.append(prediction)

        history.append(prediction)

    return np.asarray(predictions)


# =========================================================
# DEVELOPMENT CROSS-VALIDATION
# =========================================================

def evaluate_development(prices, dates):

    n = len(prices)

    initial_train_size = (
        n - CV_FOLDS * VALIDATION_SIZE
    )

    if initial_train_size < 100:
        raise ValueError(
            "Not enough development observations for CV."
        )

    xgb_fold_mae = []
    naive_fold_mae = []

    print("\nDevelopment cross-validation:")

    for fold in range(CV_FOLDS):

        train_end = (
            initial_train_size +
            fold * VALIDATION_SIZE
        )

        val_end = min(
            train_end + VALIDATION_SIZE,
            n
        )

        train_prices = prices[:train_end]
        train_dates = dates[:train_end]

        actual = prices[train_end:val_end]

        future_dates = dates[train_end:val_end]

        model = train_xgboost(
            train_prices,
            train_dates
        )

        xgb_predictions = recursive_forecast(
            model,
            train_prices,
            future_dates
        )

        naive_predictions = np.full(
            len(actual),
            train_prices[-1]
        )

        xgb_mae = calculate_metrics(
            actual,
            xgb_predictions
        )["MAE"]

        naive_mae = calculate_metrics(
            actual,
            naive_predictions
        )["MAE"]

        xgb_fold_mae.append(xgb_mae)
        naive_fold_mae.append(naive_mae)

        print(
            f"Fold {fold + 1}/{CV_FOLDS} | "
            f"XGBoost MAE: {xgb_mae:.2f} | "
            f"Naive MAE: {naive_mae:.2f}"
        )

    mean_xgb = float(
        np.mean(xgb_fold_mae)
    )

    mean_naive = float(
        np.mean(naive_fold_mae)
    )

    selected_model = (
        "XGBoost"
        if mean_xgb < mean_naive
        else "Naive"
    )

    return {
        "XGBoost_Development_MAE": mean_xgb,
        "Naive_Development_MAE": mean_naive,
        "Selected_Model": selected_model
    }


# =========================================================
# INDEPENDENT HOLDOUT EVALUATION
# =========================================================

def evaluate_holdout(
    development_prices,
    development_dates,
    holdout_prices,
    holdout_dates
):

    history_prices = list(
        development_prices
    )

    history_dates = list(
        development_dates
    )

    xgb_predictions_all = []
    naive_predictions_all = []

    actual_all = []

    block_rows = []

    start = 0
    block_number = 1

    while start < len(holdout_prices):

        end = min(
            start + VALIDATION_SIZE,
            len(holdout_prices)
        )

        actual = holdout_prices[start:end]

        block_dates = holdout_dates[start:end]

        # XGBoost is refitted only using data
        # available before the current block.
        model = train_xgboost(
            np.asarray(history_prices),
            history_dates
        )

        xgb_predictions = recursive_forecast(
            model,
            history_prices,
            block_dates
        )

        naive_predictions = np.full(
            len(actual),
            history_prices[-1]
        )

        xgb_metrics = calculate_metrics(
            actual,
            xgb_predictions
        )

        naive_metrics = calculate_metrics(
            actual,
            naive_predictions
        )

        block_rows.append({
            "Block": block_number,
            "Start_Date": block_dates[0],
            "End_Date": block_dates[-1],
            "Observations": len(actual),
            "XGBoost_MAE": xgb_metrics["MAE"],
            "XGBoost_RMSE": xgb_metrics["RMSE"],
            "XGBoost_MAPE": xgb_metrics["MAPE"],
            "Naive_MAE": naive_metrics["MAE"],
            "Naive_RMSE": naive_metrics["RMSE"],
            "Naive_MAPE": naive_metrics["MAPE"]
        })

        xgb_predictions_all.extend(
            xgb_predictions
        )

        naive_predictions_all.extend(
            naive_predictions
        )

        actual_all.extend(actual)

        # Actual holdout observations become available
        # only after the current forecast block.
        history_prices.extend(
            actual.tolist()
        )

        history_dates.extend(
            list(block_dates)
        )

        print(
            f"Holdout block {block_number} | "
            f"{format_date(block_dates[0])} to "
            f"{format_date(block_dates[-1])}"
        )

        start = end
        block_number += 1

    xgb_metrics = calculate_metrics(
        actual_all,
        xgb_predictions_all
    )

    naive_metrics = calculate_metrics(
        actual_all,
        naive_predictions_all
    )

    return (
        xgb_metrics,
        naive_metrics,
        block_rows,
        np.asarray(actual_all),
        np.asarray(xgb_predictions_all),
        np.asarray(naive_predictions_all)
    )


# =========================================================
# PROCESS ONE CROP-MANDI SERIES
# =========================================================

def process_series(
    commodity,
    market,
    group
):

    group = group.sort_values(
        "arrival_date"
    ).reset_index(drop=True)

    prices = group["modal_price"].to_numpy(
        dtype=float
    )

    dates = pd.to_datetime(
        group["arrival_date"]
    ).to_numpy()

    n = len(prices)

    split = int(
        n * (1 - HOLDOUT_RATIO)
    )

    development_prices = prices[:split]
    development_dates = dates[:split]

    holdout_prices = prices[split:]
    holdout_dates = dates[split:]

    if len(development_prices) < (
        FEATURE_START + CV_FOLDS * VALIDATION_SIZE + 100
    ):
        return None, None, None

    print("\n" + "=" * 60)
    print(f"CROP: {commodity} | MARKET: {market}")
    print("Observations:", n)
    print(
        "Development:",
        pd.Timestamp(format_date(development_dates[0])),
        "to",
        pd.Timestamp(format_date(development_dates[-1]))
    )
    print(
        "Holdout:",
        pd.Timestamp(format_date(holdout_dates[0])),
        "to",
        pd.Timestamp(format_date(holdout_dates[-1]))
    )

    # Development-only model selection.
    development_result = evaluate_development(
        development_prices,
        development_dates
    )

    selected_model = development_result[
        "Selected_Model"
    ]

    # Independent holdout comparison.
    (
        xgb_metrics,
        naive_metrics,
        block_rows,
        actual,
        xgb_predictions,
        naive_predictions
    ) = evaluate_holdout(
        development_prices,
        development_dates,
        holdout_prices,
        holdout_dates
    )

    # Save individual holdout block results.
    for row in block_rows:
        row["Commodity"] = commodity
        row["Market"] = market

    # Save holdout predictions.
    prediction_rows = []

    for index in range(len(actual)):

        prediction_rows.append({
            "Commodity": commodity,
            "Market": market,
            "Arrival_Date": pd.Timestamp(
                holdout_dates[index]
            ),
            "Actual_Price": actual[index],
            "XGBoost_Prediction": xgb_predictions[index],
            "Naive_Prediction": naive_predictions[index]
        })

    # Train final production model on all available data.
    final_model = train_xgboost(
        prices,
        dates
    )

    slug = (
        safe_name(commodity) +
        "__" +
        safe_name(market)
    )

    model_path = MODELS_DIR / f"{slug}.joblib"

    joblib.dump(
        final_model,
        model_path
    )

    # Save model selection and metadata.
    metadata = {
        "commodity": commodity,
        "market": market,
        "observations": n,
        "start_date": str(
            pd.Timestamp(format_date(dates[0]))
        ),
        "end_date": str(
            pd.Timestamp(format_date(dates[-1]))
        ),
        "selected_model": selected_model,
        "development_cv": development_result,
        "holdout_xgboost": xgb_metrics,
        "holdout_naive": naive_metrics,
        "xgboost_parameters": XGB_PARAMS,
        "feature_names": list(
            create_features(
                prices,
                pd.Timestamp(dates[-1])
            ).keys()
        ),
        "model_file": str(model_path)
    }

    metadata_path = (
        MODELS_DIR / f"{slug}_metadata.json"
    )

    with open(
        metadata_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            indent=4
        )

    summary_row = {
        "Commodity": commodity,
        "Market": market,
        "Observations": n,
        "Development_Observations": len(development_prices),
        "Holdout_Observations": len(holdout_prices),
        **development_result,
        "Holdout_XGBoost_MAE": xgb_metrics["MAE"],
        "Holdout_XGBoost_RMSE": xgb_metrics["RMSE"],
        "Holdout_XGBoost_MAPE": xgb_metrics["MAPE"],
        "Holdout_Naive_MAE": naive_metrics["MAE"],
        "Holdout_Naive_RMSE": naive_metrics["RMSE"],
        "Holdout_Naive_MAPE": naive_metrics["MAPE"],
        "Model_File": str(model_path)
    }

    return (
        summary_row,
        block_rows,
        prediction_rows
    )


# =========================================================
# MAIN EXECUTION
# =========================================================


def main():

    parser = argparse.ArgumentParser(
        description="Train selected MandiMind crop-market forecasting models."
    )

    parser.add_argument(
        "--commodity",
        type=str,
        help="Exact commodity name"
    )

    parser.add_argument(
        "--market",
        type=str,
        help="Exact market name"
    )

    args = parser.parse_args()

    # Require both filters together, or neither.
    if bool(args.commodity) != bool(args.market):
        parser.error(
            "Provide both --commodity and --market."
        )

    df = load_master_data()

    selected = build_series_catalog(df)

    # Filter to one exact crop-market series when requested.
    if args.commodity and args.market:

        selected = selected[
            selected["Commodity"].str.casefold()
            == args.commodity.casefold()
        ]

        selected = selected[
            selected["Market"].str.casefold()
            == args.market.casefold()
        ]

        if selected.empty:
            print(
                "ERROR: No selected series found for:",
                args.commodity,
                args.market
            )
            return

    targeted = bool(args.commodity and args.market)

    print("\n========== STARTING MULTI-SERIES TRAINING ==========")

    if targeted:
        print("TARGETED TRAINING:")
        print("Commodity:", args.commodity)
        print("Market:", args.market)

    all_summaries = []
    all_blocks = []
    all_predictions = []

    for _, row in selected.iterrows():

        commodity = row["Commodity"]
        market = row["Market"]

        group = df[
            (df["commodity"] == commodity) &
            (df["market"] == market)
        ].copy()

        try:

            summary, blocks, predictions = process_series(
                commodity,
                market,
                group
            )

            if summary is None:
                print(
                    "SKIPPED:",
                    commodity,
                    market,
                    "- insufficient development data"
                )
                continue

            all_summaries.append(summary)
            all_blocks.extend(blocks)
            all_predictions.extend(predictions)

            print("\nSERIES COMPLETED")
            print("Selected model:", summary["Selected_Model"])
            print(
                "XGBoost holdout MAE:",
                round(summary["Holdout_XGBoost_MAE"], 2)
            )
            print(
                "Naive holdout MAE:",
                round(summary["Holdout_Naive_MAE"], 2)
            )

        except Exception as error:

            print(
                "\nERROR:",
                commodity,
                market,
                str(error)
            )

    if not all_summaries:
        print("\nNo models were successfully trained.")
        return

    # Preserve existing results for all other crop-market pairs.
    def save_merged_results(filename, new_rows):

        if not new_rows:
            return

        output_path = RESULTS_DIR / filename

        new_df = pd.DataFrame(new_rows)

        if output_path.exists():

            old_df = pd.read_csv(output_path)

            if (
                "Commodity" in old_df.columns and
                "Market" in old_df.columns
            ):

                # Remove previous results only for the series
                # being retrained.
                for _, trained in selected.iterrows():

                    old_df = old_df[
                        ~(
                            old_df["Commodity"].astype(str).str.casefold()
                            == str(trained["Commodity"]).casefold()
                        ) |
                        ~(
                            old_df["Market"].astype(str).str.casefold()
                            == str(trained["Market"]).casefold()
                        )
                    ]

                merged_df = pd.concat(
                    [old_df, new_df],
                    ignore_index=True
                )

            else:
                merged_df = new_df

        else:
            merged_df = new_df

        merged_df.to_csv(
            output_path,
            index=False
        )

        print("Updated results:", output_path)

    save_merged_results(
        "multi_series_model_summary.csv",
        all_summaries
    )

    save_merged_results(
        "multi_series_holdout_blocks.csv",
        all_blocks
    )

    save_merged_results(
        "multi_series_holdout_predictions.csv",
        all_predictions
    )

    print("\n========== TRAINING COMPLETE ==========")
    print("Successful series:", len(all_summaries))
    print("Models directory:", MODELS_DIR)
    print("Results directory:", RESULTS_DIR)


if __name__ == "__main__":
    main()
