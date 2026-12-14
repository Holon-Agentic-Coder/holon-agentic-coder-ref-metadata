from __future__ import annotations

import base64
import hashlib
import io
import tomllib
import zipfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

FALLBACK_ROOT = Path(__file__).resolve().parents[2]


def _project_root() -> Path:
    cwd = Path.cwd()
    return cwd if (cwd / "pyproject.toml").is_file() else FALLBACK_ROOT


def _pyproject(root: Path) -> Mapping[str, Any]:
    return tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))


def _distribution(pyproject: Mapping[str, Any]) -> tuple[str, str, str]:
    project = pyproject["project"]
    name = str(project["name"])
    version = str(project["version"])
    dist = name.replace("-", "_")
    return name, dist, version


def _extra_paths(root: Path, pyproject: Mapping[str, Any]) -> list[str]:
    paths = pyproject.get("tool", {}).get("ty", {}).get("environment", {}).get("extra-paths", [])
    return [str((root / rel).resolve()) for rel in paths]


def _metadata_text(name: str, version: str) -> str:
    return f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"


def _wheel_text() -> str:
    return "Wheel-Version: 1.0\nGenerator: harness_build\nRoot-Is-Purelib: true\nTag: py3-none-any\n"


def _record_digest(data: bytes) -> str:
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode("ascii")
    return f"sha256={digest},{len(data)}"


def _write_dist_info(target: Path, name: str, version: str) -> None:
    target.mkdir(parents=True, exist_ok=True)
    (target / "METADATA").write_text(_metadata_text(name, version), encoding="utf-8")
    (target / "WHEEL").write_text(_wheel_text(), encoding="utf-8")


def _write_wheel(wheel_path: Path, files: list[tuple[str, bytes]], dist_info: str) -> None:
    record_buf = io.StringIO()
    with zipfile.ZipFile(wheel_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for arcname, payload in files:
            archive.writestr(arcname, payload)
            record_buf.write(f"{arcname},{_record_digest(payload)}\n")
        record_name = f"{dist_info}/RECORD"
        record_buf.write(f"{record_name},,\n")
        archive.writestr(record_name, record_buf.getvalue().encode("utf-8"))


def get_requires_for_build_wheel(config_settings: Mapping[str, Any] | None = None) -> list[str]:
    return []


def get_requires_for_build_editable(config_settings: Mapping[str, Any] | None = None) -> list[str]:
    return []


def prepare_metadata_for_build_wheel(metadata_directory: str, config_settings: Mapping[str, Any] | None = None) -> str:
    root = _project_root()
    name, dist, version = _distribution(_pyproject(root))
    dist_info = f"{dist}-{version}.dist-info"
    _write_dist_info(Path(metadata_directory) / dist_info, name, version)
    return dist_info


def prepare_metadata_for_build_editable(
    metadata_directory: str, config_settings: Mapping[str, Any] | None = None
) -> str:
    return prepare_metadata_for_build_wheel(metadata_directory, config_settings)


def build_wheel(
    wheel_directory: str,
    config_settings: Mapping[str, Any] | None = None,
    metadata_directory: str | None = None,
) -> str:
    root = _project_root()
    name, dist, version = _distribution(_pyproject(root))
    dist_info = f"{dist}-{version}.dist-info"
    wheel_name = f"{dist}-{version}-py3-none-any.whl"
    files = [
        (f"{dist_info}/METADATA", _metadata_text(name, version).encode("utf-8")),
        (f"{dist_info}/WHEEL", _wheel_text().encode("utf-8")),
    ]
    _write_wheel(Path(wheel_directory) / wheel_name, files, dist_info)
    return wheel_name


def build_editable(
    wheel_directory: str,
    config_settings: Mapping[str, Any] | None = None,
    metadata_directory: str | None = None,
) -> str:
    root = _project_root()
    pyproject = _pyproject(root)
    name, dist, version = _distribution(pyproject)
    dist_info = f"{dist}-{version}.dist-info"
    wheel_name = f"{dist}-{version}-py3-none-any.whl"
    pth_body = "\n".join(_extra_paths(root, pyproject)) + "\n"
    files = [
        (f"{dist}.pth", pth_body.encode("utf-8")),
        (f"{dist_info}/METADATA", _metadata_text(name, version).encode("utf-8")),
        (f"{dist_info}/WHEEL", _wheel_text().encode("utf-8")),
    ]
    _write_wheel(Path(wheel_directory) / wheel_name, files, dist_info)
    return wheel_name
