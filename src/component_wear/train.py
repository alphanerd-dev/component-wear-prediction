"""Grouped training/evaluation pipeline for wear, wear rate and condition."""
from __future__ import annotations
import json
from pathlib import Path
import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, classification_report,
    confusion_matrix, f1_score, mean_absolute_error, mean_squared_error, r2_score)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from .config import (CATEGORICAL_FEATURES, RATE_FEATURES, TARGET_RATE, TARGET_WEAR,
    WEAR_FEATURES, condition_from_wear_pct)

def _make_pipeline(model, features=WEAR_FEATURES):
    numeric = [c for c in features if c not in CATEGORICAL_FEATURES]
    categorical = [c for c in CATEGORICAL_FEATURES if c in features]
    prep = ColumnTransformer([
        ("categorical", OneHotEncoder(handle_unknown="ignore"), categorical),
        ("numeric", "passthrough", numeric),
    ])
    return Pipeline([("preprocess", prep), ("estimator", clone(model))])

def _metrics(y_true, y_pred):
    return {"mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "r2": float(r2_score(y_true, y_pred))}

def train_and_evaluate(data: pd.DataFrame, output_dir: str | Path, random_state: int = 42) -> dict:
    """Split by whole component lifecycle to prevent cross-partition leakage."""
    output_dir = Path(output_dir)
    (output_dir / "figures").mkdir(parents=True, exist_ok=True)
    (output_dir.parent / "models").mkdir(parents=True, exist_ok=True)
    required = set(WEAR_FEATURES + [TARGET_WEAR, TARGET_RATE, "component_id"])
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Dataset missing required columns: {sorted(missing)}")
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=random_state)
    train_idx, test_idx = next(splitter.split(data, groups=data["component_id"]))
    train, test = data.iloc[train_idx].copy(), data.iloc[test_idx].copy()
    candidates = {
        "extra_trees": ExtraTreesRegressor(n_estimators=100, max_depth=20, min_samples_leaf=3,
            max_features=0.95, n_jobs=4, random_state=random_state),
        "random_forest": RandomForestRegressor(n_estimators=100, max_depth=20, min_samples_leaf=3,
            max_features=0.95, n_jobs=4, random_state=random_state),
    }
    fitted, comparison = {}, {}
    for name, estimator in candidates.items():
        model = _make_pipeline(estimator)
        model.fit(train[WEAR_FEATURES], train[TARGET_WEAR])
        fitted[name] = model
        comparison[name] = _metrics(test[TARGET_WEAR], np.clip(model.predict(test[WEAR_FEATURES]), 0, 125))
    best_wear_name = min(comparison, key=lambda k: comparison[k]["mae"])
    wear_model = fitted[best_wear_name]
    rate_models, rate_comparison = {}, {}
    for name, estimator in candidates.items():
        model = _make_pipeline(estimator, RATE_FEATURES)
        model.fit(train[RATE_FEATURES], train[TARGET_RATE])
        rate_models[name] = model
        rate_comparison[name] = _metrics(test[TARGET_RATE], np.clip(model.predict(test[RATE_FEATURES]), 0, None))
    best_rate_name = min(rate_comparison, key=lambda k: rate_comparison[k]["mae"])
    rate_model = rate_models[best_rate_name]
    wear_pred = np.clip(wear_model.predict(test[WEAR_FEATURES]), 0, 125)
    actual_class = test[TARGET_WEAR].map(condition_from_wear_pct)
    threshold_class = pd.Series(wear_pred, index=test.index).map(condition_from_wear_pct)
    labels = ["Normal", "Moderate Wear", "Severe Wear", "Critical"]
    train_labels = train[TARGET_WEAR].map(condition_from_wear_pct)
    classifiers = {
        "random_forest": RandomForestClassifier(n_estimators=120, max_depth=20, min_samples_leaf=3,
            max_features=0.95, class_weight="balanced_subsample", n_jobs=4, random_state=random_state),
        "extra_trees": ExtraTreesClassifier(n_estimators=120, max_depth=20, min_samples_leaf=3,
            max_features=0.95, class_weight="balanced", n_jobs=4, random_state=random_state),
    }
    clf_models, clf_scores, clf_preds = {}, {}, {}
    for name, estimator in classifiers.items():
        model = _make_pipeline(estimator)
        model.fit(train[WEAR_FEATURES], train_labels)
        pred = model.predict(test[WEAR_FEATURES])
        clf_models[name], clf_preds[name] = model, pred
        clf_scores[name] = {
            "accuracy": float(accuracy_score(actual_class, pred)),
            "balanced_accuracy": float(balanced_accuracy_score(actual_class, pred)),
            "macro_f1": float(f1_score(actual_class, pred, labels=labels, average="macro", zero_division=0)),
        }
    best_clf = max(clf_scores, key=lambda k: clf_scores[k]["macro_f1"])
    condition_model, condition_pred = clf_models[best_clf], clf_preds[best_clf]
    cm = confusion_matrix(actual_class, condition_pred, labels=labels)
    report = classification_report(actual_class, condition_pred, labels=labels, output_dict=True, zero_division=0)
    rate_input = test[RATE_FEATURES].copy()
    rate_input[TARGET_WEAR] = wear_pred
    predicted_rate = np.clip(rate_model.predict(rate_input), 0.01, None)
    threshold_hours = test[test[TARGET_WEAR] >= 100.0].groupby("component_id")["operating_hours"].min()
    eligible = test["component_id"].isin(threshold_hours.index)
    actual_rul = (test.loc[eligible, "component_id"].map(threshold_hours).to_numpy()
        - test.loc[eligible, "operating_hours"].to_numpy())
    predicted_rul = np.clip((100.0 - wear_pred[eligible.to_numpy()])
        / predicted_rate[eligible.to_numpy()] * 100.0, 0.0, 20000.0)
    rul_metrics = _metrics(actual_rul, predicted_rul) if len(actual_rul) else None
    per_component = {}
    for component_type, subset in test.assign(_pred=wear_pred).groupby("component_type"):
        per_component[component_type] = _metrics(subset[TARGET_WEAR], subset["_pred"])
    metrics = {
        "data_origin": "synthetic_simulation_only", "row_count": int(len(data)),
        "component_lifecycles": int(data["component_id"].nunique()),
        "train_rows": int(len(train)), "test_rows": int(len(test)),
        "train_component_lifecycles": int(train["component_id"].nunique()),
        "test_component_lifecycles": int(test["component_id"].nunique()),
        "wear_models": comparison, "selected_wear_model": best_wear_name,
        "wear_rate_models": rate_comparison, "selected_rate_model": best_rate_name,
        "per_component_wear_metrics": per_component, "condition_classifiers": clf_scores,
        "selected_condition_classifier": best_clf,
        "wear_condition_accuracy": float(accuracy_score(actual_class, condition_pred)),
        "wear_condition_balanced_accuracy": float(balanced_accuracy_score(actual_class, condition_pred)),
        "wear_condition_macro_f1": float(f1_score(actual_class, condition_pred, labels=labels, average="macro", zero_division=0)),
        "wear_condition_report": report, "classification_labels": labels,
        "classification_confusion_matrix": cm.tolist(),
        "regression_threshold_condition_accuracy": float(accuracy_score(actual_class, threshold_class)),
        "rul_constant_profile_metrics": rul_metrics, "rul_scored_rows": int(len(actual_rul)),
        "rul_evaluation_method": "RUL=(100-predicted wear % of limit)/predicted local wear rate (% per 100 h) x 100 h; scored only on holdout lifecycles with an observed limit crossing.",
        "note": "Metrics measure fit to the synthetic simulator distribution only, not real fleet performance."
    }
    test_output = test[["asset_id", "component_id", "component_type", TARGET_WEAR,
        "wear_value", "wear_limit_value", "wear_unit", TARGET_RATE]].copy()
    test_output["predicted_wear_pct_of_limit"] = wear_pred
    test_output["predicted_wear_value"] = wear_pred / 100.0 * test_output["wear_limit_value"]
    test_output["actual_condition"] = actual_class
    test_output["predicted_condition"] = condition_pred
    test_output["wear_threshold_condition_from_regression"] = threshold_class
    test_output.to_csv(output_dir / "test_predictions.csv", index=False)
    fig, ax = plt.subplots(figsize=(7.5, 6))
    ax.scatter(test[TARGET_WEAR], wear_pred, alpha=0.45, s=16)
    ax.plot([0, 125], [0, 125], linestyle="--")
    ax.set(xlabel="Simulated wear (% of limit)", ylabel="Predicted wear (% of limit)", title="Held-out lifecycle wear prediction")
    ax.grid(alpha=0.25); fig.tight_layout()
    fig.savefig(output_dir / "figures" / "wear_actual_vs_predicted.png", dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.hist(test[TARGET_WEAR].to_numpy() - wear_pred, bins=35, edgecolor="white")
    ax.set(xlabel="Actual − predicted wear (% of limit)", ylabel="Count", title="Wear residual distribution")
    ax.grid(axis="y", alpha=0.25); fig.tight_layout()
    fig.savefig(output_dir / "figures" / "wear_residuals.png", dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    image = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(labels)), labels, rotation=25, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set(xlabel="Predicted condition", ylabel="Actual condition", title="Wear-condition classification")
    for (i, j), value in np.ndenumerate(cm): ax.text(j, i, str(value), ha="center", va="center")
    fig.colorbar(image, ax=ax, label="Samples"); fig.tight_layout()
    fig.savefig(output_dir / "figures" / "condition_confusion_matrix.png", dpi=160); plt.close(fig)
    sample_id = test["component_id"].iloc[0]
    sample = data[data["component_id"] == sample_id].sort_values("operating_hours")
    pred = np.clip(wear_model.predict(sample[WEAR_FEATURES]), 0, 125)
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.plot(sample["operating_hours"], sample[TARGET_WEAR], label="Simulated wear", marker="o", ms=2.5)
    ax.plot(sample["operating_hours"], pred, label="Model estimate", linewidth=2)
    ax.axhline(100, linestyle="--", label="Configured wear limit")
    ax.set(xlabel="Operating hours", ylabel="Wear (% of limit)", title=f"Example lifecycle: {sample['component_type'].iloc[0]}")
    ax.grid(alpha=0.25); ax.legend(); fig.tight_layout()
    fig.savefig(output_dir / "figures" / "example_wear_progression.png", dpi=160); plt.close(fig)
    bundle = {
        "wear_model": wear_model, "rate_model": rate_model,
        "wear_features": WEAR_FEATURES, "rate_features": RATE_FEATURES,
        "selected_wear_model": best_wear_name, "selected_rate_model": best_rate_name,
        "condition_model": condition_model, "selected_condition_classifier": best_clf,
        "component_config": __import__("component_wear.config", fromlist=["COMPONENTS"]).COMPONENTS,
        "simulation_only": True, "model_version": "0.1.0",
    }
    joblib.dump(bundle, output_dir.parent / "models" / "component_wear_models.joblib", compress=3)
    with open(output_dir / "metrics.json", "w", encoding="utf-8") as stream:
        json.dump(metrics, stream, indent=2)
    return metrics
