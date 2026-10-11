
import json
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    ROOT / "ml" / "datasets" / "processed"
    / "url_email_features.csv"
)

OUTPUT_PATH = (
    ROOT / "ml" / "evaluation" / "outputs"
    / "url_source_holdout_metrics.json"
)


def evaluate_model(model, X_test, y_test):
    predictions = model.predict(X_test)

    classes = list(model.classes_)
    phishing_index = classes.index(1)
    scores = model.predict_proba(X_test)[:, phishing_index]

    matrix = confusion_matrix(y_test, predictions, labels=[0, 1])

    return {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "phishing_precision": float(
            precision_score(y_test, predictions, pos_label=1, zero_division=0)
        ),
        "phishing_recall": float(
            recall_score(y_test, predictions, pos_label=1, zero_division=0)
        ),
        "phishing_f1": float(
            f1_score(y_test, predictions, pos_label=1, zero_division=0)
        ),
        "roc_auc": float(roc_auc_score(y_test, scores)),
        "pr_auc_average_precision": float(
            average_precision_score(y_test, scores)
        ),
        "confusion_matrix_labels": ["benign", "phishing"],
        "confusion_matrix": matrix.tolist(),
        "predictions": predictions,
    }


def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    print("Loading URL feature dataset...")
    df = pd.read_csv(DATA_PATH)

    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    df = df[df["label"].isin([0, 1])].copy()
    df = df.dropna(subset=["source", "url_signature"]).copy()

    df["label"] = df["label"].astype(int)
    df["source"] = df["source"].astype(str)
    df["url_signature"] = df["url_signature"].astype(str)

    original_rows = len(df)

    # Step 1: Remove signatures associated with conflicting labels.
    # The URL features alone cannot distinguish identical URL sets
    # that have different email-level labels.
    labels_per_signature = df.groupby("url_signature")["label"].nunique()

    conflicting_signatures = labels_per_signature[
        labels_per_signature > 1
    ].index

    conflicting_rows_removed = int(
        df["url_signature"].isin(conflicting_signatures).sum()
    )

    df = df[
        ~df["url_signature"].isin(conflicting_signatures)
    ].copy()

    # Step 2: Exclude URL sets that occur in multiple sources.
    # This prevents an identical URL set from occurring in both
    # training and test sources.
    sources_per_signature = df.groupby("url_signature")["source"].nunique()

    cross_source_signatures = sources_per_signature[
        sources_per_signature > 1
    ].index

    cross_source_rows_removed = int(
        df["url_signature"].isin(cross_source_signatures).sum()
    )

    df = df[
        ~df["url_signature"].isin(cross_source_signatures)
    ].copy()

    # IMPORTANT: Do not deduplicate within a source.
    # All records from a source are assigned together to training
    # or test, so within-source repeats cannot cross this boundary.
    repeated_rows_retained = int(
        df.duplicated(["source", "url_signature"]).sum()
    )

    remaining_cross_source_overlap = (
        df.groupby("url_signature")["source"].nunique().max()
    )

    if remaining_cross_source_overlap > 1:
        raise RuntimeError("Cross-source URL-set overlap remains.")

    feature_columns = [
        column
        for column in df.columns
        if column.endswith("_mean") or column.endswith("_max")
    ]

    feature_columns += [
        "url_count_extracted",
        "unique_hostname_count",
    ]

    X = df[feature_columns].apply(pd.to_numeric, errors="raise")

    if not np.isfinite(X.to_numpy(dtype=float)).all():
        raise ValueError("URL features contain missing or non-finite values.")

    y = df["label"]
    sources = sorted(df["source"].unique())

    if len(sources) < 2:
        raise ValueError("At least two sources are required.")

    print(f"\nOriginal feature rows: {original_rows:,}")
    print(f"Conflicting-label rows removed: {conflicting_rows_removed:,}")
    print(f"Cross-source URL-set rows removed: {cross_source_rows_removed:,}")
    print(f"Repeated same-source rows retained: {repeated_rows_retained:,}")
    print(f"Rows remaining: {len(df):,}")
    print(f"Features: {len(feature_columns)}")

    print("\nClass distribution after filtering:")
    print(
        pd.crosstab(df["source"], df["label"])
        .rename(columns={0: "benign", 1: "phishing"})
        .to_string()
    )

    results = {}

    for held_out_source in sources:
        train_mask = df["source"] != held_out_source
        test_mask = df["source"] == held_out_source

        X_train = X.loc[train_mask]
        y_train = y.loc[train_mask]
        X_test = X.loc[test_mask]
        y_test = y.loc[test_mask]

        if y_train.nunique() != 2 or y_test.nunique() != 2:
            print(f"Skipping {held_out_source}: one class is absent.")
            continue

        print(f"\n{'=' * 60}")
        print(f"HELD-OUT SOURCE: {held_out_source}")
        print(f"Training rows: {len(X_train):,}")
        print(f"Test rows: {len(X_test):,}")
        print(f"Test phishing prevalence: {y_test.mean():.3f}")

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

        source_results = {
            "training_sources": sorted(
                df.loc[train_mask, "source"].unique()
            ),
            "held_out_source": held_out_source,
            "training_rows": len(X_train),
            "test_rows": len(X_test),
            "test_phishing_prevalence": float(y_test.mean()),
            "models": {},
        }

        for name, model in models.items():
            print(f"\nTraining {name}...")
            model.fit(X_train, y_train)

            evaluated = evaluate_model(model, X_test, y_test)
            predictions = evaluated.pop("predictions")

            source_results["models"][name] = evaluated

            print(
                f"Accuracy: {evaluated['accuracy']:.4f} | "
                f"Phishing F1: {evaluated['phishing_f1']:.4f} | "
                f"ROC-AUC: {evaluated['roc_auc']:.4f} | "
                f"PR-AUC: {evaluated['pr_auc_average_precision']:.4f}"
            )

            print("Confusion matrix (actual rows, predicted columns):")
            print(evaluated["confusion_matrix"])

            if name == "random_forest":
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

        results[held_out_source] = source_results

    output = {
        "experiment": "url_source_holdout_v2",
        "feature_columns": feature_columns,
        "original_rows": original_rows,
        "conflicting_label_rows_removed": conflicting_rows_removed,
        "cross_source_url_set_rows_removed": cross_source_rows_removed,
        "repeated_same_source_rows_retained": repeated_rows_retained,
        "rows_used": len(df),
        "results": results,
        "limitations": [
            "Labels apply to emails, not individually verified malicious URLs.",
            "Individual URLs may overlap across different URL sets.",
            "Historical source-held-out results do not establish modern real-world performance.",
        ],
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(output, indent=2), encoding="utf-8")

    print(f"\nResults saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
