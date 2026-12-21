import json
import os
import time
from pathlib import Path

import httpx


def wait_for_health(client: httpx.Client, url: str, headers: dict[str, str]) -> dict:
    deadline = time.monotonic() + 30
    last_error = None
    while time.monotonic() < deadline:
        try:
            response = client.get(f"{url.rstrip('/')}/health", headers=headers)
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as exc:
            last_error = exc
            time.sleep(1)
    raise RuntimeError("El endpoint /health no respondió en 30 segundos.") from last_error


def main() -> None:
    url = os.environ.get("SERVICE_URL")
    if not url:
        raise ValueError("Define SERVICE_URL con la URL del servicio.")

    headers = {}
    token = os.environ.get("IDENTITY_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    project_root = Path(__file__).resolve().parents[1]
    sample_path = project_root / "exports" / "inference_input_example.json"
    manifest_path = (
        project_root / "release" / "DS-Fraud-Detection-Deber_2" / "v1" / "manifest.json"
    )
    sample = json.loads(sample_path.read_text(encoding="utf-8"))[0]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_version = str(manifest["model"]["version"])

    with httpx.Client(timeout=5) as client:
        health = wait_for_health(client, url, headers)
        if health.get("status") != "ok" or health.get("model_version") != expected_version:
            raise RuntimeError(f"Health no coincide con el release: {health}")

        prediction_response = client.post(
            f"{url.rstrip('/')}/predict",
            json=sample,
            headers=headers,
        )
        prediction_response.raise_for_status()
        prediction = prediction_response.json()
        invalid_response = client.post(
            f"{url.rstrip('/')}/predict",
            json={**sample, "amt": -1},
            headers=headers,
        )

    if prediction.get("model_version") != expected_version:
        raise RuntimeError("La predicción reporta una versión distinta al release.")
    if prediction.get("fraude_predicho") not in (0, 1):
        raise RuntimeError("La respuesta no contiene una clase de fraude válida.")
    probability = prediction.get("probabilidad_fraude")
    if not isinstance(probability, (int, float)) or not 0 <= probability <= 1:
        raise RuntimeError("La respuesta no contiene una probabilidad válida.")
    if invalid_response.status_code != 422:
        raise RuntimeError(
            f"Se esperaba HTTP 422 para una transacción inválida; "
            f"se recibió {invalid_response.status_code}."
        )

    print(
        "Smoke test OK:",
        f"model_version={expected_version}",
        f"fraude_predicho={prediction['fraude_predicho']}",
        f"probabilidad_fraude={probability:.6f}",
        f"invalid_http={invalid_response.status_code}",
    )


if __name__ == "__main__":
    main()
