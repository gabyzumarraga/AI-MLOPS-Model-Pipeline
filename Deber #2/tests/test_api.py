import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_health_and_prediction_contract():
    sample = json.loads(
        Path("exports/inference_input_example.json").read_text(encoding="utf-8")
    )[0]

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
