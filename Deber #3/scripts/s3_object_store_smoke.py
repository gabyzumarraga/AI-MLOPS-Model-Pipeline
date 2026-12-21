import argparse
import hashlib
import hmac
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import httpx


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REGION = "us-east-1"
SERVICE = "s3"


def sha256_hex(contents: bytes) -> str:
    return hashlib.sha256(contents).hexdigest()


def signing_key(secret_key: str, date_stamp: str) -> bytes:
    key_date = hmac.new(
        f"AWS4{secret_key}".encode("utf-8"),
        date_stamp.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    key_region = hmac.new(key_date, REGION.encode("utf-8"), hashlib.sha256).digest()
    key_service = hmac.new(key_region, SERVICE.encode("utf-8"), hashlib.sha256).digest()
    return hmac.new(key_service, b"aws4_request", hashlib.sha256).digest()


def signed_headers(
    method: str,
    host: str,
    path: str,
    payload: bytes,
    access_key: str,
    secret_key: str,
) -> dict[str, str]:
    now = datetime.now(timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    payload_hash = sha256_hex(payload)
    canonical_headers = (
        f"host:{host}\n"
        f"x-amz-content-sha256:{payload_hash}\n"
        f"x-amz-date:{amz_date}\n"
    )
    signed_header_names = "host;x-amz-content-sha256;x-amz-date"
    canonical_request = "\n".join(
        [
            method,
            path,
            "",
            canonical_headers,
            signed_header_names,
            payload_hash,
        ]
    )
    scope = f"{date_stamp}/{REGION}/{SERVICE}/aws4_request"
    string_to_sign = "\n".join(
        [
            "AWS4-HMAC-SHA256",
            amz_date,
            scope,
            sha256_hex(canonical_request.encode("utf-8")),
        ]
    )
    signature = hmac.new(
        signing_key(secret_key, date_stamp),
        string_to_sign.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    authorization = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, "
        f"SignedHeaders={signed_header_names}, Signature={signature}"
    )
    return {
        "x-amz-content-sha256": payload_hash,
        "x-amz-date": amz_date,
        "Authorization": authorization,
    }


def request_signed(
    client: httpx.Client,
    method: str,
    endpoint: str,
    path: str,
    payload: bytes,
    access_key: str,
    secret_key: str,
) -> httpx.Response:
    parsed_endpoint = urlsplit(endpoint)
    headers = signed_headers(
        method,
        parsed_endpoint.netloc,
        path,
        payload,
        access_key,
        secret_key,
    )
    return client.request(
        method,
        f"{endpoint.rstrip('/')}{path}",
        headers=headers,
        content=payload,
    )


def require_status(response: httpx.Response, expected: set[int], operation: str) -> None:
    if response.status_code not in expected:
        detail = response.text[:300]
        raise RuntimeError(
            f"{operation} devolvió HTTP {response.status_code}: {detail}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Publica y recupera un bundle en un S3-compatible solo local."
    )
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()

    endpoint = os.environ.get("OBJECT_STORE_ENDPOINT", "")
    bucket = os.environ.get("OBJECT_STORE_BUCKET", "")
    access_key = os.environ.get("S3_ACCESS_KEY", "")
    secret_key = os.environ.get("S3_SECRET_KEY", "")
    if not all((endpoint, bucket, access_key, secret_key)):
        raise ValueError(
            "Define OBJECT_STORE_ENDPOINT, OBJECT_STORE_BUCKET, "
            "S3_ACCESS_KEY y S3_SECRET_KEY."
        )

    parsed_endpoint = urlsplit(endpoint)
    if parsed_endpoint.scheme != "http" or parsed_endpoint.hostname not in {
        "127.0.0.1",
        "localhost",
        "::1",
    }:
        raise ValueError("Este smoke test solo permite endpoints HTTP de loopback.")
    if parsed_endpoint.path not in ("", "/") or parsed_endpoint.query:
        raise ValueError("OBJECT_STORE_ENDPOINT no debe incluir ruta ni query.")

    bundle_path = args.bundle if args.bundle.is_absolute() else PROJECT_ROOT / args.bundle
    bundle_bytes = bundle_path.read_bytes()
    bundle_sha = sha256_hex(bundle_bytes)
    if bundle_sha.lower() != args.sha256.lower():
        raise ValueError(
            f"SHA-256 local incorrecto: esperado {args.sha256}, obtenido {bundle_sha}."
        )

    object_key = f"releases/{bundle_sha}.zip"
    object_path = f"/{bucket}/{object_key}"
    bucket_path = f"/{bucket}"
    with httpx.Client(timeout=20, trust_env=False) as client:
        bucket_response = request_signed(
            client, "PUT", endpoint, bucket_path, b"", access_key, secret_key
        )
        require_status(bucket_response, {200, 201, 204, 409}, "Crear bucket")

        upload_response = request_signed(
            client,
            "PUT",
            endpoint,
            object_path,
            bundle_bytes,
            access_key,
            secret_key,
        )
        require_status(upload_response, {200, 201, 204}, "Publicar bundle")

        download_response = request_signed(
            client, "GET", endpoint, object_path, b"", access_key, secret_key
        )
        require_status(download_response, {200}, "Recuperar bundle")
        recovered_bytes = download_response.content
        if sha256_hex(recovered_bytes) != bundle_sha:
            raise RuntimeError("El SHA-256 del objeto recuperado no coincide.")

        anonymous_response = client.get(f"{endpoint.rstrip('/')}{object_path}")
        if anonymous_response.status_code not in {401, 403}:
            raise RuntimeError(
                "El objeto no rechazó el acceso anónimo; "
                f"HTTP {anonymous_response.status_code}."
            )

    with tempfile.TemporaryDirectory(prefix="fraud-release-recovery-") as temp_dir:
        recovered_path = Path(temp_dir) / bundle_path.name
        recovered_path.write_bytes(recovered_bytes)
        verifier = PROJECT_ROOT / "scripts" / "release_bundle.py"
        subprocess.run(
            [
                sys.executable,
                str(verifier),
                "verify",
                "--root",
                str(PROJECT_ROOT),
                "--bundle",
                str(recovered_path),
                "--sha256",
                bundle_sha,
            ],
            cwd=PROJECT_ROOT,
            check=True,
        )

    print(f"OBJECT_URI=s3://{bucket}/{object_key}")
    print(f"BUNDLE_SHA256={bundle_sha}")
    print(f"ANONYMOUS_READ_HTTP={anonymous_response.status_code}")
    print("RECOVERY=verified")


if __name__ == "__main__":
    main()
