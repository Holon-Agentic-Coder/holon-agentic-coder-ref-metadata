from __future__ import annotations

import os
from pathlib import Path

TEST_MODE_ENV = "HOLON_HARNESS_TEST_MODE"
HARNESS_ROOT = Path(__file__).resolve().parents[2]
GUARDED_DIRECTORIES = ("todo", ".subagent")


def guarded_areas(root=HARNESS_ROOT):
    return [Path(root).resolve() / name for name in GUARDED_DIRECTORIES]


def inside_guarded_area(path, root=HARNESS_ROOT):
    resolved = Path(os.fsdecode(path)).resolve()
    return any(resolved.is_relative_to(area) for area in guarded_areas(root))


def names_real_workspace(path, root=HARNESS_ROOT):
    return Path(path).resolve() == Path(root).resolve() or inside_guarded_area(path, root)


def under_test():
    return bool(os.environ.get(TEST_MODE_ENV))


def real_workspace_refusal(script, label, path):
    if under_test() and names_real_workspace(path):
        return (
            f"{script}: refusing {label} {path}: it is the real harness workspace and {TEST_MODE_ENV} is set; "
            f"pass a temporary {label}"
        )
    return None
