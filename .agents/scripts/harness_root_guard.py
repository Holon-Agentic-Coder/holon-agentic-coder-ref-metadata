from __future__ import annotations

import os
from pathlib import Path

TEST_MODE_ENV = "HOLON_HARNESS_TEST_MODE"
HARNESS_ROOT = Path(__file__).resolve().parents[2]
GUARDED_DIRECTORIES = ("todo", ".subagent")


def guarded_areas(root: Path | str = HARNESS_ROOT) -> list[Path]:
    return [Path(root).resolve() / name for name in GUARDED_DIRECTORIES]


def inside_guarded_area(
    path: os.PathLike[str] | os.PathLike[bytes] | str | bytes, root: Path | str = HARNESS_ROOT
) -> bool:
    resolved = Path(os.fsdecode(path)).resolve()
    return any(resolved.is_relative_to(area) for area in guarded_areas(root))


def names_real_workspace(path: Path | str, root: Path | str = HARNESS_ROOT) -> bool:
    return Path(path).resolve() == Path(root).resolve() or inside_guarded_area(path, root)


def root_checkout(root: Path) -> Path:
    marker = root / ".git"
    if not marker.is_file():
        return root
    return Path(marker.read_text(encoding="utf-8").removeprefix("gitdir:").strip()).parents[2]


def under_test() -> bool:
    return bool(os.environ.get(TEST_MODE_ENV))


def real_workspace_refusal(script: str, label: str, path: Path | str) -> str | None:
    if under_test() and names_real_workspace(path):
        return (
            f"{script}: refusing {label} {path}: it is the real harness workspace and {TEST_MODE_ENV} is set; "
            f"pass a temporary {label}"
        )
    return None
