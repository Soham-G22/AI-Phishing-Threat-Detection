from ipaddress import ip_address
from pathlib import Path
from urllib.parse import urlsplit
import math

import joblib
import pandas as pd

from ml.preprocessing.extract_url_features import (
    URL_FEATURE_NAMES,
    extract_single_url_features,
    extract_urls,
)

PROJECT_ROOT = Path(__file__).resolve().parents[3]

EMAIL_BASELINE_MODEL_PATH = (
    PROJECT_ROOT / "ml" / "models" / "email_tfidf_logreg.joblib"
)
EMAIL_CANDIDATE_MODEL_PATH = (
    PROJECT_ROOT
    / "ml"
    / "models"
    / "email_tfidf_logreg_source_holdout_candidate.joblib"
)
URL_MODEL_PATH = (
    PROJECT_ROOT / "ml" / "models" / "url_random_forest.joblib"
)


def _load_models():
    if not URL_MODEL_PATH.is_file():
        raise FileNotFoundError(f"Required model not found: {URL_MODEL_PATH}")

    url_bundle = joblib.load(URL_MODEL_PATH)

    required_url_keys = {"model", "feature_columns", "positive_label"}
    if not isinstance(url_bundle, dict) or not required_url_keys.issubset(url_bundle):
        raise ValueError("The saved URL model bundle is incomplete.")

    # Prefer the evaluated candidate when it exists locally.
    if EMAIL_CANDIDATE_MODEL_PATH.is_file():
        email_bundle = joblib.load(EMAIL_CANDIDATE_MODEL_PATH)

        required_email_keys = {"model", "threshold", "model_version"}
        if (
            not isinstance(email_bundle, dict)
            or not required_email_keys.issubset(email_bundle)
        ):
            raise ValueError("The saved email candidate bundle is incomplete.")

        email_threshold = float(email_bundle["threshold"])

        if not math.isfinite(email_threshold) or not 0.0 <= email_threshold <= 1.0:
            raise ValueError("The email candidate threshold must be between 0 and 1.")

        email_model = email_bundle["model"]
        email_model_version = str(email_bundle["model_version"])

        if not email_model_version:
            raise ValueError("The email candidate model version is empty.")

    else:
        # Preserve compatibility with the original model.
        if not EMAIL_BASELINE_MODEL_PATH.is_file():
            raise FileNotFoundError(
                "Neither the email candidate nor baseline model was found."
            )

        email_model = joblib.load(EMAIL_BASELINE_MODEL_PATH)
        email_threshold = 0.50
        email_model_version = "0.1.0"

    if not hasattr(email_model, "predict_proba") or not hasattr(email_model, "classes_"):
        raise ValueError("The email model must support predict_proba and classes_.")

    return (
        email_model,
        email_threshold,
        email_model_version,
        url_bundle,
    )


(
    EMAIL_MODEL,
    EMAIL_THRESHOLD,
    EMAIL_MODEL_VERSION,
    URL_BUNDLE,
) = _load_models()

URL_MODEL = URL_BUNDLE["model"]
URL_FEATURE_COLUMNS = URL_BUNDLE["feature_columns"]
URL_POSITIVE_LABEL = URL_BUNDLE["positive_label"]


def _phishing_probability(model, model_input, positive_label=1) -> float:
    classes = list(model.classes_)
    if positive_label not in classes:
        raise ValueError("The model does not contain the phishing class.")

    probabilities = model.predict_proba(model_input)[0]
    return float(probabilities[classes.index(positive_label)])


def _build_url_feature_frame(content: str) -> pd.DataFrame:
    urls = extract_urls(content)

    # Allow a single bare domain such as example.com.
    # Treating a bare domain as HTTPS is a normalization assumption,
    # not evidence that the site actually supports HTTPS.
    if not urls and not any(char.isspace() for char in content):
        candidate = content.strip()

        if not candidate.lower().startswith(
            ("http://", "https://", "www.")
        ):
            candidate = "https://" + candidate

        parsed = urlsplit(candidate)
        hostname = parsed.hostname

        valid_host = bool(hostname)
        if valid_host:
            try:
                ip_address(hostname)
            except ValueError:
                valid_host = "." in hostname

        if valid_host:
            urls = extract_urls(candidate)

    if not urls:
        raise ValueError(
            "No valid URL was found. Provide an HTTP(S) URL, "
            "a www-prefixed URL, or a domain such as example.com."
        )

    per_url_features = [
        extract_single_url_features(url) for url in urls
    ]

    feature_row: dict[str, float] = {
        "url_count_extracted": float(len(urls)),
        "unique_hostname_count": float(
            len({
                urlsplit(url).hostname
                for url in urls
                if urlsplit(url).hostname
            })
        ),
    }

    for name in URL_FEATURE_NAMES:
        values = [features[name] for features in per_url_features]
        feature_row[f"{name}_mean"] = float(sum(values) / len(values))
        feature_row[f"{name}_max"] = float(max(values))

    missing = set(URL_FEATURE_COLUMNS) - set(feature_row)
    if missing:
        raise ValueError(
            f"URL feature extraction is missing columns: {sorted(missing)}"
        )

    # Match the exact feature names and ordering used during training.
    return pd.DataFrame(
        [[feature_row[name] for name in URL_FEATURE_COLUMNS]],
        columns=URL_FEATURE_COLUMNS,
    )


def predict_detection(
    input_type: str,
    content: str,
    subject: str | None = None,
) -> dict:
    if input_type == "email":
        email_text = (
            f"subject: {subject or ''} body: {content}"
        )
        # Match the whitespace normalization used during training.
        email_text = " ".join(email_text.split())

        probability = _phishing_probability(EMAIL_MODEL, [email_text])
        predicted_label = int(probability >= EMAIL_THRESHOLD)
        model_version = EMAIL_MODEL_VERSION

    elif input_type == "url":
        features = _build_url_feature_frame(content)

        predicted_label = int(URL_MODEL.predict(features)[0])
        probability = _phishing_probability(
            URL_MODEL,
            features,
            positive_label=URL_POSITIVE_LABEL,
        )
        model_version = str(URL_BUNDLE.get("model_version", "0.1.0"))

    else:
        raise ValueError("input_type must be 'email' or 'url'.")

    return {
        "prediction": "phishing" if predicted_label == 1 else "benign",
        # This is the model's estimated phishing probability.
        # It is not a calibrated guarantee of real-world risk.
        "risk_score": probability,
        "model_version": model_version,
    }
