"""Flask REST API for the LSNM2024 severity-aware intrusion detector.

GET  /health    service status, deployed models
GET  /schema    FIXED data type + allowed range of all 44 features
                (and why the CSV's 46 columns become 44 inputs)
GET  /metrics   benchmark of paper models vs new models
GET  /severity  CVSS v3.1 / MITRE ATT&CK table per attack type  (novelty)
GET  /samples   one real test packet per class (demo presets)
POST /predict   44 features -> verdict + attack type + risk triage + explanation
"""
from __future__ import annotations

import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from flask import Flask, jsonify, request

import feature_schema as fs
import severity

MODEL_PATH = Path(__file__).resolve().parent / "models" / "model_bundle.joblib"
if not MODEL_PATH.exists():
    raise FileNotFoundError(f"{MODEL_PATH} not found. Run:  python backend/train_model.py")

BUNDLE = joblib.load(MODEL_PATH)  # trusted artifact created by train_model.py
BIN = BUNDLE["binary_model"]
MULTI = BUNDLE["multi_model"]
FEATURES = BUNDLE["features"]
CLASS_NAMES = BUNDLE["class_names"]
ATTACK_CLASSES = BUNDLE["attack_classes"]
assert FEATURES == fs.FEATURE_NAMES, "Model features and backend schema are out of sync"

app = Flask(__name__)
app.json.sort_keys = False  # keep schema groups/features in their defined order


@app.after_request
def cors(resp):
    # Lets the GitHub Pages build talk to a locally running API (optional)
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    resp.headers["Access-Control-Allow-Private-Network"] = "true"
    return resp


def explain(frame: pd.DataFrame, top: int = 8) -> list[dict]:
    """Per-prediction TreeSHAP contributions (log-odds of 'Attack').

    LightGBM and XGBoost compute exact TreeSHAP values natively
    (Lundberg et al., 2020), so no extra library is needed.
    """
    contrib = None
    name = type(BIN).__name__
    try:
        if name == "LGBMClassifier":
            contrib = np.asarray(BIN.predict(frame, pred_contrib=True))[0][:-1]
        elif name == "XGBClassifier":
            import xgboost as xgb
            contrib = BIN.get_booster().predict(xgb.DMatrix(frame), pred_contribs=True)[0][:-1]
    except Exception:  # pragma: no cover - explanation is best effort
        app.logger.exception("Explanation failed")
    if contrib is None:
        return []
    order = np.argsort(-np.abs(contrib))[:top]
    return [{"feature": FEATURES[i], "label": fs.BY_NAME[FEATURES[i]]["label"],
             "value": float(frame.iloc[0, i]), "contribution": round(float(contrib[i]), 4),
             "direction": "attack" if contrib[i] > 0 else "benign"} for i in order]


@app.get("/health")
def health():
    return jsonify(status="ok", features=len(FEATURES), task="classification",
                   model_version=BUNDLE.get("model_version"),
                   binary_model=BUNDLE["binary_name"], multiclass_model=BUNDLE["multi_name"],
                   trained_on=BUNDLE.get("trained_on"))


@app.get("/schema")
def schema():
    return jsonify(fs.public_schema())


@app.get("/metrics")
def metrics():
    return jsonify(BUNDLE["metrics"])


@app.get("/severity")
def severity_table():
    return jsonify(severity.severity_table())


@app.get("/samples")
def samples():
    return jsonify(BUNDLE["samples"])


@app.route("/predict", methods=["POST", "OPTIONS"])
def predict():
    if request.method == "OPTIONS":
        return ("", 204)
    data = request.get_json(silent=True)
    clean, errors, warnings = fs.validate(data)
    if errors:
        return jsonify(error="Invalid input", details=errors, warnings=warnings), 400

    frame = pd.DataFrame([[clean[f] for f in FEATURES]], columns=FEATURES)
    try:
        p_bin = BIN.predict_proba(frame)[0]
        p_attack = float(p_bin[1])
        verdict = int(p_attack >= 0.5)
        p_multi = MULTI.predict_proba(frame)[0]
        type_probs = {ATTACK_CLASSES[i]: float(p) for i, p in enumerate(p_multi)}
        risk = severity.assess(p_attack, type_probs)

        attack_type = risk["likely_attack"] if verdict else "Benign"
        profile = severity.PROFILES[attack_type]
        top_types = sorted(type_probs.items(), key=lambda kv: -kv[1])[:5]

        return jsonify({
            "prediction": verdict,
            "prediction_label": CLASS_NAMES[verdict],
            "probabilities": p_bin.tolist(),
            "class_names": CLASS_NAMES,
            "attack_type": attack_type,
            "attack_type_probabilities": [{"type": k, "probability": round(v, 4)} for k, v in top_types],
            "severity": {
                "cvss": profile["cvss"], "rating": profile["rating"], "vector": profile["vector"],
                "technique": profile["technique"], "technique_name": profile["attack"],
                "tactic": profile["tactic"], "reason": profile["reason"],
            },
            "risk": risk,
            "actions": profile["actions"],
            "explanation": explain(frame),
            "warnings": warnings,
            "models": {"binary": BUNDLE["binary_name"], "multiclass": BUNDLE["multi_name"]},
            "task": "classification",
            "disclaimer": "Research/teaching prototype only.",
        })
    except Exception:
        app.logger.exception("Prediction failed")
        return jsonify(error="Prediction processing failed"), 500


if __name__ == "__main__":
    # Local run: 127.0.0.1 (only this PC). Docker sets FLASK_HOST=0.0.0.0 so the
    # container accepts traffic coming in through the published port 5000.
    app.run(host=os.environ.get("FLASK_HOST", "127.0.0.1"),
            port=int(os.environ.get("FLASK_PORT", "5000")), debug=False)
