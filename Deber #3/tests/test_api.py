import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app


def sample_transaction():
    return json.loads(
        Path("exports/inference_input_example.json").read_text(encoding="utf-8")
    )[0]


def test_health_and_prediction_contract():
    sample = sample_transaction()

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["model_version"] == "1"

        response = client.post("/predict", json=sample)
        assert response.status_code == 200
        result = response.json()
        assert result["fraude_predicho"] in (0, 1)
        assert 0 <= result["probabilidad_fraude"] <= 1
        assert result["model_version"] == health.json()["model_version"]

        assert client.post("/predict", json={**sample, "amt": -1}).status_code == 422
        assert client.post("/predict", json={**sample, "unexpected": 1}).status_code == 422
        missing_amount = {key: value for key, value in sample.items() if key != "amt"}
        assert client.post("/predict", json=missing_amount).status_code == 422


def test_accepts_maximum_encoded_category_values():
    sample = sample_transaction()
    sample.update(
        {
            "gender_encoded": 1,
            "state_encoded": 39,
            "zip_encoded": 197,
            "job_encoded": 165,
            "profile_encoded": 8,
            "category_encoded": 13,
        }
    )

    with TestClient(app) as client:
        response = client.post("/predict", json=sample)

    assert response.status_code == 200, response.text


def test_rejects_encoded_category_values_above_training_domain():
    sample = sample_transaction()
    invalid_values = {
        "gender_encoded": 2,
        "state_encoded": 40,
        "zip_encoded": 198,
        "job_encoded": 166,
        "profile_encoded": 9,
        "category_encoded": 14,
    }

    with TestClient(app) as client:
        for feature, value in invalid_values.items():
            response = client.post("/predict", json={**sample, feature: value})
            assert response.status_code == 422, f"{feature}: {response.text}"


@pytest.mark.parametrize(
    ("feature", "value"),
    [
        ("month", 13),
        ("day", 0),
        ("hour", 24),
        ("minute", 60),
        ("weekday", 7),
        ("is_weekend", 2),
        ("age", 121),
    ],
)
def test_rejects_invalid_feature_boundaries(feature, value):
    sample = sample_transaction()

    with TestClient(app) as client:
        response = client.post("/predict", json={**sample, feature: value})

    assert response.status_code == 422, f"{feature}: {response.text}"


@pytest.mark.parametrize("value", [float("inf"), float("-inf"), float("nan")])
def test_rejects_non_finite_amounts(value):
    sample = sample_transaction()
    request_body = json.dumps({**sample, "amt": value}, allow_nan=True)

    with TestClient(app) as client:
        response = client.post(
            "/predict",
            content=request_body,
            headers={"Content-Type": "application/json"},
        )

    assert response.status_code == 422
