from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RELEASE_DIR = Path("release/DS-Fraud-Detection-Deber_2/v1")
DEFAULT_BUNDLE = Path(".artifacts/fraud-detection-v1.zip")
MODEL_FILE = "xgb_smote_inference_pipeline.joblib"


def sha256_bytes(contents: bytes) -> str:
    return hashlib.sha256(contents).hexdigest()


def read_manifest(contents: bytes) -> dict:
    manifest = json.loads(contents)
    if not isinstance(manifest, dict):
        raise ValueError("El manifiesto debe ser un objeto JSON.")
    if not isinstance(manifest.get("release_files_sha256"), dict):
        raise ValueError("El manifiesto no contiene release_files_sha256.")
    for path, digest in manifest["release_files_sha256"].items():
        if not isinstance(path, str) or not isinstance(digest, str):
            raise ValueError("El manifiesto contiene hashes con formato inválido.")
        if len(digest) != 64 or re.fullmatch(r"[0-9a-fA-F]{64}", digest) is None:
            raise ValueError(f"Hash SHA-256 inválido en el manifiesto: {path}")
        safe_member_path(path)
    return manifest


def safe_member_path(name: str) -> PurePosixPath:
    if "\\" in name:
        raise ValueError(f"Ruta no portable en el bundle: {name}")
    path = PurePosixPath(name)
    if path.is_absolute() or not path.parts or ".." in path.parts:
        raise ValueError(f"Ruta insegura en el bundle: {name}")
    return path


def expected_bundle_files(manifest: dict) -> set[str]:
    release_files = manifest["release_files_sha256"]
    expected = set(release_files)
    if MODEL_FILE not in expected:
        raise ValueError(f"Falta {MODEL_FILE} en release_files_sha256.")
    lock_file = manifest.get("requirements_serving_lock")
    if not isinstance(lock_file, str) or lock_file not in expected:
        raise ValueError("El manifiesto no identifica el lock de serving.")
    return expected


def verify_release_directory(release_dir: Path) -> tuple[bytes, dict]:
    manifest_path = release_dir / "manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    manifest = read_manifest(manifest_bytes)
    expected_files = expected_bundle_files(manifest)
    actual_files = {
        path.relative_to(release_dir).as_posix()
        for path in release_dir.rglob("*")
        if path.is_file() and path.name != "manifest.json"
    }
    if actual_files != expected_files:
        missing = sorted(expected_files - actual_files)
        unexpected = sorted(actual_files - expected_files)
        raise ValueError(
            f"Contenido del release distinto al manifiesto; "
            f"faltantes={missing}, inesperados={unexpected}"
        )

    for relative_name, expected_hash in manifest["release_files_sha256"].items():
        path = release_dir.joinpath(*safe_member_path(relative_name).parts)
        if path.is_symlink():
            raise ValueError(f"No se admiten symlinks en el release: {relative_name}")
        actual_hash = sha256_bytes(path.read_bytes())
        if actual_hash.lower() != expected_hash.lower():
            raise ValueError(f"SHA-256 no coincide para {relative_name}")

    model_hash = manifest.get("model", {}).get("model_sha256")
    if model_hash != manifest["release_files_sha256"][MODEL_FILE]:
        raise ValueError("El hash del modelo no coincide con el manifiesto.")
    lock_name = manifest["requirements_serving_lock"]
    if manifest.get("requirements_serving_lock_sha256") != manifest["release_files_sha256"][lock_name]:
        raise ValueError("El hash del lock de serving no coincide con el manifiesto.")
    return manifest_bytes, manifest


def bundle_prefix(release_dir: Path) -> str:
    prefix = PurePosixPath(release_dir.as_posix())
    if prefix.is_absolute() or ".." in prefix.parts or not prefix.parts:
        raise ValueError(f"Directorio de release inseguro: {release_dir}")
    return prefix.as_posix()


def verify_bundle(
    bundle_path: Path,
    release_dir: Path,
    expected_bundle_hash: str,
) -> tuple[dict, list[str]]:
    if re.fullmatch(r"[0-9a-fA-F]{64}", expected_bundle_hash) is None:
        raise ValueError("El SHA-256 esperado debe tener 64 caracteres hexadecimales.")
    actual_bundle_hash = sha256_bytes(bundle_path.read_bytes())
    if actual_bundle_hash.lower() != expected_bundle_hash.lower():
        raise ValueError(
            f"SHA-256 del bundle incorrecto: esperado {expected_bundle_hash}, "
            f"obtenido {actual_bundle_hash}"
        )

    prefix = bundle_prefix(release_dir)
    manifest_name = f"{prefix}/manifest.json"
    with zipfile.ZipFile(bundle_path) as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        if len(names) != len(set(names)):
            raise ValueError("El bundle contiene rutas duplicadas.")
        for info in infos:
            path = safe_member_path(info.filename)
            if not info.filename.startswith(f"{prefix}/") or info.is_dir():
                raise ValueError(f"Entrada inesperada en el bundle: {info.filename}")
            if stat.S_ISLNK(info.external_attr >> 16):
                raise ValueError(f"No se admiten symlinks en el bundle: {info.filename}")
            if not path.parts:
                raise ValueError(f"Ruta vacía en el bundle: {info.filename}")

        if manifest_name not in names:
            raise ValueError("El bundle no contiene manifest.json.")
        manifest_bytes = archive.read(manifest_name)
        manifest = read_manifest(manifest_bytes)
        expected_files = expected_bundle_files(manifest)
        expected_names = {manifest_name} | {
            f"{prefix}/{name}" for name in expected_files
        }
        if set(names) != expected_names:
            missing = sorted(expected_names - set(names))
            unexpected = sorted(set(names) - expected_names)
            raise ValueError(
                f"Contenido del bundle distinto al manifiesto; "
                f"faltantes={missing}, inesperados={unexpected}"
            )

        for relative_name, expected_hash in manifest["release_files_sha256"].items():
            actual_hash = sha256_bytes(archive.read(f"{prefix}/{relative_name}"))
            if actual_hash.lower() != expected_hash.lower():
                raise ValueError(f"SHA-256 no coincide para {relative_name}")

        if manifest.get("model", {}).get("model_sha256") != manifest["release_files_sha256"][MODEL_FILE]:
            raise ValueError("El hash del modelo no coincide con el manifiesto.")
        lock_name = manifest["requirements_serving_lock"]
        if manifest.get("requirements_serving_lock_sha256") != manifest["release_files_sha256"][lock_name]:
            raise ValueError("El hash del lock de serving no coincide con el manifiesto.")
    return manifest, names


def build_bundle(root: Path, release_dir: Path, bundle_path: Path) -> str:
    release_path = root / release_dir
    verify_release_directory(release_path)
    bundle_path.parent.mkdir(parents=True, exist_ok=True)
    prefix = bundle_prefix(release_dir)
    with zipfile.ZipFile(
        bundle_path,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=9,
    ) as archive:
        members = [release_path / "manifest.json"]
        members.extend(
            release_path.joinpath(*PurePosixPath(name).parts)
            for name in sorted(
                read_manifest((release_path / "manifest.json").read_bytes())[
                    "release_files_sha256"
                ]
            )
        )
        for path in members:
            relative = path.relative_to(release_path).as_posix()
            info = zipfile.ZipInfo(f"{prefix}/{relative}", date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, path.read_bytes())

    bundle_hash = sha256_bytes(bundle_path.read_bytes())
    verify_bundle(bundle_path, release_dir, bundle_hash)
    sidecar = bundle_path.with_suffix(bundle_path.suffix + ".sha256")
    sidecar.write_text(f"{bundle_hash}  {bundle_path.name}\n", encoding="ascii")
    return bundle_hash


def restore_bundle(
    root: Path,
    release_dir: Path,
    bundle_path: Path,
    expected_bundle_hash: str,
) -> dict:
    manifest, names = verify_bundle(bundle_path, release_dir, expected_bundle_hash)
    root_resolved = root.resolve()
    with zipfile.ZipFile(bundle_path) as archive:
        for name in names:
            relative_path = safe_member_path(name)
            destination = root.joinpath(*relative_path.parts)
            resolved_destination = destination.resolve()
            try:
                resolved_destination.relative_to(root_resolved)
            except ValueError as exc:
                raise ValueError(f"Destino de extracción fuera del proyecto: {name}") from exc
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(archive.read(name))
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Empaqueta, verifica y restaura el release privado de fraude."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    build_parser = commands.add_parser("build", help="Verifica y crea el ZIP del release.")
    build_parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    build_parser.add_argument("--release-dir", type=Path, default=DEFAULT_RELEASE_DIR)
    build_parser.add_argument("--output", type=Path, default=DEFAULT_BUNDLE)
    verify_parser = commands.add_parser("verify", help="Verifica hash y contenido del ZIP.")
    verify_parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    verify_parser.add_argument("--release-dir", type=Path, default=DEFAULT_RELEASE_DIR)
    verify_parser.add_argument("--bundle", type=Path, default=DEFAULT_BUNDLE)
    verify_parser.add_argument("--sha256", required=True)
    restore_parser = commands.add_parser("restore", help="Verifica y restaura el ZIP.")
    restore_parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    restore_parser.add_argument("--release-dir", type=Path, default=DEFAULT_RELEASE_DIR)
    restore_parser.add_argument("--bundle", type=Path, required=True)
    restore_parser.add_argument("--sha256", required=True)
    args = parser.parse_args()

    try:
        root = args.root.resolve()
        if args.command == "build":
            output = args.output if args.output.is_absolute() else root / args.output
            digest = build_bundle(root, args.release_dir, output)
            print(f"BUNDLE_SHA256={digest}")
            print(f"BUNDLE_PATH={output}")
        elif args.command == "verify":
            bundle = args.bundle if args.bundle.is_absolute() else root / args.bundle
            manifest, names = verify_bundle(bundle, args.release_dir, args.sha256)
            print(
                f"Bundle verificado: modelo={manifest['model']['name']} "
                f"version={manifest['model']['version']} archivos={len(names)}"
            )
        else:
            bundle = args.bundle if args.bundle.is_absolute() else root / args.bundle
            manifest = restore_bundle(
                root, args.release_dir, bundle, args.sha256
            )
            print(
                f"Release restaurado: modelo={manifest['model']['name']} "
                f"version={manifest['model']['version']}"
            )
    except (OSError, ValueError, KeyError, json.JSONDecodeError, zipfile.BadZipFile) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
