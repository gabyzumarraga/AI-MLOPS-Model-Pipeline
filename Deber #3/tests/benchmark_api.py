import argparse
import json
import math
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SAMPLE = PROJECT_ROOT / "exports" / "inference_input_example.json"


def wait_for_health(url: str) -> None:
    deadline = time.monotonic() + 30
    last_error = None
    while time.monotonic() < deadline:
        try:
            response = httpx.get(f"{url.rstrip('/')}/health", timeout=2)
            response.raise_for_status()
            if response.json().get("status") != "ok":
                raise RuntimeError("El endpoint /health no reportó status=ok.")
            return
        except httpx.RequestError as exc:
            last_error = exc
            time.sleep(1)
    raise RuntimeError("La API no respondió en 30 segundos.") from last_error


def percentile(values: list[float], value: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(value * len(ordered)) - 1)
    return ordered[index]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Carga controlada para un endpoint autorizado de inferencia."
    )
    parser.add_argument("--url", default="http://127.0.0.1:8001")
    parser.add_argument("--requests", type=int, default=12)
    parser.add_argument("--concurrency", type=int, nargs="+", default=[1, 4])
    parser.add_argument("--sample", type=Path, default=DEFAULT_SAMPLE)
    args = parser.parse_args()

    if args.requests < 1 or any(workers < 1 for workers in args.concurrency):
        parser.error("--requests y cada valor de --concurrency deben ser positivos.")
    if any(workers > args.requests for workers in args.concurrency):
        parser.error("La concurrencia no puede superar el total de solicitudes.")

    sample = json.loads(args.sample.read_text(encoding="utf-8"))[0]
    wait_for_health(args.url)
    print(
        f"Endpoint: {args.url} | solicitudes por escenario: {args.requests} "
        f"| concurrencias: {args.concurrency}"
    )

    for workers in args.concurrency:
        limits = httpx.Limits(
            max_connections=workers,
            max_keepalive_connections=workers,
        )
        with httpx.Client(timeout=30, limits=limits) as client:
            warmup = client.post(f"{args.url.rstrip('/')}/predict", json=sample)
            warmup.raise_for_status()

            def request_one(_: int) -> tuple[float, int | None, str | None]:
                started = time.perf_counter()
                try:
                    response = client.post(
                        f"{args.url.rstrip('/')}/predict",
                        json=sample,
                    )
                    return time.perf_counter() - started, response.status_code, None
                except httpx.HTTPError as exc:
                    return time.perf_counter() - started, None, str(exc)

            wall_started = time.perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as pool:
                results = list(pool.map(request_one, range(args.requests)))
            wall_seconds = time.perf_counter() - wall_started

        latencies = [elapsed for elapsed, _, _ in results]
        failures = [
            (status, error)
            for _, status, error in results
            if status != 200 or error is not None
        ]
        success_count = args.requests - len(failures)
        throughput = args.requests / wall_seconds
        print(
            f"concurrency={workers} "
            f"success={success_count}/{args.requests} "
            f"errors={len(failures)} "
            f"mean_ms={statistics.mean(latencies) * 1000:.2f} "
            f"p50_ms={percentile(latencies, 0.50) * 1000:.2f} "
            f"p95_ms={percentile(latencies, 0.95) * 1000:.2f} "
            f"throughput_req_s={throughput:.2f}"
        )
        for status, error in failures:
            print(f"  error status={status} detail={error}", file=sys.stderr)
        if failures:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
