"""Direct (no Flask) inference check using the saved bundle + test_payload.json."""
from pathlib import Path
import json

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
bundle = joblib.load(ROOT / "backend" / "models" / "model_bundle.joblib")
payload = json.loads((ROOT / "backend" / "test_payload.json").read_text(encoding="utf-8"))

features = bundle["features"]
assert set(features) == set(payload), "Payload keys must match features"

frame = pd.DataFrame([[payload[f] for f in features]], columns=features)
print("Binary model    :", bundle["binary_name"])
print("Prediction      :", bundle["binary_model"].predict(frame).tolist(), "(0 = Benign, 1 = Attack)")
print("P[Benign,Attack]:", bundle["binary_model"].predict_proba(frame).round(4).tolist())
print("Multiclass model:", bundle["multi_name"])
print("Attack type     :", bundle["attack_classes"][int(bundle["multi_model"].predict(frame)[0])])
print("PASS: local inference")
