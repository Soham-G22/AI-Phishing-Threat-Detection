
import pytest

from backend.app.services.prediction import (
    URL_FEATURE_COLUMNS,
    _build_url_feature_frame,
    predict_detection,
)


def test_email_prediction_returns_valid_result():
    result = predict_detection(
        input_type="email",
        subject="Urgent account verification",
        content="Please verify your account immediately.",
    )

    assert result["prediction"] in {"benign", "phishing"}
    assert 0.0 <= result["risk_score"] <= 1.0
    assert result["model_version"]


def test_url_prediction_returns_valid_result():
    result = predict_detection(
        input_type="url",
        content="http://example.com/login",
    )

    assert result["prediction"] in {"benign", "phishing"}
    assert 0.0 <= result["risk_score"] <= 1.0
    assert result["model_version"]


def test_url_features_match_training_schema():
    features = _build_url_feature_frame(
        "http://example.com/login"
    )

    assert features.shape == (1, 50)
    assert features.columns.tolist() == URL_FEATURE_COLUMNS
    assert features.notna().all().all()


def test_invalid_url_is_rejected():
    with pytest.raises(ValueError, match="No valid URL"):
        predict_detection(
            input_type="url",
            content="this is not a url",
        )
