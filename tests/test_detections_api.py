
def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_email_detection_is_saved(client):
    response = client.post(
        "/detections/",
        json={
            "input_type": "email",
            "subject": "Account verification",
            "content": "Please verify your account immediately.",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["id"] is not None
    assert data["input_type"] == "email"
    assert data["prediction"] in {"benign", "phishing"}
    assert 0.0 <= data["risk_score"] <= 1.0


def test_url_detection_is_saved(client):
    response = client.post(
        "/detections/",
        json={
            "input_type": "url",
            "content": "http://example.com/login",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["input_type"] == "url"
    assert data["prediction"] in {"benign", "phishing"}
    assert 0.0 <= data["risk_score"] <= 1.0


def test_invalid_url_returns_422(client):
    response = client.post(
        "/detections/",
        json={
            "input_type": "url",
            "content": "this is not a url",
        },
    )

    assert response.status_code == 422


def test_invalid_input_type_returns_422(client):
    response = client.post(
        "/detections/",
        json={
            "input_type": "file",
            "content": "example content",
        },
    )

    assert response.status_code == 422


def test_detection_history_returns_saved_records(client):
    for input_type, content in [
        ("email", "An example email."),
        ("url", "http://example.com/login"),
    ]:
        response = client.post(
            "/detections/",
            json={
                "input_type": input_type,
                "content": content,
            },
        )
        assert response.status_code == 201

    history = client.get("/detections/")

    assert history.status_code == 200
    records = history.json()

    assert len(records) == 2
    assert records[0]["id"] > records[1]["id"]
    assert all(0.0 <= item["risk_score"] <= 1.0 for item in records)
