"""Train and evaluate terrain-based flood susceptibility models."""

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import StratifiedGroupKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parent
FEATURES = ["elevation_m", "slope_deg"]


def main():
    processed = ROOT / "data" / "processed"
    models_dir = ROOT / "models"
    models_dir.mkdir(exist_ok=True)
    data = pd.read_csv(processed / "flood_samples_clean.csv")
    train = data.loc[data.split.eq("train")]
    holdout = data.loc[data.split.eq("holdout")]
    if (set(train.flooded) != {0, 1} or set(holdout.flooded) != {0, 1}
            or set(train.spatial_block) & set(holdout.spatial_block)):
        raise ValueError("Expected both classes and disjoint train and holdout blocks.")

    models = {
        "logistic_regression": make_pipeline(
            SimpleImputer(strategy="median"), StandardScaler(),
            LogisticRegression(max_iter=1000, random_state=42)),
        "random_forest": make_pipeline(
            SimpleImputer(strategy="median"),
            RandomForestClassifier(n_estimators=100, class_weight="balanced",
                                   random_state=42, n_jobs=-1)),
    }
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    validation = {
        name: cross_val_score(model, train[FEATURES], train.flooded,
                              groups=train.spatial_block, cv=cv, scoring="f1")
        for name, model in models.items()
    }
    selected = max(validation, key=lambda name: validation[name].mean())
    results = {}
    for name, model in models.items():
        model.fit(train[FEATURES], train.flooded)
        predicted = model.predict(holdout[FEATURES])
        precision, recall, f1, _ = precision_recall_fscore_support(
            holdout.flooded, predicted, average="binary", zero_division=0)
        results[name] = {
            "training_cv_f1": validation[name].tolist(),
            "mean_training_cv_f1": float(validation[name].mean()),
            "accuracy": accuracy_score(holdout.flooded, predicted),
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "confusion_matrix": confusion_matrix(
                holdout.flooded, predicted, labels=[0, 1]).tolist(),
        }
        joblib.dump(model, models_dir / f"{name}.joblib")

    model = models[selected]
    positive = list(model.classes_).index(1)
    predictions = holdout.assign(score=model.predict_proba(holdout[FEATURES])[:, positive])
    predictions["risk"] = pd.cut(predictions.score, [0, .33, .66, 1],
                                 labels=["Low", "Moderate", "High"], include_lowest=True)
    predictions.to_csv(processed / "predictions.csv", index=False)
    report = {
        "features": FEATURES,
        "selected_model": selected,
        "selection_metric": "Mean flooded-class F1 across five training-only spatial group folds",
        "train_rows": len(train),
        "holdout_rows": len(holdout),
        "buffer_rows": int(data.split.eq("buffer").sum()),
        "confusion_matrix_labels": [0, 1],
        "models": results,
    }
    (processed / "evaluation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    print(predictions.risk.value_counts(sort=False).to_string())


if __name__ == "__main__":
    main()
