"""Train, benchmark and package the LSNM2024 detector.

1. Loads the 100K working dataset  (data/LSNM2024_100K.csv; built by
   backend/prepare_dataset.py if missing).
2. 80/20 split, stratified by attack_type, random_state = 42.
3. BENCHMARK  - re-runs the base paper's classic models on our data
               (Decision Tree, Random Forest, Logistic Regression, Naive Bayes)
   NEW MODELS - algorithms NOT used in the base paper
               (LightGBM, XGBoost, Extra Trees, HistGradientBoosting)
   for BOTH tasks:
     * binary     : label        (Benign vs Attack)
     * multiclass : attack_type  (Benign + 15 attack types)
4. Deploys the best NEW model of each task into
   backend/models/model_bundle.joblib and writes all metrics to
   docs/model_metrics.json and output/model_results.csv.
5. Exports static JSON for the website (frontend/public/data/).

Run from the project root:   python backend/train_model.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import (ExtraTreesClassifier, HistGradientBoostingClassifier,
                              RandomForestClassifier)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

try:
    from xgboost import XGBClassifier
except ImportError:  # optional
    XGBClassifier = None

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
import feature_schema as fs  # noqa: E402
import severity  # noqa: E402

DATA = ROOT / "data" / "LSNM2024_100K.csv"
BUNDLE = ROOT / "backend" / "models" / "model_bundle.joblib"
WEB = ROOT / "frontend" / "public" / "data"
SEED = 42

# Accuracy reported by the base paper (Abu Al-Haija et al., 2025) for reference
PAPER_REPORTED = {"best_model": "Decision Tree", "accuracy": 99.9,
                  "note": "Paper uses the full LSNM2024 flow/packet data and its own preprocessing; "
                          "our numbers use the 100K ML-ready subset, so they are not directly comparable."}


def paper_models(task):
    return {
        "Decision Tree": DecisionTreeClassifier(random_state=SEED),
        "Random Forest": RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=SEED),
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "Naive Bayes": GaussianNB(),
    }


def new_models(task):
    multi = task == "multiclass"
    # Multiclass: smaller leaves + L2 + min_child_samples=5 keep boosting stable
    # on the very rare classes (DDOS-UDP has only ~5 training rows).
    lgbm = (dict(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=5,
                 reg_lambda=1.0, max_bin=511) if multi else
            dict(n_estimators=600, learning_rate=0.05, num_leaves=63, subsample=0.9,
                 subsample_freq=1, colsample_bytree=0.9))
    models = {
        "LightGBM": LGBMClassifier(random_state=SEED, verbose=-1, n_jobs=-1, **lgbm),
        "Extra Trees": ExtraTreesClassifier(n_estimators=300, n_jobs=-1, random_state=SEED),
        "HistGradientBoosting": HistGradientBoostingClassifier(max_iter=400, learning_rate=0.1,
                                                               random_state=SEED),
    }
    if XGBClassifier is not None:
        models["XGBoost"] = XGBClassifier(n_estimators=600, learning_rate=0.1, max_depth=10,
                                          subsample=0.9, colsample_bytree=0.9, tree_method="hist",
                                          eval_metric="mlogloss" if multi else "logloss",
                                          random_state=SEED, n_jobs=-1)
    return models


def latency_us(model, X):
    sample = X.iloc[:2000]
    t = time.perf_counter()
    model.predict(sample)
    return round((time.perf_counter() - t) / len(sample) * 1e6, 2)


def run_binary(X_tr, X_te, y_tr, y_te):
    rows, fitted, cms = [], {}, {}
    for family, models in (("paper", paper_models("binary")), ("new", new_models("binary"))):
        for name, model in models.items():
            t = time.time()
            model.fit(X_tr, y_tr)
            tt = time.time() - t
            pred = model.predict(X_te)
            prob = model.predict_proba(X_te)[:, 1]
            row = {
                "model": name, "family": family,
                "accuracy": round(accuracy_score(y_te, pred) * 100, 2),
                "precision": round(precision_score(y_te, pred) * 100, 2),
                "recall": round(recall_score(y_te, pred) * 100, 2),
                "f1": round(f1_score(y_te, pred) * 100, 2),
                "roc_auc": round(roc_auc_score(y_te, prob) * 100, 2),
                "train_s": round(tt, 2), "latency_us": latency_us(model, X_te),
            }
            rows.append(row)
            fitted[name] = model
            cms[name] = confusion_matrix(y_te, pred).tolist()
            print(f"[binary] {name:22s} acc={row['accuracy']:6.2f} P={row['precision']:6.2f} "
                  f"R={row['recall']:6.2f} F1={row['f1']:6.2f} AUC={row['roc_auc']:6.2f} {tt:5.1f}s")
    return rows, fitted, cms


def run_multiclass(X_tr, X_te, t_tr, t_te, classes):
    rows, fitted, reports = [], {}, {}
    for family, models in (("paper", paper_models("multiclass")), ("new", new_models("multiclass"))):
        for name, model in models.items():
            t = time.time()
            model.fit(X_tr, t_tr)
            tt = time.time() - t
            pred = model.predict(X_te)
            row = {
                "model": name, "family": family,
                "accuracy": round(accuracy_score(t_te, pred) * 100, 2),
                "precision_macro": round(precision_score(t_te, pred, average="macro", zero_division=0) * 100, 2),
                "recall_macro": round(recall_score(t_te, pred, average="macro", zero_division=0) * 100, 2),
                "f1_macro": round(f1_score(t_te, pred, average="macro", zero_division=0) * 100, 2),
                "f1_weighted": round(f1_score(t_te, pred, average="weighted", zero_division=0) * 100, 2),
                "train_s": round(tt, 2), "latency_us": latency_us(model, X_te),
            }
            rows.append(row)
            fitted[name] = model
            p, r, f, s = (precision_score(t_te, pred, average=None, labels=range(len(classes)), zero_division=0),
                          recall_score(t_te, pred, average=None, labels=range(len(classes)), zero_division=0),
                          f1_score(t_te, pred, average=None, labels=range(len(classes)), zero_division=0),
                          np.bincount(t_te, minlength=len(classes)))
            reports[name] = [{"class": c, "precision": round(p[i] * 100, 2), "recall": round(r[i] * 100, 2),
                              "f1": round(f[i] * 100, 2), "support": int(s[i])} for i, c in enumerate(classes)]
            print(f"[multi ] {name:22s} acc={row['accuracy']:6.2f} macroF1={row['f1_macro']:6.2f} "
                  f"weightedF1={row['f1_weighted']:6.2f} {tt:5.1f}s")
    return rows, fitted, reports


def main():
    if not DATA.exists():
        import prepare_dataset
        prepare_dataset.main()
    df = pd.read_csv(DATA)
    print("Dataset:", df.shape, "->", len(fs.FEATURE_NAMES), "features + attack_type + label")
    X = df[fs.FEATURE_NAMES].astype(float)
    y = df["label"].astype(int)
    enc = LabelEncoder().fit(df["attack_type"])
    t = enc.transform(df["attack_type"])
    classes = list(enc.classes_)

    idx_tr, idx_te = train_test_split(np.arange(len(df)), test_size=0.20, random_state=SEED,
                                      stratify=df["attack_type"])
    X_tr, X_te = X.iloc[idx_tr], X.iloc[idx_te]
    y_tr, y_te = y.iloc[idx_tr], y.iloc[idx_te]
    t_tr, t_te = t[idx_tr], t[idx_te]
    print("Train:", X_tr.shape, " Test:", X_te.shape)

    b_rows, b_fit, b_cm = run_binary(X_tr, X_te, y_tr, y_te)
    m_rows, m_fit, m_rep = run_multiclass(X_tr, X_te, t_tr, t_te, classes)

    new_b = [r for r in b_rows if r["family"] == "new"]
    new_m = [r for r in m_rows if r["family"] == "new"]
    best_b = max(new_b, key=lambda r: (r["f1"], r["roc_auc"]))["model"]
    best_m = max(new_m, key=lambda r: (r["f1_macro"], r["accuracy"]))["model"]
    print("Deploying  binary:", best_b, "| multiclass:", best_m)

    bin_model, multi_model = b_fit[best_b], m_fit[best_m]

    # Global feature importance of the deployed detector (gain-free, normalised)
    imp = getattr(bin_model, "feature_importances_", None)
    importance = []
    if imp is not None:
        imp = np.asarray(imp, dtype=float)
        imp = imp / imp.sum() if imp.sum() else imp
        importance = sorted(({"feature": f, "importance": round(float(v), 4)}
                             for f, v in zip(fs.FEATURE_NAMES, imp)), key=lambda d: -d["importance"])

    # One correctly-classified test packet per class -> demo presets
    pb = bin_model.predict(X_te)
    pm = multi_model.predict(X_te)
    samples = []
    for ci, cname in enumerate(classes):
        want_label = 0 if cname == "Benign" else 1
        ok = np.where((t_te == ci) & (pb == want_label) & (pm == ci))[0]
        if len(ok) == 0:
            ok = np.where(t_te == ci)[0]
        if len(ok) == 0:
            continue
        row = X_te.iloc[ok[0]]
        samples.append({"name": cname, "true_label": want_label,
                        "values": {k: (int(v) if float(v).is_integer() else float(v)) for k, v in row.items()}})
    samples.sort(key=lambda s: (s["name"] != "Benign", -severity.PROFILES[s["name"]]["cvss"]))

    metrics = {
        "dataset": {"file": DATA.name, "rows": int(len(df)), "csv_columns": int(df.shape[1]),
                    "features": len(fs.FEATURE_NAMES), "train_rows": int(len(idx_tr)),
                    "test_rows": int(len(idx_te)), "split": "80/20 stratified by attack_type, random_state=42",
                    "label_counts": {str(k): int(v) for k, v in y.value_counts().sort_index().items()},
                    "class_counts": {k: int(v) for k, v in df["attack_type"].value_counts().items()}},
        "paper_reported": PAPER_REPORTED,
        "binary": {"results": b_rows, "deployed": best_b, "confusion_matrix": b_cm[best_b],
                   "confusion_matrices": b_cm},
        "multiclass": {"results": m_rows, "deployed": best_m, "classes": classes,
                       "per_class": m_rep[best_m]},
        "feature_importance": importance,
    }

    bundle = {
        "binary_model": bin_model, "binary_name": best_b,
        "multi_model": multi_model, "multi_name": best_m,
        "features": fs.FEATURE_NAMES, "class_names": ["Benign", "Attack"],
        "attack_classes": classes, "model_version": "2.0",
        "trained_on": DATA.name, "metrics": metrics, "samples": samples,
    }
    BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, BUNDLE, compress=3)
    print("Saved:", BUNDLE, f"({BUNDLE.stat().st_size / 1e6:.1f} MB)")

    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "model_metrics.json").write_text(json.dumps(metrics, indent=2))
    (ROOT / "output").mkdir(exist_ok=True)
    pd.DataFrame(b_rows).to_csv(ROOT / "output" / "model_results.csv", index=False)
    pd.DataFrame(m_rows).to_csv(ROOT / "output" / "model_results_multiclass.csv", index=False)

    # test payload + sample csv used by tests
    benign = next(s for s in samples if s["name"] == "Benign")
    (ROOT / "backend" / "test_payload.json").write_text(json.dumps(benign["values"], indent=2))
    pd.DataFrame([s["values"] for s in samples]).assign(attack_type=[s["name"] for s in samples]) \
        .to_csv(ROOT / "data" / "sample_inputs.csv", index=False)

    export_static(metrics, samples)


def export_static(metrics, samples):
    """Static copies so the GitHub Pages build can show schema/metrics offline."""
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / "schema.json").write_text(json.dumps(fs.public_schema(), indent=1))
    (WEB / "metrics.json").write_text(json.dumps(metrics, indent=1))
    (WEB / "severity.json").write_text(json.dumps(severity.severity_table(), indent=1))
    (WEB / "samples.json").write_text(json.dumps(samples, indent=1))
    print("Exported static JSON to", WEB)


if __name__ == "__main__":
    main()
