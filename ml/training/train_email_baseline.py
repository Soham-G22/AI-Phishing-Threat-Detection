
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


# Resolve paths from this script, not the terminal's current directory.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT
    / "ml"
    / "datasets"
    / "raw"
    / "meajor_cleaned_preprocessed.csv"
)

MODEL_PATH = (
    PROJECT_ROOT
    / "ml"
    / "models"
    / "email_tfidf_logreg.joblib"
)

METRICS_PATH = (
    PROJECT_ROOT
    / "ml"
    / "evaluation"
    / "outputs"
    / "email_baseline_metrics.json"
)


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}"
        )

    print("Loading dataset...")
    df = pd.read_csv(DATA_PATH, low_memory=False)

    original_rows = len(df)

    # Keep only valid binary labels: 0 = benign, 1 = phishing.
    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    valid_labels = df["label"].isin([0, 1])
    invalid_label_rows = int((~valid_labels).sum())

    df = df.loc[valid_labels].copy()
    df["label"] = df["label"].astype(int)

    # Use email text only. Do not include the label, source,
    # sender metadata, or URL-derived numerical features.
    subject = df["subject"].fillna("").astype(str).str.strip()
    body = df["body"].fillna("").astype(str).str.strip()

    df["text"] = (
        "subject: " + subject + " body: " + body
    )

    # Normalize whitespace and identify emails with no actual text.
    df["text"] = (
        df["text"]
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    empty_text = (subject == "") & (body == "")
    empty_text_rows = int(empty_text.sum())

    df = df.loc[~empty_text].copy()

    # Remove exact duplicate texts before splitting to reduce
    # the chance of identical emails appearing in both sets.
    # Case and whitespace differences are normalized for this check.
    df["dedup_key"] = (
        df["text"]
        .str.lower()
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    # Exclude identical texts with conflicting labels.
    label_counts = df.groupby("dedup_key")["label"].nunique()
    conflicting_keys = label_counts[label_counts > 1].index

    conflicting_rows = int(
        df["dedup_key"].isin(conflicting_keys).sum()
    )

    df = df.loc[
        ~df["dedup_key"].isin(conflicting_keys)
    ].copy()

    duplicate_rows = int(
        df.duplicated(subset="dedup_key").sum()
    )

    df = df.drop_duplicates(
        subset="dedup_key",
        keep="first",
    ).copy()

    if df["label"].nunique() != 2:
        raise ValueError(
            "Training data must contain both label classes."
        )

    X = df["text"]
    y = df["label"]

    print(f"\nOriginal rows: {original_rows:,}")
    print(f"Invalid-label rows removed: {invalid_label_rows:,}")
    print(f"Empty-text rows removed: {empty_text_rows:,}")
    print(f"Conflicting-label rows removed: {conflicting_rows:,}")
    print(f"Duplicate-text rows removed: {duplicate_rows:,}")
    print(f"Rows used: {len(df):,}")

    print("\nClass distribution after cleaning:")
    print(y.value_counts().sort_index().to_string())

    # Split before fitting TF-IDF, so vocabulary and IDF statistics
    # are learned from the training partition only.
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )

    print(f"\nTraining emails: {len(X_train):,}")
    print(f"Testing emails:  {len(X_test):,}")

    model = Pipeline(
        steps=[
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    min_df=2,
                    max_features=100_000,
                    sublinear_tf=True,
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    max_iter=1000,
                    random_state=42,
                ),
            ),
        ]
    )

    print("\nTraining model...")
    model.fit(X_train, y_train)

    print("Evaluating model...")
    predictions = model.predict(X_test)
    phishing_scores = model.predict_proba(X_test)[:, 1]

    report = classification_report(
        y_test,
        predictions,
        labels=[0, 1],
        target_names=["benign", "phishing"],
        output_dict=True,
        zero_division=0,
    )

    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=[0, 1],
    )

    metrics = {
        "experiment": "email_tfidf_logistic_regression_v1",
        "random_state": 42,
        "test_size": 0.20,
        "original_rows": original_rows,
        "rows_used": len(df),
        "invalid_label_rows_removed": invalid_label_rows,
        "empty_text_rows_removed": empty_text_rows,
        "conflicting_label_rows_removed": conflicting_rows,
        "duplicate_text_rows_removed": duplicate_rows,
        "training_rows": len(X_train),
        "testing_rows": len(X_test),
        "accuracy": float(accuracy_score(y_test, predictions)),
        "roc_auc": float(roc_auc_score(y_test, phishing_scores)),
        "pr_auc_average_precision": float(
            average_precision_score(y_test, phishing_scores)
        ),
        "classification_report": report,
        "confusion_matrix_labels": ["benign", "phishing"],
        "confusion_matrix": matrix.tolist(),
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, MODEL_PATH)

    with METRICS_PATH.open("w", encoding="utf-8") as file:
        json.dump(metrics, file, indent=2)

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

    print("\nConfusion matrix (actual rows, predicted columns):")
    print("Labels: benign, phishing")
    print(matrix)

    print(f"\nAccuracy: {metrics['accuracy']:.4f}")
    print(f"ROC-AUC:  {metrics['roc_auc']:.4f}")
    print(f"PR-AUC:   {metrics['pr_auc_average_precision']:.4f}")

    print(f"\nModel saved to: {MODEL_PATH}")
    print(f"Metrics saved to: {METRICS_PATH}")


if __name__ == "__main__":
    main()

