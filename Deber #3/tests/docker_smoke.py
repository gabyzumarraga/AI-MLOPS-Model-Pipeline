import json
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def docker(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["docker", *args],
            cwd=PROJECT_ROOT,
            check=check,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            f"Docker fallo ({error.returncode}): {' '.join(error.cmd)}\n"
            f"{error.stdout}{error.stderr}"
        ) from error


def request_json(url: str, payload: dict | None = None) -> tuple[int, dict]:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    with urlopen(request, timeout=5) as response:
        return response.status, json.load(response)


def main() -> None:
    if shutil.which("docker") is None:
        raise SystemExit("No se encontro Docker CLI; instala e inicia Docker Desktop.")

    suffix = uuid.uuid4().hex[:12]
    image = f"ds-fraud-api:smoke-{suffix}"
    container = f"deber2-fraud-smoke-{suffix}"
    image_built = False
    container_started = False

    try:
        print(f"Construyendo imagen {image}...")
        docker("build", "--tag", image, ".")
        image_built = True

        docker(
            "run",
            "--detach",
            "--name",
            container,
            "--publish",
            "127.0.0.1::8000",
            image,
        )
        container_started = True
        published_port = docker("port", container, "8000/tcp").stdout.strip()
        port = published_port.rsplit(":", 1)[-1]
        base_url = f"http://127.0.0.1:{port}"

        deadline = time.monotonic() + 60
        last_error: Exception | None = None
        while time.monotonic() < deadline:
            try:
                status, health = request_json(f"{base_url}/health")
                if status != 200 or health.get("status") != "ok":
                    raise RuntimeError(f"/health inesperado: HTTP {status}, {health}")
                break
            except (URLError, TimeoutError, ConnectionError) as error:
                last_error = error
                running = docker(
                    "inspect",
                    "--format",
                    "{{.State.Running}}",
                    container,
                ).stdout.strip()
                if running != "true":
                    logs = docker("logs", container, check=False)
                    raise RuntimeError(
                        f"El contenedor se detuvo antes de responder:\n"
                        f"{logs.stdout}{logs.stderr}"
                    )
                time.sleep(0.5)
        else:
            logs = docker("logs", container, check=False)
            raise RuntimeError(
                f"El contenedor no estuvo listo en 60 segundos: {last_error}\n"
                f"{logs.stdout}{logs.stderr}"
            )

        examples = json.loads(
            (PROJECT_ROOT / "exports" / "inference_input_example.json").read_text(
                encoding="utf-8"
            )
        )
        status, prediction = request_json(f"{base_url}/predict", examples[0])
        if status != 200:
            raise RuntimeError(f"/predict devolvio HTTP {status}: {prediction}")
        if prediction.get("fraude_predicho") not in (0, 1):
            raise RuntimeError(f"Prediccion de clase invalida: {prediction}")
        probability = prediction.get("probabilidad_fraude")
        if not isinstance(probability, (int, float)) or not 0 <= probability <= 1:
            raise RuntimeError(f"Probabilidad invalida: {prediction}")
        if prediction.get("model_version") != health.get("model_version"):
            raise RuntimeError(f"Version inconsistente entre endpoints: {prediction}")

        print(f"GET /health: {health}")
        print(f"POST /predict: {prediction}")
        print("Smoke test Docker: OK")
    finally:
        if container_started:
            result = docker("rm", "--force", container, check=False)
            if result.returncode:
                print(result.stderr, file=sys.stderr, end="")
        if image_built:
            result = docker("image", "rm", image, check=False)
            if result.returncode:
                print(result.stderr, file=sys.stderr, end="")


if __name__ == "__main__":
    main()
