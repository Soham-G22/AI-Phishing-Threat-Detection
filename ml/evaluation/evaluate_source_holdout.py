
import json
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT
    / "ml"
    / "datasets"
    / "raw"
    / "meajor_cleaned_preprocessed.csv"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "ml"
    / "evaluation"
    / "outputs"
    / "source_holdout_metrics.json"
)


def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, low_memory=False)

    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    df = df[df["label"].isin([0, 1])].copy()
    df["label"] = df["label"].astype(int)

    # Source is used to define evaluation groups, never as a model feature.
    df = df.dropna(subset=["source"]).copy()
    df["source"] = df["source"].astype(str)

    subject = df["subject"].fillna("").astype(str).str.strip()
    body = df["body"].fillna("").astype(str).str.strip()

    df["text"] = (
        "subject: " + subject + " body: " + body
    ).str.replace(r"\s+", " ", regex=True).str.strip()

    # Remove messages with no actual subject or body.
    df = df[(subject != "") | (body != "")].copy()

    # Normalize text for duplicate detection.
    df["dedup_key"] = (
        df["text"]
        .str.lower()
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    # Exclude identical texts carrying conflicting labels.
    label_counts = df.groupby("dedup_key")["label"].nunique()
    conflicting_keys = label_counts[label_counts > 1].index

    df = df[
        ~df["dedup_key"].isin(conflicting_keys)
    ].copy()

    # Exclude identical messages occurring across multiple sources.
    # Otherwise, the same message could influence training and evaluation.
    source_counts = df.groupby("dedup_key")["source"].nunique()
    cross_source_keys = source_counts[source_counts > 1].index

    cross_source_rows = int(
        df["dedup_key"].isin(cross_source_keys).sum()
    )
    df = df[
        ~df["dedup_key"].isin(cross_source_keys)
    ].copy()

    # Keep one copy of each repeated message within its source.
    duplicate_rows = int(df.duplicated("dedup_key").sum())
    df = df.drop_duplicates("dedup_key", keep="first").copy()

    print(f"Rows after cleaning: {len(df):,}")
    print(f"Cross-source duplicate rows excluded: {cross_source_rows:,}")
    print(f"Within-source duplicate rows removed: {duplicate_rows:,}")

    return df


def build_model() -> Pipeline:
    return Pipeline(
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


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    df = load_data()
    sources = sorted(df["source"].unique())

    if len(sources) < 2:
        raise ValueError("At least two sources are needed.")

    results = {}

    for held_out in sources:
        train = df[df["source"] != held_out]
        test = df[df["source"] == held_out]

        if train["label"].nunique() != 2:
            print(f"Skipping {held_out}: training data lacks a class.")
            continue

        if test["label"].nunique() != 2:
            print(f"Skipping {held_out}: test data lacks a class.")
            continue

        X_train = train["text"]
        y_train = train["label"]
        X_test = test["text"]
        y_test = test["label"]

        model = build_model()

        print(f"\n{'=' * 55}")
        print(f"HELD-OUT SOURCE: {held_out}")
        print(f"Training sources: {', '.join(sorted(train['source'].unique()))}")
        print(f"Training rows: {len(train):,}")
        print(f"Test rows: {len(test):,}")
        print(f"Test phishing prevalence: {y_test.mean():.3f}")
        print("Training model...")

        model.fit(X_train, y_train)

        predictions = model.predict(X_test)
        classes = list(model.classes_)
        phishing_index = classes.index(1)
        phishing_scores = model.predict_proba(X_test)[:, phishing_index]

        matrix = confusion_matrix(
            y_test, predictions, labels=[0, 1]
        )

        metrics = {
            "training_sources": sorted(train["source"].unique()),
            "held_out_source": held_out,
            "training_rows": len(train),
            "test_rows": len(test),
            "test_phishing_prevalence": float(y_test.mean()),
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
            "roc_auc": float(roc_auc_score(y_test, phishing_scores)),
            "pr_auc_average_precision": float(
                average_precision_score(y_test, phishing_scores)
            ),
            "confusion_matrix_labels": ["benign", "phishing"],
            "confusion_matrix": matrix.tolist(),
        }

        results[held_out] = metrics

        print(f"Accuracy:          {metrics['accuracy']:.4f}")
        print(f"Phishing precision:{metrics['phishing_precision']:.4f}")
        print(f"Phishing recall:   {metrics['phishing_recall']:.4f}")
        print(f"Phishing F1:       {metrics['phishing_f1']:.4f}")
        print(f"ROC-AUC:           {metrics['roc_auc']:.4f}")
        print(f"PR-AUC:            {metrics['pr_auc_average_precision']:.4f}")
        print("Confusion matrix (actual rows, predicted columns):")
        print(matrix)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    print(f"\nResults saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

