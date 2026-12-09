
import json
from pathlib import Path

import pandas as pd


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BASE_DIR / "models" / "multi_series"
RESULTS_DIR = BASE_DIR / "results" / "multi_series"

OUTPUT_FILE = RESULTS_DIR / "forecasting_artifact_audit.csv"


# ============================================================
# HELPERS
# ============================================================

def normalise_key(value):
    return "".join(
        character.lower()
        for character in str(value)
        if character.isalnum()
    )


def get_value(data, possible_names):
    """Find a metadata value using alternative key names."""

    if not isinstance(data, dict):
        return None

    normalised = {
        normalise_key(key): value
        for key, value in data.items()
    }

    for name in possible_names:
        key = normalise_key(name)

        if key in normalised:
            return normalised[key]

    return None


# ============================================================
# AUDIT
# ============================================================

def audit_artifacts():

    print("\n============================================")
    print(" MANDIMIND FORECASTING ARTIFACT VALIDATION")
    print("============================================")

    if not MODEL_DIR.exists():
        raise FileNotFoundError(
            f"Model directory not found: {MODEL_DIR}"
        )

    metadata_files = sorted(
        MODEL_DIR.glob("*_metadata.json")
    )

    print("\nMetadata files found:", len(metadata_files))

    if not metadata_files:
        raise FileNotFoundError(
            "No model metadata JSON files were found."
        )

    results = []

    for metadata_file in metadata_files:

        model_stem = metadata_file.name.replace(
            "_metadata.json", ""
        )

        model_file = MODEL_DIR / f"{model_stem}.joblib"

        row = {
            "metadata_file": metadata_file.name,
            "model_file": model_file.name,
            "commodity": None,
            "market": None,
            "selected_model": None,
            "metadata_readable": False,
            "metadata_complete": False,
            "model_artifact_exists": None,
            "status": "UNKNOWN",
            "issues": "",
        }

        issues = []

        # ----------------------------------------------------
        # READ METADATA
        # ----------------------------------------------------

        try:
            with open(
                metadata_file,
                "r",
                encoding="utf-8"
            ) as file:
                metadata = json.load(file)

            row["metadata_readable"] = True

        except Exception as error:
            issues.append(
                f"Metadata JSON error: {error}"
            )

            row["issues"] = "; ".join(issues)
            row["status"] = "FAILED"
            results.append(row)
            continue

        # ----------------------------------------------------
        # EXTRACT METADATA FIELDS
        # ----------------------------------------------------

        commodity = get_value(
            metadata,
            ["commodity", "crop"]
        )

        market = get_value(
            metadata,
            ["market", "mandi"]
        )

        selected_model = get_value(
            metadata,
            ["selected_model", "model_name", "best_model"]
        )

        row["commodity"] = commodity
        row["market"] = market
        row["selected_model"] = selected_model

        if commodity and market and selected_model:
            row["metadata_complete"] = True
        else:
            issues.append(
                "Missing commodity, market or selected_model field."
            )

        # ----------------------------------------------------
        # CHECK SELECTED MODEL
        # ----------------------------------------------------

        model_name = (
            str(selected_model).strip().lower()
            if selected_model is not None
            else ""
        )

        if model_name in ["xgboost", "xgb", "xg"]:
            row["model_artifact_exists"] = model_file.exists()

            if not model_file.exists():
                issues.append(
                    "Selected XGBoost model file is missing."
                )

        elif model_name == "naive":
            # Naive uses the latest observed price.
            # It does not require a trained model artifact.
            row["model_artifact_exists"] = "NOT_REQUIRED"

        else:
            issues.append(
                f"Unrecognised selected model: {selected_model}"
            )

        # ----------------------------------------------------
        # FINAL STATUS
        # ----------------------------------------------------

        if not issues:
            row["status"] = "PASS"
        else:
            row["status"] = "FAILED"

        row["issues"] = "; ".join(issues)

        results.append(row)

    # ========================================================
    # CREATE REPORT
    # ========================================================

    audit_df = pd.DataFrame(results)

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    audit_df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    total = len(audit_df)
    passed = int((audit_df["status"] == "PASS").sum())
    failed = total - passed

    xgboost_count = int(
        audit_df["selected_model"]
        .astype(str)
        .str.lower()
        .isin(["xgboost", "xgb", "xg"])
        .sum()
    )

    naive_count = int(
        audit_df["selected_model"]
        .astype(str)
        .str.lower()
        .eq("naive")
        .sum()
    )

    print("\n========== AUDIT SUMMARY ==========")

    print("Total metadata files:", total)
    print("Passed:", passed)
    print("Failed:", failed)

    print("\n========== MODEL DISTRIBUTION ==========")

    print("XGBoost models:", xgboost_count)
    print("Naive models:", naive_count)

    print("\n========== INDIVIDUAL RESULTS ==========")

    for _, row in audit_df.iterrows():

        print(
            f"{row['commodity']} - {row['market']} | "
            f"{row['selected_model']} | "
            f"{row['status']}"
        )

        if row["issues"]:
            print("  Issue:", row["issues"])

    print("\n========== FINAL STATUS ==========")

    if failed == 0:
        print("ALL MODEL ARTIFACT CHECKS PASSED.")
    else:
        print(
            f"{failed} artifact(s) require attention."
        )

    print("\nSaved audit report:", OUTPUT_FILE)

    return audit_df


if __name__ == "__main__":
    audit_artifacts()
