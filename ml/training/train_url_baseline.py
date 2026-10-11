import numpy as np
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit


ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    ROOT / "ml" / "datasets" / "processed"
    / "url_email_features.csv"
)

MODEL_PATH = ROOT / "ml" / "models" / "url_random_forest.joblib"

METRICS_PATH = (
    ROOT / "ml" / "evaluation" / "outputs"
    / "url_baseline_metrics.json"
)


def main() -> None:
    print("Loading extracted URL features...")
    df = pd.read_csv(DATA_PATH)

    required = {
        "label",
        "url_signature",
        "source",
        "url_count_extracted",
        "unique_hostname_count",
    }

    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    feature_columns = [
        column
        for column in df.columns
        if column.endswith("_mean") or column.endswith("_max")
    ]

    feature_columns += [
        "url_count_extracted",
        "unique_hostname_count",
    ]

    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    df = df[df["label"].isin([0, 1])].copy()
    df["label"] = df["label"].astype(int)

    # Every exact URL set must remain in a single split.
    # Exclude URL sets associated with both labels.
    label_counts = df.groupby("url_signature")["label"].nunique()
    conflicting_signatures = label_counts[
        label_counts > 1
    ].index

    conflicting_rows = int(
        df["url_signature"].isin(conflicting_signatures).sum()
    )

    df = df[
        ~df["url_signature"].isin(conflicting_signatures)
    ].copy()

    if df["url_signature"].nunique() < 2:
        raise ValueError("Not enough unique URL sets to split the data.")

    # Ensure that all model inputs are numeric and finite.
    X = df[feature_columns].apply(pd.to_numeric, errors="raise")

    if X.isna().any().any():
        raise ValueError("Unexpected missing values in URL features.")

    if not np.isfinite(X.to_numpy(dtype=float)).all():
        raise ValueError("Non-finite values found in URL features.")

    y = df["label"]
    groups = df["url_signature"]

    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=0.20,
        random_state=42,
    )

    train_indices, test_indices = next(
        splitter.split(X, y, groups=groups)
    )

    X_train = X.iloc[train_indices]
    X_test = X.iloc[test_indices]
    y_train = y.iloc[train_indices]
    y_test = y.iloc[test_indices]

    train_groups = set(groups.iloc[train_indices])
    test_groups = set(groups.iloc[test_indices])

    if train_groups & test_groups:
        raise RuntimeError("URL-set leakage detected between splits.")

    if y_train.nunique() != 2 or y_test.nunique() != 2:
        raise ValueError(
            "Both labels must occur in training and test partitions."
        )

    print(f"\nRows after conflict removal: {len(df):,}")
    print(f"Conflicting-signature rows removed: {conflicting_rows:,}")
    print(f"Model features: {len(feature_columns)}")
    print(f"Training emails: {len(X_train):,}")
    print(f"Testing emails: {len(X_test):,}")
    print(f"Training URL sets: {len(train_groups):,}")
    print(f"Testing URL sets: {len(test_groups):,}")

    print("\nTraining class distribution:")
    print(y_train.value_counts().sort_index().to_string())

    print("\nTesting class distribution:")
    print(y_test.value_counts().sort_index().to_string())

    models = {
        "dummy_baseline": DummyClassifier(strategy="prior"),
        "random_forest": RandomForestClassifier(
            n_estimators=300,
            min_samples_leaf=2,
            max_features="sqrt",
            class_weight="balanced_subsample",
            random_state=42,
            n_jobs=-1,
        ),
    }

    results = {}

    for name, model in models.items():
        print(f"\nTraining {name}...")
        model.fit(X_train, y_train)

        predictions = model.predict(X_test)
        class_order = list(model.classes_)
        phishing_index = class_order.index(1)

        if hasattr(model, "predict_proba"):
            scores = model.predict_proba(X_test)[:, phishing_index]
        else:
            raise ValueError("Model does not support probability scoring.")

        matrix = confusion_matrix(
            y_test,
            predictions,
            labels=[0, 1],
        )

        metrics = {
            "accuracy": float(accuracy_score(y_test, predictions)),
            "phishing_precision": float(
                precision_score(
                    y_test, predictions, pos_label=1, zero_division=0
                )
            ),
            "phishing_recall": float(
                recall_score(
                    y_test, predictions, pos_label=1, zero_division=0
                )
            ),
            "phishing_f1": float(
                classification_report(
                    y_test,
                    predictions,
                    labels=[0, 1],
                    output_dict=True,
                    zero_division=0,
                )["1"]["f1-score"]
            ),
            "roc_auc": float(roc_auc_score(y_test, scores)),
            "pr_auc_average_precision": float(
                average_precision_score(y_test, scores)
            ),
            "confusion_matrix_labels": ["benign", "phishing"],
            "confusion_matrix": matrix.tolist(),
        }

        results[name] = metrics

        print("\nClassification report:")
        print(
            classification_report(
                y_test,
                predictions,
                labels=[0, 1],
                target_names=["benign", "phishing"],
                zero_division=0,
            )
        )

        print("Confusion matrix (actual rows, predicted columns):")
        print(matrix)

        print(f"ROC-AUC: {metrics['roc_auc']:.4f}")
        print(f"PR-AUC:  {metrics['pr_auc_average_precision']:.4f}")

    # Save only the real trained model, not the dummy baseline.
    forest = models["random_forest"]

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        {
            "model": forest,
            "feature_columns": feature_columns,
            "positive_label": 1,
            "model_version": "0.1.0",
        },
        MODEL_PATH,
    )

    output = {
        "experiment": "url_random_forest_group_split_v1",
        "random_state": 42,
        "test_fraction": 0.20,
        "split_group": "url_signature",
        "original_feature_rows": int(len(pd.read_csv(
            DATA_PATH, usecols=["label"]
        ))),
        "rows_used": int(len(df)),
        "conflicting_signature_rows_removed": conflicting_rows,
        "training_rows": int(len(X_train)),
        "testing_rows": int(len(X_test)),
        "feature_columns": feature_columns,
        "phishing_prevalence_test": float(y_test.mean()),
        "results": results,
    }

    METRICS_PATH.write_text(
        json.dumps(output, indent=2),
        encoding="utf-8",
    )

    print(f"\nModel saved to: {MODEL_PATH}")
    print(f"Metrics saved to: {METRICS_PATH}")

    print("\nTop 15 Random Forest feature importances:")
    importance = pd.Series(
        forest.feature_importances_,
        index=feature_columns,
    ).sort_values(ascending=False)

    print(importance.head(15).to_string())


if __name__ == "__main__":
    main()

