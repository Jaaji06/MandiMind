"""Migrate the trusted bundled regressors once. Never load user supplied pickles."""
from pathlib import Path
import hashlib
import json
import joblib
import numpy as np
from xgboost import XGBRegressor


def main():
    root = Path(__file__).resolve().parents[1] / "models" / "multi_series"
    target = root / "portable"
    target.mkdir(exist_ok=True)
    rng = np.random.default_rng(42)
    manifest = {}
    for source in sorted(root.glob("*.joblib")):
        old = joblib.load(source)
        path = target / (source.stem + ".ubj")
        old.save_model(path)
        new = XGBRegressor()
        new.load_model(path)
        x = rng.uniform(0, 5000, (128, old.n_features_in_)).astype("float32")
        x[0] = np.nan
        x[1] = 0
        np.testing.assert_array_equal(old.predict(x), new.predict(x))
        manifest[source.name] = hashlib.sha256(source.read_bytes()).hexdigest()
    (target / "sources.json").write_text(json.dumps(manifest, indent=2))
    print(len(manifest), "regressors matched exactly")


if __name__ == "__main__":
    main()
