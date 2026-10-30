
import pytest

from backend.app.services import prediction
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


@pytest.mark.parametrize(
    ("phishing_score", "expected_prediction"),
    [
        (0.44, "benign"),
        (0.45, "phishing"),
        (0.46, "phishing"),
    ],
)
def test_email_prediction_uses_candidate_threshold(
    monkeypatch,
    phishing_score,
    expected_prediction,
):
    class StubEmailModel:
        classes_ = [0, 1]

        def predict_proba(self, inputs):
            assert len(inputs) == 1
            return [[1.0 - phishing_score, phishing_score]]

    monkeypatch.setattr(prediction, "EMAIL_MODEL", StubEmailModel())
    monkeypatch.setattr(prediction, "EMAIL_THRESHOLD", 0.45)
    monkeypatch.setattr(
        prediction,
        "EMAIL_MODEL_VERSION",
        "0.2.0-candidate",
    )

    result = prediction.predict_detection(
        input_type="email",
        subject="Account verification",
        content="Please verify your account.",
    )

    assert result["prediction"] == expected_prediction
    assert result["risk_score"] == pytest.approx(phishing_score)
    assert result["model_version"] == "0.2.0-candidate"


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
