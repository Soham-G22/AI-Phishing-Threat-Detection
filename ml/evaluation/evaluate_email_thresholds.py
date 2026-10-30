import json
from pathlib import Path

import joblib

import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

from evaluate_source_holdout import build_model, load_data


PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_PATH = (
    PROJECT_ROOT
    / "ml"
    / "evaluation"
    / "outputs"
    / "email_threshold_validation.json"
)
CANDIDATE_MODEL_PATH = (
    PROJECT_ROOT
    / "ml"
    / "models"
    / "email_tfidf_logreg_source_holdout_candidate.joblib"
)

HELD_OUT_SOURCE = "trec7"
VALIDATION_SIZE = 0.20
RANDOM_STATE = 42
DEFAULT_THRESHOLD = 0.50


def evaluate_at_threshold(
    frame: pd.DataFrame,
    scores,
    threshold: float,
) -> dict:
    actual = frame["label"].to_numpy()
    predicted = (scores >= threshold).astype(int)

    matrix = confusion_matrix(actual, predicted, labels=[0, 1])
    tn, fp, fn, tp = matrix.ravel()

    return {
        "threshold": float(threshold),
        "rows": int(len(frame)),
        "phishing_prevalence": float(actual.mean()),
        "accuracy": float(accuracy_score(actual, predicted)),
        "phishing_precision": float(
            precision_score(actual, predicted, zero_division=0)
        ),
        "phishing_recall": float(
            recall_score(actual, predicted, zero_division=0)
        ),
        "phishing_f1": float(
            f1_score(actual, predicted, zero_division=0)
        ),
        "false_positive_rate": float(
            fp / (fp + tn) if (fp + tn) else 0.0
        ),
        "false_negative_rate": float(
            fn / (fn + tp) if (fn + tp) else 0.0
        ),
        "roc_auc": float(roc_auc_score(actual, scores)),
        "pr_auc_average_precision": float(
            average_precision_score(actual, scores)
        ),
        "confusion_matrix_labels": ["benign", "phishing"],
        "confusion_matrix": matrix.tolist(),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp),
    }


def phishing_scores(model, frame: pd.DataFrame):
    class_index = list(model.classes_).index(1)
    return model.predict_proba(frame["text"])[:, class_index]


def main() -> None:
    
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = load_data()

    if HELD_OUT_SOURCE not in df["source"].unique():
        raise ValueError(
            f"Held-out source {HELD_OUT_SOURCE!r} was not found."
        )

    # TREC-7 is reserved for the final evaluation.
    development = df[df["source"] != HELD_OUT_SOURCE].copy()
    test = df[df["source"] == HELD_OUT_SOURCE].copy()

    # Validation rows preserve the proportions of both source and class.
    development["stratum"] = (
        development["source"].astype(str)
        + "_"
        + development["label"].astype(str)
    )

    train, validation = train_test_split(
        development,
        test_size=VALIDATION_SIZE,
        random_state=RANDOM_STATE,
        stratify=development["stratum"],
    )

    if train["label"].nunique() != 2:
        raise ValueError("Training data does not contain both classes.")

    if validation["label"].nunique() != 2 or test["label"].nunique() != 2:
        raise ValueError("Validation and test data must contain both classes.")

    print(f"\nTraining rows:   {len(train):,}")
    print(f"Validation rows: {len(validation):,}")
    print(f"Test rows:       {len(test):,}")
    print(f"Final test source: {HELD_OUT_SOURCE}")
    print("\nTraining model...")

    model = build_model()
    model.fit(train["text"], train["label"])

    validation_scores = phishing_scores(model, validation)
    test_scores = phishing_scores(model, test)

    # Select the threshold using validation data only.
    # Search thresholds from 0.01 to 0.99 in increments of 0.01.
    candidates = []
    for step in range(1, 100):
        threshold = step / 100
        metrics = evaluate_at_threshold(
            validation, validation_scores, threshold
        )
        candidates.append((threshold, metrics))

    # Maximize F1. Break ties using precision, then the higher threshold.
    selected_threshold, _ = max(
        candidates,
        key=lambda item: (
            item[1]["phishing_f1"],
            item[1]["phishing_precision"],
            item[0],
        ),
    )

    # Preserve the exact model evaluated on the held-out source.
    # Do not overwrite the existing production model.
    CANDIDATE_MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    candidate_bundle = {
        "model": model,
        "threshold": float(selected_threshold),
        "model_version": "0.2.0-candidate",
        "threshold_selection_metric": "phishing_f1",
        "training_rows": int(len(train)),
        "validation_rows": int(len(validation)),
        "training_sources": sorted(train["source"].unique()),
        "validation_sources": sorted(validation["source"].unique()),
        "held_out_test_source": HELD_OUT_SOURCE,
        "random_state": RANDOM_STATE,
    }

    joblib.dump(candidate_bundle, CANDIDATE_MODEL_PATH)
    print(f"Candidate model saved to: {CANDIDATE_MODEL_PATH}")

    validation_default = evaluate_at_threshold(
        validation, validation_scores, DEFAULT_THRESHOLD
    )
    validation_selected = evaluate_at_threshold(
        validation, validation_scores, selected_threshold
    )

    # TREC-7 did not participate in threshold selection.
    test_default = evaluate_at_threshold(
        test, test_scores, DEFAULT_THRESHOLD
    )
    test_selected = evaluate_at_threshold(
        test, test_scores, selected_threshold
    )

    validation_by_source = {}
    for source in sorted(validation["source"].unique()):
        mask = validation["source"].to_numpy() == source
        source_frame = validation.loc[mask]
        source_scores = validation_scores[mask]

        validation_by_source[source] = evaluate_at_threshold(
            source_frame, source_scores, selected_threshold
        )

    results = {
        "experiment": "Email threshold selection with source holdout",
        "held_out_test_source": HELD_OUT_SOURCE,
        "validation_size": VALIDATION_SIZE,
        "random_state": RANDOM_STATE,
        "threshold_selection_metric": "phishing_f1",
        "selected_threshold": float(selected_threshold),
        "training_rows": int(len(train)),
        "validation_rows": int(len(validation)),
        "test_rows": int(len(test)),
        "training_sources": sorted(train["source"].unique()),
        "validation_sources": sorted(validation["source"].unique()),
        "validation": {
            "default_threshold_0_50": validation_default,
            "selected_threshold": validation_selected,
            "selected_threshold_by_source": validation_by_source,
        },
        "final_test": {
            "default_threshold_0_50": test_default,
            "selected_threshold": test_selected,
        },
        "notes": [
            "The selected threshold is based on validation data only.",
            "The model is trained on the training partition, not refitted "
            "on the validation data.",
            "The held-out source is excluded from training and threshold "
            "selection.",
            "Scores are model probabilities, not verified calibrated "
            "real-world risk estimates.",
        ],
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    print(f"\nSelected validation threshold: {selected_threshold:.2f}")
    print("\nComparison on validation data:")
    print(
        f"Threshold 0.50: "
        f"precision={validation_default['phishing_precision']:.4f}, "
        f"recall={validation_default['phishing_recall']:.4f}, "
        f"F1={validation_default['phishing_f1']:.4f}"
    )
    print(
        f"Selected:      "
        f"precision={validation_selected['phishing_precision']:.4f}, "
        f"recall={validation_selected['phishing_recall']:.4f}, "
        f"F1={validation_selected['phishing_f1']:.4f}"
    )

    print(f"\nFinal evaluation on {HELD_OUT_SOURCE}:")
    print(
        f"Threshold 0.50: "
        f"precision={test_default['phishing_precision']:.4f}, "
        f"recall={test_default['phishing_recall']:.4f}, "
        f"F1={test_default['phishing_f1']:.4f}, "
        f"FPR={test_default['false_positive_rate']:.4f}, "
        f"FNR={test_default['false_negative_rate']:.4f}"
    )
    print(
        f"Selected:      "
        f"precision={test_selected['phishing_precision']:.4f}, "
        f"recall={test_selected['phishing_recall']:.4f}, "
        f"F1={test_selected['phishing_f1']:.4f}, "
        f"FPR={test_selected['false_positive_rate']:.4f}, "
        f"FNR={test_selected['false_negative_rate']:.4f}"
    )

    print(f"\nDetailed results saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
