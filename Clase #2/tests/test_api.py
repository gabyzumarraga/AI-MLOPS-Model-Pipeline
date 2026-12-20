import json
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app

def test_contract():
    sample = json.loads(Path('release/input_example.json').read_text())[0]
    with TestClient(app) as client:
        health = client.get('/health')
        assert health.status_code == 200
        result = client.post('/predict',json=sample)
        assert result.status_code == 200
        body = result.json()
        assert body['churn'] in (0,1)
        assert 0 <= body['probability'] <= 1
        assert body['model_version'] == health.json()['model_version']
        assert client.post('/predict',json={**sample,'support_calls':-1}).status_code == 422
        assert client.post('/predict',json={**sample,'contract_type':'otro'}).status_code == 422
        assert client.post('/predict',json={}).status_code == 422
